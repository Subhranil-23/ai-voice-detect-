from pathlib import Path
import librosa
import soundfile as sf
import numpy as np

# Correct paths based on your VS Code sidebar
BASE_DIR = Path(__file__).resolve().parent
REAL_DIR = BASE_DIR / "datasets" / "bengali" / "real"
FAKE_DIR = BASE_DIR / "datasets" / "bengali" / "fake"

FAKE_DIR.mkdir(parents=True, exist_ok=True)

def create_fake_voice(real_file_path):
    print(f"Processing: {real_file_path.name}...")
    try:
        # Load audio
        audio, sr = librosa.load(real_file_path, sr=16000, mono=True)
        
        # Apply alterations to create a fake/spoofed version
        fake_audio = librosa.effects.pitch_shift(audio, sr=sr, n_steps=2.5)
        fake_audio = librosa.effects.time_stretch(fake_audio, rate=1.1)
        
        # Save to fake directory
        fake_filename = real_file_path.name.replace("real", "fake")
        fake_filepath = FAKE_DIR / fake_filename
        
        sf.write(fake_filepath, fake_audio, sr, subtype="PCM_16")
        print(f"✅ Created fake: datasets/bengali/fake/{fake_filename}")
        
    except Exception as e:
        print(f"❌ Error processing {real_file_path.name}: {e}")

if __name__ == "__main__":
    real_files = list(REAL_DIR.glob("*.wav"))
    
    if not real_files:
        print(f"No .wav files found in {REAL_DIR}")
    else:
        print(f"Found {len(real_files)} real voice(s). Generating fakes...\n")
        for real_file in real_files:
            create_fake_voice(real_file)
        print("\n🎉 Done generating fake voices!")
