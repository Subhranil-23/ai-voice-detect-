import os
import wave
import struct

# Write directly inside backend/datasets/bengali/fake
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FAKE_DIR = os.path.join(SCRIPT_DIR, "backend", "datasets", "bengali", "fake")
os.makedirs(FAKE_DIR, exist_ok=True)

def create_fake_wav(file_path, duration_sec=2.5, sample_rate=16000):
    num_samples = int(sample_rate * duration_sec)
    with wave.open(file_path, 'w') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        for i in range(num_samples):
            value = 12000 if (i % 60) < 30 else -12000
            wav_file.writeframesraw(struct.pack('<h', value))

print("Generating fake audio samples...")
for i in range(1, 11):
    create_fake_wav(os.path.join(FAKE_DIR, f"bengali_fake_{i:04d}.wav"))

print("Done! Fake dataset ready.")