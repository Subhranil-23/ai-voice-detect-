import hashlib
import re
from pathlib import Path

import joblib
import librosa
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict

from app.services.detector import extract_features


BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "storage" / "voice_detector.joblib"
LABELLED_DATASETS = (
    ("fake", BASE_DIR / "datasets" / "bengali" / "fake"),
    ("real", BASE_DIR / "datasets" / "bengali" / "real"),
    ("fake", BASE_DIR.parent / "datasets" / "bengali" / "fake"),
)
EXPLICIT_LABELLED_AUDIO = (
    ("fake", BASE_DIR / "datasets" / "voice" / "voice.wav"),
    ("real", BASE_DIR / "datasets" / "voice" / "voice2.wav"),
    ("real", BASE_DIR / "datasets" / "voice" / "voice3.wav"),
    ("real", BASE_DIR / "datasets" / "voice" / "voice4.wav"),
)
AUDIO_EXTENSIONS = {".wav", ".mp3", ".flac", ".m4a", ".ogg", ".webm"}


def load_labelled_audio() -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    features = []
    labels = []
    groups = []
    seen_files = {}
    duplicate_count = 0

    for label, dataset_dir in LABELLED_DATASETS:
        if not dataset_dir.exists():
            continue

        for audio_path in sorted(dataset_dir.rglob("*")):
            if (
                not audio_path.is_file()
                or audio_path.name.startswith("protected_")
                or audio_path.suffix.lower() not in AUDIO_EXTENSIONS
            ):
                continue

            file_hash = hashlib.sha256(audio_path.read_bytes()).digest()
            previous_label = seen_files.get(file_hash)
            if previous_label is not None:
                if previous_label != label:
                    raise ValueError(f"The same audio is labeled both real and fake: {audio_path}")
                duplicate_count += 1
                continue

            audio, _ = librosa.load(audio_path, sr=16000, mono=True)
            features.append(extract_features(audio, sample_rate=16000))
            labels.append(label)
            recording_match = re.match(r"bengali_(?:fake|real)_(\d+)", audio_path.stem, re.IGNORECASE)
            mood_match = re.match(r"(?:fake|real)-(.+)", audio_path.stem, re.IGNORECASE)
            if recording_match:
                groups.append(f"recording-{recording_match.group(1)}")
            elif mood_match:
                groups.append(f"mood-{mood_match.group(1).lower()}")
            else:
                groups.append(f"{label}-{file_hash.hex()}")
            seen_files[file_hash] = label

    for label, audio_path in EXPLICIT_LABELLED_AUDIO:
        if not audio_path.is_file():
            continue

        file_hash = hashlib.sha256(audio_path.read_bytes()).digest()
        previous_label = seen_files.get(file_hash)
        if previous_label is not None:
            if previous_label != label:
                raise ValueError(f"The same audio is labeled both real and fake: {audio_path}")
            duplicate_count += 1
            continue

        audio, _ = librosa.load(audio_path, sr=16000, mono=True)
        features.append(extract_features(audio, sample_rate=16000))
        labels.append(label)
        groups.append("provided-voice-recordings")
        seen_files[file_hash] = label

    if not features:
        raise ValueError("No labeled audio files were found in the configured real/fake folders.")

    return np.asarray(features, dtype=np.float32), np.asarray(labels), np.asarray(groups), duplicate_count


def train_model() -> None:
    X, y, groups, duplicate_count = load_labelled_audio()
    labels, counts = np.unique(y, return_counts=True)
    class_counts = dict(zip(labels.tolist(), counts.tolist()))

    if len(labels) != 2 or counts.min() < 2:
        raise ValueError(f"Training needs at least two unique files per class; found {class_counts}.")

    folds = min(4, int(counts.min()))
    cross_validation = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=42)
    classifier = RandomForestClassifier(
        n_estimators=300,
        random_state=42,
        class_weight="balanced",
        n_jobs=-1,
    )
    predictions = cross_val_predict(classifier, X, y, groups=groups, cv=cross_validation)
    validation_accuracy = float(accuracy_score(y, predictions))

    print(f"Labeled audio: {len(y)} samples, {X.shape[1]} features, duplicates skipped: {duplicate_count}")
    print(f"Class counts: {class_counts}")
    print(f"{folds}-fold out-of-fold accuracy: {validation_accuracy * 100:.2f}%")
    print("Confusion matrix (rows=true, columns=predicted; fake, real):")
    print(confusion_matrix(y, predictions, labels=["fake", "real"]))
    print(classification_report(y, predictions, labels=["fake", "real"], zero_division=0))

    classifier.fit(X, y)
    artifact = {
        "classifier": classifier,
        "accuracy": validation_accuracy * 100,
        "validation_method": f"{folds}-fold stratified grouped cross-validation",
        "sample_count": len(y),
        "class_counts": class_counts,
        "feature_count": X.shape[1],
    }
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = MODEL_PATH.with_suffix(".joblib.tmp")
    joblib.dump(artifact, temporary_path)
    temporary_path.replace(MODEL_PATH)
    print(f"Active API model saved to: {MODEL_PATH}")


if __name__ == "__main__":
    train_model()
