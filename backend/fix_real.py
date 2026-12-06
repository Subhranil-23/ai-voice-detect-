from pathlib import Path
import librosa
import soundfile as sf

# Set path to your real voices folder
BASE_DIR = Path(__file__).resolve().parent
REAL_DIR = BASE_DIR / "datasets" / "bengali" / "real"

print("Scanning and re-encoding real voice files for VS Code compatibility...\n")

success_count = 0
for file_path in REAL_DIR.glob("*.wav"):
    try:
        # Load through librosa (which handles the messy headers)
        audio, sr = librosa.load(file_path, sr=16000, mono=True)
        
        # Overwrite with clean 16-bit PCM WAV (same format as the fakes)
        sf.write(file_path, audio, sr, subtype="PCM_16")
        print(f"✅ Fixed and re-saved: {file_path.name}")
        success_count += 1
    except Exception as e:
        print(f"❌ Could not fix {file_path.name}: {e}")

print(f"\n🎉 Done! Successfully fixed {success_count} real audio file(s).")
