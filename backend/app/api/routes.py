from fastapi import APIRouter, UploadFile, File, Depends, Form
from sqlalchemy.orm import Session

# Relative imports to access database, models, and services from backend/app/
from ..db.database import get_db
from ..db.models import DetectionLog
from ..services.detector import predict_audio
from ..services.audio_processor import process_audio
from ..services.voice_protection import verify_voice_protection

router = APIRouter()

@router.post("/detect")
async def detect_voice(
    file: UploadFile = File(...), 
    language: str = Form("English (Indian Accent)"),
    db: Session = Depends(get_db)
):
    # Read uploaded file contents and generate audio signal data
    contents = await file.read()
    audio_data, spectrogram_base64 = process_audio(contents)

    # Unpack all 6 return values from detector.py
    verdict, confidence, real_prob, fake_prob, mood, accuracy = predict_audio(audio_data)
    protection = verify_voice_protection(audio_data)

    # Save to SQLite with all detection fields
    log_entry = DetectionLog(
        language=language,
        verdict=verdict,
        confidence=confidence,
        real_probability=real_prob,
        fake_probability=fake_prob,
        mood=mood,
        accuracy=accuracy
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)

    # Return full JSON response payload
    return {
        "status": "success",
        "log_id": log_entry.id,
        "language": language,
        "verdict": verdict,
        "confidence": confidence,
        "accuracy": accuracy,
        "real_probability": real_prob,
        "fake_probability": fake_prob,
        "mood": mood,
        "spectrogram": spectrogram_base64,
        "voice_protection": protection,
    }
