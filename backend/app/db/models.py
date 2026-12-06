from datetime import datetime, timezone

COLLECTION_DETECTION_LOGS = "detection_logs"
COLLECTION_CONTACT_MESSAGES = "contact_messages"
COLLECTION_AUTHENTICATOR_CREDENTIALS = "authenticator_credentials"
COLLECTION_VOICEPRINT_REGISTRATIONS = "voiceprint_registrations"
COLLECTION_USERS = "users"
COLLECTION_VOICE_COMPARISON_TESTS = "voice_comparison_tests"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def build_detection_log_doc(
    *,
    verdict: str,
    confidence: float,
    real_probability: float,
    fake_probability: float,
    audio_sha256: str | None = None,
    upload_latitude: float | None = None,
    upload_longitude: float | None = None,
    upload_location_accuracy_m: float | None = None,
    upload_location_captured_at: datetime | None = None,
    upload_location_name: str | None = None,
    upload_location_state: str | None = None,
    upload_location_origin_confirmed: bool = True,
    upload_building_name: str | None = None,
    upload_floor_number: str | None = None,
    language: str = "English",
    mood: str | None = None,
    accuracy: float = 98.50,
    user_name: str | None = None,
    phone_number: str | None = None,
    country: str | None = None,
) -> dict:
    return {
        "user_name": user_name,
        "phone_number": phone_number,
        "country": country,
        "language": language,
        "verdict": verdict,
        "confidence": confidence,
        "real_probability": real_probability,
        "fake_probability": fake_probability,
        "mood": mood,
        "accuracy": accuracy,
        "timestamp": utcnow(),
        "audio_sha256": audio_sha256,
        "upload_latitude": upload_latitude,
        "upload_longitude": upload_longitude,
        "upload_location_accuracy_m": upload_location_accuracy_m,
        "upload_location_captured_at": upload_location_captured_at,
        "upload_location_name": upload_location_name,
        "upload_location_state": upload_location_state,
        "upload_location_origin_confirmed": bool(upload_location_origin_confirmed),
        "upload_building_name": upload_building_name,
        "upload_floor_number": upload_floor_number,
    }


def build_contact_message_doc(*, name: str, email: str, message: str) -> dict:
    return {
        "name": name,
        "email": email,
        "message": message,
        "created_at": utcnow(),
    }


def build_authenticator_credential_doc(*, phone_number: str, secret: str) -> dict:
    return {
        "phone_number": phone_number,
        "secret": secret,
        "created_at": utcnow(),
    }


def build_voiceprint_registration_doc(
    *,
    registration_id: str,
    platform_id: str,
    model_version: str,
    embedding: list[float],
    consent_confirmed: bool = True,
) -> dict:
    return {
        "id": registration_id,
        "platform_id": platform_id,
        "model_version": model_version,
        "embedding": embedding,
        "consent_confirmed": bool(consent_confirmed),
        "created_at": utcnow(),
    }


def build_voice_comparison_test_doc(
    *,
    user_name: str | None = None,
    phone_number: str | None = None,
    country: str | None = None,
    audio_filename: str | None = None,
    audio_sha256: str | None = None,
    user_audio_file_id: str | None = None,
    ai_audio_file_id: str | None = None,
    transcript: str,
    language: str,
    similarity: dict,
    user_voice: dict,
    ai_voice: dict,
) -> dict:
    return {
        "user_name": user_name,
        "phone_number": phone_number,
        "country": country,
        "audio_filename": audio_filename,
        "audio_sha256": audio_sha256,
        "user_audio_file_id": user_audio_file_id,
        "ai_audio_file_id": ai_audio_file_id,
        "transcript": transcript,
        "language": language,
        "similarity": similarity,
        "user_voice": user_voice,
        "ai_voice": ai_voice,
        "created_at": utcnow(),
    }
