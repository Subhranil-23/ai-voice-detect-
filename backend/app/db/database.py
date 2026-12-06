import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.errors import PyMongoError

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "deepfake_voice_detection")

client = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=15000,
    connectTimeoutMS=15000,
    socketTimeoutMS=15000,
)
mongo_db = client[MONGODB_DB_NAME]


def get_db():
    """Return the configured MongoDB database handle."""
    return mongo_db


def init_db():
    """Verify MongoDB connectivity and ensure collection indexes exist."""
    try:
        client.admin.command("ping")
        mongo_db["authenticator_credentials"].create_index(
            [("phone_number", ASCENDING)],
            unique=True,
        )
        mongo_db["voiceprint_registrations"].create_index(
            [("id", ASCENDING)],
            unique=True,
        )
        mongo_db["voiceprint_registrations"].create_index(
            [("model_version", ASCENDING), ("platform_id", ASCENDING)]
        )
        mongo_db["contact_messages"].create_index([("email", ASCENDING)])
        mongo_db["detection_logs"].create_index([("timestamp", DESCENDING)])
        mongo_db["users"].create_index([("phone_number", ASCENDING)], unique=True)
        mongo_db["voice_comparison_tests"].create_index([("created_at", DESCENDING)])
        mongo_db["voice_comparison_tests"].create_index(
            [("phone_number", ASCENDING), ("created_at", DESCENDING)]
        )
        print(f"Connected to MongoDB database: {MONGODB_DB_NAME}")
    except PyMongoError as exc:
        print(f"Warning: MongoDB initialization check failed: {exc}")
