import torch
import sys
import base64
import io
import json
from fastapi import FastAPI, UploadFile, File, Form, Header, HTTPException, Depends
from fastapi.responses import HTMLResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import shutil
import tempfile
import librosa
import numpy as np
import csv
import hashlib
import os
import re
import secrets
import time
import threading
from functools import lru_cache
from datetime import datetime, timezone
from pydantic import BaseModel, Field
import pyotp
import qrcode
from dotenv import load_dotenv
from starlette.concurrency import run_in_threadpool
from pymongo.errors import PyMongoError
import gridfs
from bson import ObjectId
from bson.errors import InvalidId

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

from app.db.database import get_db, init_db
from app.db.models import (
    COLLECTION_AUTHENTICATOR_CREDENTIALS,
    COLLECTION_CONTACT_MESSAGES,
    COLLECTION_DETECTION_LOGS,
    COLLECTION_USERS,
    COLLECTION_VOICE_COMPARISON_TESTS,
    COLLECTION_VOICEPRINT_REGISTRATIONS,
    build_authenticator_credential_doc,
    build_contact_message_doc,
    build_detection_log_doc,
    build_voice_comparison_test_doc,
    build_voiceprint_registration_doc,
    utcnow,
)
from app.services.detector import predict_audio
from app.services.voice_protection import create_voice_removed_copy

print("\n" + "=" * 50)
print(" STARTING DEEPFAKE DETECTION BACKEND SERVICE...")
print(" Status: Self-Contained Backend Evaluation Dashboard Enabled")
print("=" * 50 + "\n")

app = FastAPI(
    title="Deepfake Voice Detection Backend API",
    description="Backend service with integrated evaluation dashboard.",
    version="2.7",
    docs_url=None,
    redoc_url=None
)

VOICE_REGISTRY_MATCH_THRESHOLD = 0.85
VOICE_EMBEDDING_MAX_DIMENSIONS = 4096

PROTECTED_AUDIO_TTL_SECONDS = 600
MAX_PROTECTED_AUDIO_DOWNLOADS = 32
PROTECTED_AUDIO_DOWNLOADS = {}


def register_protected_audio(audio_data: bytes, filename: str) -> str:
    now = time.time()
    expired_tokens = [
        token
        for token, (_, _, created_at) in PROTECTED_AUDIO_DOWNLOADS.items()
        if now - created_at > PROTECTED_AUDIO_TTL_SECONDS
    ]
    for token in expired_tokens:
        PROTECTED_AUDIO_DOWNLOADS.pop(token, None)

    while len(PROTECTED_AUDIO_DOWNLOADS) >= MAX_PROTECTED_AUDIO_DOWNLOADS:
        PROTECTED_AUDIO_DOWNLOADS.pop(next(iter(PROTECTED_AUDIO_DOWNLOADS)))

    token = secrets.token_urlsafe(32)
    PROTECTED_AUDIO_DOWNLOADS[token] = (audio_data, filename, now)
    return f"/protected-audio/{token}"


@app.get("/protected-audio/{token}", tags=["Prediction"], include_in_schema=False)
def download_protected_audio(token: str):
    protected_audio = PROTECTED_AUDIO_DOWNLOADS.pop(token, None)
    if protected_audio is None:
        raise HTTPException(status_code=404, detail="Protected audio has expired or was already downloaded.")

    audio_data, filename, created_at = protected_audio
    if time.time() - created_at > PROTECTED_AUDIO_TTL_SECONDS:
        raise HTTPException(status_code=404, detail="Protected audio has expired or was already downloaded.")

    return Response(
        content=audio_data,
        media_type="audio/wav",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


def require_voice_registry_key(
    authorization: str | None = Header(default=None),
    platform_id: str | None = Header(default=None, alias="X-Platform-ID"),
) -> str:
    platform_keys_json = os.getenv("VOICE_REGISTRY_PLATFORM_KEYS")
    if not platform_keys_json:
        raise HTTPException(status_code=503, detail="Shared voice registry is not configured.")
    try:
        platform_keys = json.loads(platform_keys_json)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=503, detail="Shared voice registry credentials are misconfigured.") from exc
    if not isinstance(platform_keys, dict):
        raise HTTPException(status_code=503, detail="Shared voice registry credentials are misconfigured.")
    expected_key = platform_keys.get(platform_id) if platform_id else None
    if not expected_key or not authorization or not secrets.compare_digest(
        authorization, f"Bearer {expected_key}"
    ):
        raise HTTPException(status_code=401, detail="A valid registry API key is required.")
    return platform_id


def normalize_voice_embedding(embedding: list[float]) -> list[float]:
    if not 16 <= len(embedding) <= VOICE_EMBEDDING_MAX_DIMENSIONS:
        raise HTTPException(status_code=422, detail="Voice embedding must contain between 16 and 4096 values.")
    vector = np.asarray(embedding, dtype=np.float64)
    if not np.isfinite(vector).all():
        raise HTTPException(status_code=422, detail="Voice embedding values must be finite.")
    norm = float(np.linalg.norm(vector))
    if norm <= 1e-12:
        raise HTTPException(status_code=422, detail="Voice embedding must not be a zero vector.")
    return (vector / norm).tolist()


class VoiceRegistryEnrollment(BaseModel):
    model_version: str = Field(min_length=1, max_length=100)
    embedding: list[float] = Field(min_length=16, max_length=VOICE_EMBEDDING_MAX_DIMENSIONS)
    consent_confirmed: bool


class VoiceRegistryCheck(BaseModel):
    model_version: str = Field(min_length=1, max_length=100)
    embedding: list[float] = Field(min_length=16, max_length=VOICE_EMBEDDING_MAX_DIMENSIONS)


def find_voice_registry_match(request: VoiceRegistryCheck) -> tuple[float | None, int]:
    candidate = np.asarray(normalize_voice_embedding(request.embedding), dtype=np.float64)
    db = get_db()
    try:
        registrations = db[COLLECTION_VOICEPRINT_REGISTRATIONS].find(
            {"model_version": request.model_version}
        )
        best_similarity = None
        references_checked = 0
        for registration in registrations:
            reference = np.asarray(registration["embedding"], dtype=np.float64)
            if reference.shape != candidate.shape:
                continue
            similarity = float(np.dot(reference, candidate))
            best_similarity = similarity if best_similarity is None else max(best_similarity, similarity)
            references_checked += 1
        return best_similarity, references_checked
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="Voice registry lookup failed.") from exc


@app.post(
    "/voice-registry/enroll",
    tags=["Shared Voice Registry"],
    dependencies=[Depends(require_voice_registry_key)],
)
def enroll_protected_voice(
    request: VoiceRegistryEnrollment,
    platform_id: str = Depends(require_voice_registry_key),
):
    if not request.consent_confirmed:
        raise HTTPException(status_code=400, detail="Explicit voice-owner consent is required.")
    embedding = normalize_voice_embedding(request.embedding)
    registration_id = secrets.token_urlsafe(32)
    db = get_db()
    try:
        db[COLLECTION_VOICEPRINT_REGISTRATIONS].insert_one(
            build_voiceprint_registration_doc(
                registration_id=registration_id,
                platform_id=platform_id,
                model_version=request.model_version,
                embedding=embedding,
                consent_confirmed=True,
            )
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="Voice registration could not be saved.") from exc
    return {"registration_id": registration_id, "status": "registered"}


@app.post(
    "/voice-registry/check",
    tags=["Shared Voice Registry"],
    dependencies=[Depends(require_voice_registry_key)],
)
def check_protected_voice(
    request: VoiceRegistryCheck,
    platform_id: str = Depends(require_voice_registry_key),
):
    best_similarity, references_checked = find_voice_registry_match(request)

    if best_similarity is None:
        return {
            "status": "no_registry_coverage",
            "match_found": False,
            "recommended_action": "do_not_clone_without_registry_coverage",
            "references_checked": references_checked,
            "model_version": request.model_version,
        }

    matched = best_similarity >= VOICE_REGISTRY_MATCH_THRESHOLD
    return {
        "status": "match" if matched else "no_match",
        "match_found": matched,
        "recommended_action": "block_clone" if matched else "no_registered_match",
        "references_checked": references_checked,
        "model_version": request.model_version,
        "similarity": round(best_similarity, 4),
        "threshold": VOICE_REGISTRY_MATCH_THRESHOLD,
    }


@app.post(
    "/voice-registry/authorize-clone",
    tags=["Shared Voice Registry"],
    dependencies=[Depends(require_voice_registry_key)],
)
def authorize_voice_clone(
    request: VoiceRegistryCheck,
    platform_id: str = Depends(require_voice_registry_key),
):
    best_similarity, references_checked = find_voice_registry_match(request)
    if best_similarity is None:
        raise HTTPException(
            status_code=403,
            detail={
                "status": "blocked",
                "reason": "no_registry_coverage",
                "message": "Voice generation is denied because no compatible registry references are available.",
                "references_checked": references_checked,
                "model_version": request.model_version,
            },
        )

    if best_similarity >= VOICE_REGISTRY_MATCH_THRESHOLD:
        raise HTTPException(
            status_code=403,
            detail={
                "status": "blocked",
                "reason": "registered_voice_match",
                "message": "Voice generation is denied because the candidate matches a registered voice.",
                "references_checked": references_checked,
                "model_version": request.model_version,
                "similarity": round(best_similarity, 4),
                "threshold": VOICE_REGISTRY_MATCH_THRESHOLD,
            },
        )

    return {
        "status": "allowed",
        "clone_allowed": True,
        "references_checked": references_checked,
        "model_version": request.model_version,
        "similarity": round(best_similarity, 4),
        "threshold": VOICE_REGISTRY_MATCH_THRESHOLD,
    }


@app.delete(
    "/voice-registry/enroll/{registration_id}",
    tags=["Shared Voice Registry"],
    dependencies=[Depends(require_voice_registry_key)],
)
def revoke_protected_voice(
    registration_id: str,
    platform_id: str = Depends(require_voice_registry_key),
):
    db = get_db()
    try:
        result = db[COLLECTION_VOICEPRINT_REGISTRATIONS].delete_one(
            {"id": registration_id, "platform_id": platform_id}
        )
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Voice registration was not found for this platform.")
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="Voice registration could not be revoked.") from exc
    return {"registration_id": registration_id, "status": "revoked"}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def initialize_database():
    init_db()


LOG_PATH = BASE_DIR / "audit_log.csv"
OTP_ATTEMPTS = {}
OTP_INTERVAL_SECONDS = 30


@lru_cache(maxsize=256)
def reverse_geocode_upload_location(latitude, longitude):
    import json
    import re
    from urllib.parse import urlencode
    from urllib.request import Request, urlopen

    query = urlencode({
        "format": "jsonv2",
        "lat": latitude,
        "lon": longitude,
        "zoom": 18,
        "addressdetails": 1,
        "extratags": 1,
        "namedetails": 1,
    })
    request = Request(
        f"https://nominatim.openstreetmap.org/reverse?{query}",
        headers={"User-Agent": "DeepfakeVoiceDetection/1.0"},
    )
    with urlopen(request, timeout=5) as response:
        location = json.load(response)

    address = location.get("address", {})
    display_name = location.get("display_name", "")
    extra_tags = location.get("extratags") or {}
    namedetails = location.get("namedetails") or {}
    road = address.get("road") or address.get("footway") or address.get("lane")
    excluded_names = {"yes", "no", "true", "false"}
    if road:
        excluded_names.add(str(road).strip().lower())
    building_candidates = (
        namedetails.get("name"),
        address.get("building"),
        address.get("house"),
        extra_tags.get("name"),
        address.get("amenity"),
        address.get("hospital"),
        address.get("school"),
        address.get("office"),
        address.get("shop"),
        address.get("leisure"),
        location.get("name"),
    )
    building_name = next(
        (
            str(candidate).strip()
            for candidate in building_candidates
            if candidate and str(candidate).strip().lower() not in excluded_names
        ),
        None,
    )
    house_number = address.get("house_number")
    city = (
        address.get("city")
        or address.get("town")
        or address.get("village")
        or address.get("municipality")
    )
    area = address.get("suburb") or address.get("neighbourhood") or address.get("quarter")
    floor_number = None

    floor_patterns = [
        r"\b(?:floor|level|flr|storey|storey\s*#?)\s*[:#-]?\s*(\d{1,3})(?:st|nd|rd|th)?\b",
        r"\b(\d{1,3})(?:st|nd|rd|th)?\s*(?:floor|level|flr|storey)\b",
        r"\b(?:f|floor)\s*[-#]?\s*(\d{1,3})\b",
    ]
    for pattern in floor_patterns:
        match = re.search(pattern, display_name, flags=re.IGNORECASE)
        if match:
            floor_number = match.group(1)
            break

    if floor_number is None:
        for values, keys in (
            (address, ("floor", "level", "storey")),
            (extra_tags, ("floor", "addr:floor", "level", "addr:level", "storey")),
        ):
            value = next((values.get(key) for key in keys if values.get(key)), None)
            if value:
                match = re.search(
                    r"(\d{1,3}(?:st|nd|rd|th)?|ground|basement|mezzanine)",
                    str(value),
                    flags=re.IGNORECASE,
                )
                if match:
                    floor_number = match.group(1).title()
                    break

    place_parts = []
    if building_name:
        place_parts.append(str(building_name).strip())
    if road:
        place_parts.append(str(road).strip())
    if house_number:
        place_parts.append(f"House {house_number}")
    if floor_number:
        place_parts.append(f"Floor {floor_number}")
    if area:
        place_parts.append(str(area).strip())
    if city:
        place_parts.append(str(city).strip())

    place_name = ", ".join(place_parts) if place_parts else (
        location.get("name")
        or address.get("city")
        or address.get("town")
        or address.get("village")
        or address.get("municipality")
        or address.get("suburb")
    )
    state = address.get("state") or address.get("state_district")

    if place_name and state and city and city not in place_name:
        place_name = f"{place_name}, {city}"

    if place_name and state and state not in place_name:
        place_name = f"{place_name}, {state}"

    return place_name, state, building_name, floor_number


class OtpSendRequest(BaseModel):
    phone_number: str
    local_phone_number: str
    name: str | None = None
    country: str | None = None


class OtpVerifyRequest(BaseModel):
    phone_number: str
    local_phone_number: str
    code: str


PHONE_INITIAL_DIGITS = {
    "+1": "2-9", "+7": "7-9", "+20": "1", "+27": "6-8", "+30": "2",
    "+31": "6-9", "+32": "4-9", "+33": "6-7", "+34": "6-7", "+36": "2-9",
    "+39": "3-9", "+40": "2-7", "+41": "7-9", "+43": "6-9", "+44": "7-9",
    "+45": "2-9", "+46": "7-9", "+47": "4-9", "+48": "5-8", "+49": "1-7",
    "+51": "9", "+52": "1-9", "+53": "5", "+54": "9", "+55": "1-9",
    "+56": "2-9", "+57": "3-9", "+58": "4", "+60": "1-9", "+61": "4-9",
    "+62": "8-9", "+63": "9", "+64": "2-9", "+65": "6-9", "+66": "6-9",
    "+81": "7-9", "+82": "1-9", "+84": "3-9", "+86": "1-9", "+90": "5-9",
    "+91": "6-9", "+92": "3-9", "+93": "7", "+94": "7-9", "+95": "9",
    "+98": "9", "+211": "9", "+212": "6-7", "+213": "5-7", "+216": "2-9",
    "+218": "9", "+220": "3-9", "+221": "7-8", "+222": "2-4", "+223": "6-9",
    "+224": "6", "+225": "0-9", "+226": "5-7", "+227": "8-9", "+228": "9",
    "+229": "4-9", "+230": "5-9", "+231": "5-9", "+232": "2-9", "+233": "2-5",
    "+234": "7-9", "+235": "6-9", "+236": "7-8", "+237": "6-9", "+238": "5-9",
    "+239": "9", "+240": "2-9", "+241": "0-7", "+242": "0-9", "+243": "8-9",
    "+244": "9", "+245": "9", "+246": "7", "+248": "2-9", "+249": "9",
    "+250": "7-8", "+251": "7-9", "+252": "6-9", "+253": "7-8", "+254": "1-7",
    "+255": "6-8", "+256": "7-9", "+257": "6-9", "+258": "8", "+260": "9",
    "+261": "2-9", "+262": "6-9", "+263": "7-8", "+264": "8-9", "+265": "8-9",
    "+266": "5-9", "+267": "7-9", "+268": "7-8", "+269": "3-9", "+290": "2-9",
    "+291": "1-9", "+297": "5-9", "+298": "2-9", "+299": "2-9", "+350": "5-9",
    "+351": "9", "+352": "6-9", "+353": "8-9", "+354": "6-9", "+355": "6-9",
    "+356": "7-9", "+357": "9", "+358": "4-9", "+359": "8-9", "+370": "6-9",
    "+371": "2-9", "+372": "5-9", "+373": "6-9", "+374": "9", "+375": "2-9",
    "+376": "3-9", "+377": "6-9", "+378": "3-9", "+379": "3-9", "+380": "5-9",
    "+381": "6-9", "+382": "6-9", "+385": "9", "+386": "3-9", "+387": "6-9",
    "+389": "7", "+420": "6-9", "+421": "9", "+423": "6-9", "+500": "1-9",
    "+501": "6-7", "+502": "3-9", "+503": "6-9", "+504": "3-9", "+505": "5-9",
    "+506": "6-9", "+507": "6-9", "+508": "5-9", "+509": "3-9", "+590": "6-9",
    "+591": "6-9", "+592": "6-9", "+593": "9", "+594": "6-9", "+595": "9",
    "+596": "6-9", "+597": "7-9", "+598": "9", "+599": "5-9", "+670": "7-9",
    "+672": "4-9", "+673": "7-9", "+674": "7-9", "+675": "7-9", "+676": "7-9",
    "+677": "7-9", "+678": "5-9", "+679": "7-9", "+680": "4-9", "+681": "4-9",
    "+682": "7-9", "+683": "7-9", "+685": "7-9", "+686": "7-9", "+687": "7-9",
    "+688": "7-9", "+689": "7-9", "+690": "7-9", "+691": "3-9", "+692": "2-9",
    "+850": "1-9", "+852": "5-9", "+853": "6-9", "+855": "1-9", "+856": "2-9",
    "+880": "1", "+886": "9", "+960": "7-9", "+961": "3-9", "+962": "7-9",
    "+963": "9", "+964": "7-9", "+965": "5-9", "+966": "5-9", "+967": "7-9",
    "+968": "7-9", "+970": "5-9", "+971": "5-9", "+972": "5-9", "+973": "3-9",
    "+974": "3-9", "+975": "1-7", "+976": "8-9", "+977": "9", "+992": "9",
    "+993": "6-9", "+994": "5-9", "+995": "5-9", "+996": "5-9", "+998": "9",
}


class ContactMessageRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(max_length=254)
    message: str = Field(min_length=1, max_length=2000)


if not LOG_PATH.exists():
    with open(LOG_PATH, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Timestamp", "Filename", "Prediction", "Confidence"])


@app.post("/contact", tags=["Contact"])
def save_contact_message(request: ContactMessageRequest):
    name = request.name.strip()
    email = request.email.strip()
    message = request.message.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Enter your name.")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(status_code=422, detail="Enter a valid email address.")
    if not message:
        raise HTTPException(status_code=422, detail="Enter a message before submitting.")

    db = get_db()
    try:
        result = db[COLLECTION_CONTACT_MESSAGES].insert_one(
            build_contact_message_doc(name=name, email=email, message=message)
        )
        return {"status": "saved", "id": str(result.inserted_id)}
    except PyMongoError as exc:
        raise HTTPException(
            status_code=503,
            detail="Could not save the message. Check that MongoDB is running and MONGODB_URI is configured.",
        ) from exc


def validate_otp_phone_number(phone_number: str, local_phone_number: str):
    if (
        not re.fullmatch(r"\d{10}", local_phone_number)
        or not re.fullmatch(r"\+\d{11,15}", phone_number)
        or not phone_number.endswith(local_phone_number)
    ):
        raise HTTPException(
            status_code=400,
            detail="Phone number must contain exactly 10 local digits and use international format.",
        )

    dial_code = phone_number[:-len(local_phone_number)]
    allowed_initial_digits = PHONE_INITIAL_DIGITS.get(dial_code)
    if allowed_initial_digits is None:
        allowed_initial_digits = "2-9" if dial_code.startswith("+1") else "1-9"
    if not re.fullmatch(f"[{allowed_initial_digits}]", local_phone_number[0]):
        raise HTTPException(
            status_code=400,
            detail=f"Phone number must start with {allowed_initial_digits} for dial code {dial_code}.",
        )


@app.post("/otp/setup", tags=["OTP"])
def setup_authenticator(request: OtpSendRequest):
    validate_otp_phone_number(request.phone_number, request.local_phone_number)

    db = get_db()
    try:
        credential = db[COLLECTION_AUTHENTICATOR_CREDENTIALS].find_one(
            {"phone_number": request.phone_number}
        )
        if credential is None:
            secret = pyotp.random_base32()
            db[COLLECTION_AUTHENTICATOR_CREDENTIALS].insert_one(
                build_authenticator_credential_doc(
                    phone_number=request.phone_number,
                    secret=secret,
                )
            )
        else:
            secret = credential["secret"]

        now_utc = utcnow()
        user_fields = {
            "local_phone_number": request.local_phone_number,
            "updated_at": now_utc,
        }
        if request.name and request.name.strip():
            user_fields["name"] = request.name.strip()
        if request.country and request.country.strip():
            user_fields["country"] = request.country.strip()

        db[COLLECTION_USERS].update_one(
            {"phone_number": request.phone_number},
            {
                "$set": user_fields,
                "$setOnInsert": {
                    "phone_number": request.phone_number,
                    "otp_verified": False,
                    "created_at": now_utc,
                },
            },
            upsert=True,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="Could not save authenticator setup.") from exc

    account_name = f"Deepfake Voice Detection ({request.phone_number[-4:]})"
    provisioning_uri = pyotp.TOTP(secret, interval=OTP_INTERVAL_SECONDS).provisioning_uri(
        name=request.phone_number,
        issuer_name=account_name,
    )
    qr_generator = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=12,
        border=4,
    )
    qr_generator.add_data(provisioning_uri)
    qr_generator.make(fit=True)
    qr_image = qr_generator.make_image(fill_color="black", back_color="white")
    qr_buffer = io.BytesIO()
    qr_image.save(qr_buffer, format="PNG")
    qr_data_url = "data:image/png;base64," + base64.b64encode(qr_buffer.getvalue()).decode("ascii")

    OTP_ATTEMPTS[request.phone_number] = 0
    return {
        "status": "setup_required",
        "qr_code": qr_data_url,
        "secret": secret,
        "provisioning_uri": provisioning_uri,
    }


@app.post("/otp/verify", tags=["OTP"])
def verify_otp(request: OtpVerifyRequest):
    validate_otp_phone_number(request.phone_number, request.local_phone_number)

    if OTP_ATTEMPTS.get(request.phone_number, 0) >= 5:
        raise HTTPException(status_code=429, detail="Too many incorrect attempts. Request a new OTP.")

    db = get_db()
    try:
        credential = db[COLLECTION_AUTHENTICATOR_CREDENTIALS].find_one(
            {"phone_number": request.phone_number}
        )
        secret = credential["secret"] if credential else None
    except PyMongoError as exc:
        print(f"MongoDB error in /otp/verify: {exc}")
        raise HTTPException(status_code=503, detail="Could not verify authenticator setup.") from exc
    if not secret:
        raise HTTPException(status_code=400, detail="Authenticator not set up. Generate its QR code first.")

    totp = pyotp.TOTP(secret, interval=OTP_INTERVAL_SECONDS)
    now = time.time()
    is_valid = (
        totp.verify(request.code, for_time=now)
        or totp.verify(request.code, for_time=now - OTP_INTERVAL_SECONDS)
    )
    if not is_valid:
        OTP_ATTEMPTS[request.phone_number] = OTP_ATTEMPTS.get(request.phone_number, 0) + 1
        raise HTTPException(status_code=401, detail="Incorrect or expired OTP. Use the current code from the latest authenticator setup.")

    OTP_ATTEMPTS.pop(request.phone_number, None)
    try:
        now_utc = utcnow()
        db[COLLECTION_USERS].update_one(
            {"phone_number": request.phone_number},
            {
                "$set": {
                    "otp_verified": True,
                    "last_verified_at": now_utc,
                    "updated_at": now_utc,
                },
                "$setOnInsert": {
                    "phone_number": request.phone_number,
                    "local_phone_number": request.local_phone_number,
                    "created_at": now_utc,
                },
            },
            upsert=True,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="Could not update user verification status.") from exc
    return {"status": "approved"}

def process_audio_file(file_path):
    audio, _ = librosa.load(file_path, sr=16000, mono=True)
    verdict, confidence, real_probability, fake_probability, _, _ = predict_audio(audio)
    is_fake = verdict == "FAKE"
    label = "Fake / Spoofed Voice" if is_fake else "Real Voice"
    return (
        label,
        is_fake,
        round(confidence, 2),
        round(real_probability, 2),
        round(fake_probability, 2),
    )

# --- BUILT-IN BACKEND TESTING DASHBOARD ---
@app.get("/", response_class=HTMLResponse, tags=["Testing UI"])
def evaluation_dashboard():
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Voice Authenticator | Backend Evaluation Suite</title>
        <style>
            :root { background-color: #090d16; color: #f3f4f6; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
            body { margin: 0; padding: 0; display: flex; justify-content: center; align-items: center; min-height: 100vh; }
            .container { width: 100%; max-width: 700px; background: rgba(17, 24, 39, 0.7); backdrop-filter: blur(16px); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 16px; padding: 30px; box-shadow: 0 20px 40px rgba(0,0,0,0.6); }
            h1 { font-size: 24px; margin-bottom: 5px; color: #fff; display: flex; justify-content: space-between; align-items: center; }
            .badge { font-size: 11px; background: #065f46; color: #34d399; padding: 4px 10px; border-radius: 20px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; }
            p.sub { color: #9ca3af; font-size: 13px; margin-top: 0; margin-bottom: 25px; }
            .card { background: rgba(31, 41, 55, 0.5); border: 1px dashed rgba(255, 255, 255, 0.2); border-radius: 12px; padding: 25px; text-align: center; margin-bottom: 20px; transition: 0.3s; }
            .card:hover { border-color: #3b82f6; }
            input[type="file"], textarea { display: none; }
            .upload-btn { background: linear-gradient(135deg, #3b82f6, #1d4ed8); color: white; border: none; padding: 12px 24px; font-size: 14px; font-weight: 600; border-radius: 8px; cursor: pointer; transition: 0.3s; box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3); }
            .upload-btn:hover { opacity: 0.9; transform: translateY(-1px); }
            .result-box { display: none; background: rgba(15, 23, 42, 0.8); border-left: 5px solid #3b82f6; border-radius: 8px; padding: 15px 20px; margin-top: 20px; text-align: left; }
            .result-box.fake { border-left-color: #ef4444; }
            .result-box.real { border-left-color: #10b981; }
            .result-title { font-size: 16px; font-weight: bold; margin-bottom: 5px; }
            .result-details { font-size: 13px; color: #9ca3af; }
            .security-panel { margin-top: 12px; background: rgba(30, 41, 59, 0.5); border: 1px solid rgba(96,165,250,0.5); border-radius: 10px; padding: 12px 14px; }
            .security-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 8px; }
            .security-item { background: rgba(15, 23, 42, 0.7); border-radius: 8px; padding: 10px; }
            .security-label { font-size: 11px; color: #93c5fd; text-transform: uppercase; letter-spacing: 0.05em; }
            .security-value { font-size: 14px; color: #f8fafc; margin-top: 4px; font-weight: 600; }
            textarea { display: block; width: 100%; background: #1f2937; border: 1px solid rgba(255,255,255,0.1); color: #fff; border-radius: 8px; padding: 12px; box-sizing: border-box; margin-bottom: 15px; font-size: 13px; resize: none; height: 80px; }
            .card { margin-bottom: 20px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Voice Authenticator <span class="badge">System Online</span></h1>
            <p class="sub">Backend Feature Extraction & Deepfake Model Evaluation Suite</p>
            
            <div class="card">
                <p style="margin-top:0; color:#d1d5db; font-weight:500;">Select an audio sample for deepfake analysis</p>
                <input type="file" id="audioFile" accept=".wav,.mp3,.flac,.m4a" onchange="handleFileUpload(this)">
                <button class="upload-btn" onclick="document.getElementById('audioFile').click()">Browse Audio File</button>
                <p id="fileName" style="font-size: 12px; color: #9ca3af; margin-top: 10px;"></p>
            </div>

            <!-- Results Section -->
            <div id="resultBox" class="result-box">
                <div id="resTitle" class="result-title">Processing...</div>
                <div id="resDetails" class="result-details">Analyzing MFCC features through Random Forest model...</div>
            </div>
        </div>

        <script>
            async function handleFileUpload(input) {
                if (!input.files || input.files.length === 0) return;
                const file = input.files[0];
                document.getElementById('fileName').innerText = "Selected: " + file.name;
                
                const formData = new FormData();
                formData.append("file", file);

                showLoading("Analyzing file: " + file.name);

                try {
                    const response = await fetch('/predict', { method: 'POST', body: formData });
                    const data = await response.json();
                    if(response.ok) {
                        displayResult(data.prediction, data.confidence, data.filename, data.voice_protection || {});
                    } else {
                        showError(data.detail);
                    }
                } catch(err) {
                    showError("Failed to connect to backend server.");
                }
            }

            function showLoading(msg) {
                const box = document.getElementById('resultBox');
                box.style.display = 'block';
                box.className = "result-box";
                document.getElementById('resTitle').innerText = "Running Inference...";
                document.getElementById('resDetails').innerText = msg;
            }

            function displayResult(prediction, confidence, filename, protection = {}) {
                const box = document.getElementById('resultBox');
                const isFake = prediction.includes("Fake");
                box.className = "result-box " + (isFake ? "fake" : "real");
                document.getElementById('resTitle').innerText = prediction + " (" + confidence + "% Confidence)";
                const securityStatus = protection.protection_status || 'unknown';
                const watermark = protection.watermark_status || 'Not applied';
                const hash = protection.watermark_hash || 'not available';
                document.getElementById('resDetails').innerHTML = `
                    <div>Target: ${filename} | Audit log updated successfully.</div>
                    <div class="security-panel">
                        <div style="font-size: 12px; color: #93c5fd; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 8px;">Cybersecurity Status</div>
                        <div class="security-grid">
                            <div class="security-item">
                                <div class="security-label">Protection</div>
                                <div class="security-value">${securityStatus}</div>
                            </div>
                            <div class="security-item">
                                <div class="security-label">Watermark</div>
                                <div class="security-value">${watermark}</div>
                            </div>
                        </div>
                        <div class="security-item" style="margin-top: 10px;">
                            <div class="security-label">Watermark Hash</div>
                            <div class="security-value" style="font-size: 11px; word-break: break-all;">${hash}</div>
                        </div>
                    </div>
                `;
            }

            function showError(err) {
                const box = document.getElementById('resultBox');
                box.style.display = 'block';
                box.className = "result-box fake";
                document.getElementById('resTitle').innerText = "Execution Error";
                document.getElementById('resDetails').innerText = err;
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.post("/predict", tags=["Prediction"])
async def predict_single(
    file: UploadFile = File(...),
    upload_latitude: float | None = Form(None),
    upload_longitude: float | None = Form(None),
    upload_location_accuracy_m: float | None = Form(None),
    upload_location_captured_at: str | None = Form(None),
    user_name: str | None = Form(None),
    phone_number: str | None = Form(None),
    country: str | None = Form(None),
):
    valid_extensions = ('.wav', '.mp3', '.ogg', '.m4a', '.flac')
    if not file.filename.lower().endswith(valid_extensions):
        raise HTTPException(status_code=400, detail="Invalid audio format.")

    if upload_latitude is None or upload_longitude is None:
        raise HTTPException(status_code=422, detail="GPS location is required for every audio submission.")
    if upload_latitude is not None and not -90 <= upload_latitude <= 90:
        raise HTTPException(status_code=422, detail="Latitude must be between -90 and 90.")
    if upload_longitude is not None and not -180 <= upload_longitude <= 180:
        raise HTTPException(status_code=422, detail="Longitude must be between -180 and 180.")
    if upload_location_accuracy_m is None:
        raise HTTPException(status_code=422, detail="GPS accuracy is required for every audio submission.")
    if upload_location_accuracy_m < 0:
        raise HTTPException(status_code=422, detail="Location accuracy cannot be negative.")
    if not upload_location_captured_at:
        raise HTTPException(status_code=422, detail="GPS capture time is required for every audio submission.")
    location_captured_at = None
    if upload_location_captured_at:
        try:
            location_captured_at = datetime.fromisoformat(
                upload_location_captured_at.replace("Z", "+00:00")
            )
            if location_captured_at.tzinfo is not None:
                location_captured_at = location_captured_at.astimezone(timezone.utc).replace(tzinfo=None)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Invalid GPS capture timestamp.") from exc

    temp_file_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_file:
            shutil.copyfileobj(file.file, temp_file)
            temp_file_path = temp_file.name

        audio_hasher = hashlib.sha256()
        with open(temp_file_path, "rb") as audio_file:
            for chunk in iter(lambda: audio_file.read(1024 * 1024), b""):
                audio_hasher.update(chunk)
        audio_sha256 = audio_hasher.hexdigest()

        upload_location_name = None
        upload_location_state = None
        upload_building_name = None
        upload_floor_number = None
        try:
            (
                upload_location_name,
                upload_location_state,
                upload_building_name,
                upload_floor_number,
            ) = await run_in_threadpool(
                reverse_geocode_upload_location,
                upload_latitude,
                upload_longitude,
            )
        except Exception:
            pass

        audio_data, _ = librosa.load(temp_file_path, sr=16000, mono=True)

        label, is_fake, confidence, real_probability, fake_probability = process_audio_file(temp_file_path)
        feature_basis = "Estimated pitch range and variation, spectral tone, MFCC timbre, energy, and zero-crossing patterns"
        explanation = (
            f"{feature_basis} matched the detector's fake-voice examples "
            f"({fake_probability:.1f}% fake vs. {real_probability:.1f}% real)."
            if is_fake
            else f"{feature_basis} matched the detector's real-voice examples "
            f"({real_probability:.1f}% real vs. {fake_probability:.1f}% fake)."
        )

        with open(LOG_PATH, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([datetime.now().isoformat(), "", label, confidence])

        protected_audio = (
            create_voice_removed_copy(audio_data, watermark_hash=audio_sha256)
            if not is_fake
            else None
        )

        db = get_db()
        try:
            db[COLLECTION_DETECTION_LOGS].insert_one(
                build_detection_log_doc(
                    verdict=label,
                    confidence=confidence,
                    real_probability=real_probability,
                    fake_probability=fake_probability,
                    audio_sha256=audio_sha256,
                    upload_latitude=upload_latitude,
                    upload_longitude=upload_longitude,
                    upload_location_accuracy_m=upload_location_accuracy_m,
                    upload_location_captured_at=location_captured_at,
                    upload_location_name=upload_location_name,
                    upload_location_state=upload_location_state,
                    upload_location_origin_confirmed=True,
                    upload_building_name=upload_building_name,
                    upload_floor_number=upload_floor_number,
                    user_name=user_name.strip() if user_name and user_name.strip() else None,
                    phone_number=phone_number.strip() if phone_number and phone_number.strip() else None,
                    country=country.strip() if country and country.strip() else None,
                )
            )
        except PyMongoError as exc:
            raise HTTPException(
                status_code=503,
                detail="Detection result could not be saved to the database.",
            ) from exc

        safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(file.filename).stem).strip("._") or "voice"
        protected_audio_url = (
            register_protected_audio(protected_audio, f"voice_removed_{safe_stem}.wav")
            if protected_audio is not None
            else None
        )
        protection = {
            "voice_removed_copy_created": protected_audio is not None,
            "protection_status": "Protected" if protected_audio is not None else "Not protected",
            "watermark_embedded": protected_audio is not None,
            "watermark_status": (
                "SHA-256 watermark embedded in silent-copy WAV metadata"
                if protected_audio is not None
                else "Not applied to fake-voice results"
            ),
            "watermark_hash": audio_sha256,
        }

        return {
            "filename": file.filename,
            "prediction": label,
            "is_fake": is_fake,
            "confidence": confidence,
            "audio_sha256": audio_sha256,
            "real_probability": real_probability,
            "fake_probability": fake_probability,
            "explanation": explanation,
            "voice_protection": protection,
            "protected_audio_url": protected_audio_url,
            "location_reused": False,
            "upload_location": {
                "latitude": upload_latitude,
                "longitude": upload_longitude,
                "building_name": upload_building_name,
                "floor_number": upload_floor_number,
                "place_name": upload_location_name,
                "state": upload_location_state,
                "accuracy_m": upload_location_accuracy_m,
                "captured_at": (
                    location_captured_at.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
                    if location_captured_at else None
                ),
            },
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Audio analysis failed. Please try another audio file.") from exc
    finally:
        if temp_file_path and Path(temp_file_path).exists():
            Path(temp_file_path).unlink(missing_ok=True)


@lru_cache(maxsize=1)
def get_whisper_model():
    from faster_whisper import WhisperModel

    return WhisperModel("small", device="cpu", compute_type="int8")


def transcribe_with_whisper(audio_data, task="transcribe"):
    segments, transcription_info = get_whisper_model().transcribe(
        audio_data,
        task=task,
        beam_size=5,
        condition_on_previous_text=True,
        vad_filter=False,
    )
    text = " ".join(segment.text.strip() for segment in segments).strip()
    return text, transcription_info.language, transcription_info.language_probability


_TRANSLATION_REQUEST_LOCK = threading.Lock()
_LAST_TRANSLATION_REQUEST_AT = 0.0


def translate_text(source_text, source_language, target_language):
    global _LAST_TRANSLATION_REQUEST_AT

    import textwrap
    from deep_translator import GoogleTranslator, MyMemoryTranslator
    from deep_translator.exceptions import TooManyRequests

    google_translator = GoogleTranslator(source=source_language, target=target_language)
    chunks = textwrap.wrap(source_text, width=4500, break_long_words=True, break_on_hyphens=False)
    translated_chunks = []
    mymemory_translator = None
    with _TRANSLATION_REQUEST_LOCK:
        for chunk in chunks:
            wait_seconds = max(0.0, 0.25 - (time.monotonic() - _LAST_TRANSLATION_REQUEST_AT))
            if wait_seconds:
                time.sleep(wait_seconds)
            try:
                translated_chunks.append(google_translator.translate(chunk))
            except TooManyRequests:
                if mymemory_translator is None:
                    supported_languages = MyMemoryTranslator(
                        source="english",
                        target="english",
                    ).get_supported_languages(as_dict=True)
                    languages_by_code = {
                        code.lower(): name for name, code in supported_languages.items()
                    }

                    def resolve_language_name(language_code):
                        normalized_code = language_code.lower().replace("_", "-")
                        language_name = languages_by_code.get(normalized_code)
                        if language_name:
                            return language_name

                        primary_code = normalized_code.split("-", 1)[0]
                        return next(
                            (
                                name
                                for code, name in languages_by_code.items()
                                if code.split("-", 1)[0] == primary_code
                            ),
                            None,
                        )

                    source_name = resolve_language_name(source_language)
                    target_name = resolve_language_name(target_language)
                    if not source_name or not target_name:
                        raise HTTPException(
                            status_code=503,
                            detail="Google is rate-limiting translations, and the fallback does not support this language pair.",
                        )
                    mymemory_translator = MyMemoryTranslator(
                        source=source_name,
                        target=target_name,
                    )

                try:
                    translated_chunks.append(mymemory_translator.translate(chunk))
                except Exception as exc:
                    raise HTTPException(
                        status_code=503,
                        detail="Google is rate-limiting requests, and the fallback translation service is unavailable. Please try again later.",
                    ) from exc
            finally:
                _LAST_TRANSLATION_REQUEST_AT = time.monotonic()
    separator = "" if target_language in {"zh-CN", "ja"} else " "
    return separator.join(translated_chunks)


SUPPORTED_TRANSLATION_LANGUAGES = frozenset({
    "en", "bn", "hi", "as", "gu", "kn", "ml", "mr", "ne", "pa", "ta",
    "te", "ur", "ar", "fr", "de", "es", "pt", "ru", "zh-CN", "ja",
})
TRANSLATION_PIPELINE_VERSION = "whisper-english-bridge-v4"
@app.post("/translate", tags=["Translation"])
async def translate_audio(file: UploadFile = File(...), target_language: str = Form("en")):
    if target_language not in SUPPORTED_TRANSLATION_LANGUAGES:
        raise HTTPException(
            status_code=422,
            detail="Unsupported target language. Choose one of the 21 available languages.",
        )

    supported_extensions = (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".webm")
    raw_file_path = None
    try:
        if not file.filename or not file.filename.lower().endswith(supported_extensions):
            raise HTTPException(
                status_code=400,
                detail="Please upload WAV, MP3, M4A, FLAC, OGG, or WebM audio.",
            )

        source_suffix = Path(file.filename).suffix.lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=source_suffix) as temp_file:
            shutil.copyfileobj(file.file, temp_file)
            raw_file_path = temp_file.name

        try:
            import librosa

            audio_data, _ = librosa.load(raw_file_path, sr=16000, mono=True)
        except Exception as exc:
            raise HTTPException(
                status_code=422,
                detail="Audio could not be decoded. Use a valid PCM WAV, MP3, M4A, FLAC, OGG, or WebM file.",
            ) from exc

        if target_language == "en":
            translated_text, _, _ = await run_in_threadpool(
                transcribe_with_whisper,
                audio_data,
                "translate",
            )
        else:
            english_text, _, _ = await run_in_threadpool(
                transcribe_with_whisper,
                audio_data,
                "translate",
            )
            if not english_text:
                raise HTTPException(status_code=422, detail="Speech could not be understood.")

            translated_text = await run_in_threadpool(
                translate_text,
                english_text,
                "en",
                target_language,
            )
        if not translated_text:
            raise HTTPException(status_code=422, detail="Speech could not be translated.")

        return {
            "target_language": target_language,
            "translation_pipeline": TRANSLATION_PIPELINE_VERSION,
            "translated_text": translated_text,
        }
    except HTTPException:
        raise
    except ModuleNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail="Translation dependencies are not installed. Install backend requirements first.",
        ) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Translation failed: {exc}") from exc
    finally:
        if raw_file_path and Path(raw_file_path).exists():
            Path(raw_file_path).unlink(missing_ok=True)


@app.post("/voice-clone-compare", tags=["Voice Comparison"])
async def voice_clone_and_compare(
    file: UploadFile = File(...),
    custom_text: str | None = Form(None),
    user_name: str | None = Form(None),
    phone_number: str | None = Form(None),
    country: str | None = Form(None),
):
    from app.services.voice_clone import clone_and_compare_voice

    supported_extensions = (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".webm")
    raw_file_path = None
    try:
        if not file.filename or not file.filename.lower().endswith(supported_extensions):
            raise HTTPException(
                status_code=400,
                detail="Please upload or record a WAV, MP3, M4A, FLAC, OGG, or WebM audio file.",
            )

        source_suffix = Path(file.filename).suffix.lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=source_suffix) as temp_file:
            shutil.copyfileobj(file.file, temp_file)
            raw_file_path = temp_file.name

        audio_hasher = hashlib.sha256()
        with open(raw_file_path, "rb") as audio_file:
            for chunk in iter(lambda: audio_file.read(1024 * 1024), b""):
                audio_hasher.update(chunk)
        audio_sha256 = audio_hasher.hexdigest()

        try:
            audio_data, _ = await run_in_threadpool(
                librosa.load,
                raw_file_path,
                sr=16000,
                mono=True,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=422,
                detail="Recorded audio could not be decoded. Please record again.",
            ) from exc

        if len(audio_data) < 8000:
            raise HTTPException(
                status_code=422,
                detail="Recording is too short. Please record at least 1–2 seconds of clear speech.",
            )

        trimmed_custom_text = (custom_text or "").strip()
        if trimmed_custom_text:
            text_to_synthesize = trimmed_custom_text
            detected_language = "en"
        else:
            spoken_text, detected_language, _ = await run_in_threadpool(
                transcribe_with_whisper,
                audio_data,
                "transcribe",
            )
            text_to_synthesize = spoken_text

        if not text_to_synthesize:
            raise HTTPException(
                status_code=422,
                detail="Could not detect clear speech in the recording. Please speak clearly or enter text to synthesize.",
            )

        comparison_result = await run_in_threadpool(
            clone_and_compare_voice,
            raw_file_path,
            text_to_synthesize,
            detected_language,
        )

        db = get_db()
        try:
            fs = gridfs.GridFS(db)
            user_audio_bytes = Path(raw_file_path).read_bytes()
            user_content_type = file.content_type or "audio/wav"
            user_audio_file_id = str(
                fs.put(
                    user_audio_bytes,
                    filename=file.filename,
                    content_type=user_content_type,
                )
            )

            ai_audio_file_id = None
            ai_audio_url = comparison_result.get("ai_audio_url", "")
            if isinstance(ai_audio_url, str) and "," in ai_audio_url:
                ai_audio_bytes = base64.b64decode(ai_audio_url.split(",", 1)[1])
                ai_audio_file_id = str(
                    fs.put(
                        ai_audio_bytes,
                        filename=f"ai_{Path(file.filename).stem}.wav",
                        content_type="audio/wav",
                    )
                )

            insert_result = db[COLLECTION_VOICE_COMPARISON_TESTS].insert_one(
                build_voice_comparison_test_doc(
                    user_name=user_name.strip() if user_name and user_name.strip() else None,
                    phone_number=phone_number.strip() if phone_number and phone_number.strip() else None,
                    country=country.strip() if country and country.strip() else None,
                    audio_filename=file.filename,
                    audio_sha256=audio_sha256,
                    user_audio_file_id=user_audio_file_id,
                    ai_audio_file_id=ai_audio_file_id,
                    transcript=comparison_result["transcript"],
                    language=comparison_result["language"],
                    similarity=comparison_result["similarity"],
                    user_voice=comparison_result["user_voice"],
                    ai_voice=comparison_result["ai_voice"],
                )
            )
            comparison_result["test_id"] = str(insert_result.inserted_id)
            comparison_result["user_audio_file_id"] = user_audio_file_id
            comparison_result["ai_audio_file_id"] = ai_audio_file_id
        except PyMongoError as exc:
            raise HTTPException(
                status_code=503,
                detail="Voice comparison test could not be saved to the database.",
            ) from exc

        return comparison_result
    except HTTPException:
        raise
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Voice cloning & comparison failed: {exc}") from exc
    finally:
        if raw_file_path and Path(raw_file_path).exists():
            Path(raw_file_path).unlink(missing_ok=True)


def _serialize_mongo_value(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _serialize_mongo_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_serialize_mongo_value(item) for item in value]
    return value


def _serialize_mongo_doc(doc: dict) -> dict:
    serialized = {"id": str(doc["_id"])}
    for key, value in doc.items():
        if key == "_id":
            continue
        serialized[key] = _serialize_mongo_value(value)
    return serialized


@app.get("/users", tags=["Users & History"])
def list_users(limit: int = 100):
    safe_limit = max(1, min(limit, 200))
    db = get_db()
    try:
        user_docs = list(
            db[COLLECTION_USERS]
            .find()
            .sort([("updated_at", -1), ("created_at", -1)])
            .limit(safe_limit)
        )
        comparison_counts = {
            row["_id"]: row["count"]
            for row in db[COLLECTION_VOICE_COMPARISON_TESTS].aggregate(
                [
                    {"$match": {"phone_number": {"$ne": None}}},
                    {"$group": {"_id": "$phone_number", "count": {"$sum": 1}}},
                ]
            )
        }
        detection_counts = {
            row["_id"]: row["count"]
            for row in db[COLLECTION_DETECTION_LOGS].aggregate(
                [
                    {"$match": {"phone_number": {"$ne": None}}},
                    {"$group": {"_id": "$phone_number", "count": {"$sum": 1}}},
                ]
            )
        }
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="Could not load users from the database.") from exc

    users = []
    for doc in user_docs:
        item = _serialize_mongo_doc(doc)
        phone = item.get("phone_number")
        item["voice_comparison_count"] = comparison_counts.get(phone, 0)
        item["detection_count"] = detection_counts.get(phone, 0)
        users.append(item)

    return {"users": users}


@app.get("/history", tags=["Users & History"])
def list_history(phone_number: str | None = None, limit: int = 50):
    safe_limit = max(1, min(limit, 200))
    query = {"phone_number": phone_number.strip()} if phone_number and phone_number.strip() else {}
    db = get_db()
    try:
        voice_tests = [
            _serialize_mongo_doc(doc)
            for doc in db[COLLECTION_VOICE_COMPARISON_TESTS]
            .find(query)
            .sort("created_at", -1)
            .limit(safe_limit)
        ]
        detection_logs = [
            _serialize_mongo_doc(doc)
            for doc in db[COLLECTION_DETECTION_LOGS]
            .find(query)
            .sort("timestamp", -1)
            .limit(safe_limit)
        ]
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="Could not load history logs from the database.") from exc

    return {
        "voice_comparison_tests": voice_tests,
        "detection_logs": detection_logs,
    }


@app.get("/history/audio/{file_id}", tags=["Users & History"])
def get_history_audio(file_id: str):
    try:
        object_id = ObjectId(file_id)
    except InvalidId as exc:
        raise HTTPException(status_code=404, detail="Audio file not found.") from exc

    db = get_db()
    try:
        fs = gridfs.GridFS(db)
        grid_out = fs.get(object_id)
        audio_bytes = grid_out.read()
        content_type = grid_out.content_type or "audio/wav"
        filename = grid_out.filename or f"{file_id}.wav"
    except gridfs.errors.NoFile as exc:
        raise HTTPException(status_code=404, detail="Audio file not found.") from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="Could not load audio file.") from exc

    return Response(
        content=audio_bytes,
        media_type=content_type,
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "Cache-Control": "private, max-age=3600",
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
