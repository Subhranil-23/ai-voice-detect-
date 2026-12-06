from pathlib import Path
import librosa
import numpy as np
import joblib

# Define paths
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "deepfake_detector_model.pkl"

def predict_voice(audio_path):
    if not MODEL_PATH.exists():
        print("❌ Trained model not found! Please run train_model.py first.")
        return

    # Load the trained model
    model = joblib.load(MODEL_PATH)

    try:
        # Load audio and extract the exact same 40 MFCC features
        audio, sr = librosa.load(audio_path, sr=16000, mono=True)
        mfccs = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=40)
        features = np.mean(mfccs.T, axis=0).reshape(1, -1)

        # Run prediction
        prediction = model.predict(features)[0]
        probabilities = model.predict_proba(features)[0]

        label = "Fake / Spoofed Voice" if prediction == 1 else "Real Voice"
        confidence = probabilities[prediction] * 100

        print(f"\n📁 File: {Path(audio_path).name}")
        print(f"🔍 AI Verdict: **{label}**")
        print(f"📊 Confidence: {confidence:.2f}%\n")

    except Exception as e:
        print(f"❌ Error processing audio file: {e}")

if __name__ == "__main__":
    # Test with one of your generated fake files (or change path to test a real one)
    test_file = BASE_DIR / "datasets" / "bengali" / "fake" / "real-happy.wav".replace("real", "fake")
    
    if test_file.exists():
        print("Testing sample audio...")
        predict_voice(test_file)
    else:
        # Fallback to check any wav file in fake folder
        fake_files = list((BASE_DIR / "datasets" / "bengali" / "fake").glob("*.wav"))
        if fake_files:
            predict_voice(fake_files[0])
        else:
            print("⚠️ No test audio files found in the fake directory.")
