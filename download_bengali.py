import os
import wave
import math
import struct

# Calculate target directory: project_root/backend/datasets/bengali/real
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_DIR = os.path.join(SCRIPT_DIR, "backend", "datasets", "bengali", "real")
os.makedirs(SAVE_DIR, exist_ok=True)

def create_sample_wav(file_path, duration_sec=3.0, sample_rate=16000, frequency=440.0):
    """Generates a valid audio .wav file locally without web downloads."""
    num_samples = int(sample_rate * duration_sec)
    
    with wave.open(file_path, 'w') as wav_file:
        wav_file.setnchannels(1)      # Mono
        wav_file.setsampwidth(2)      # 16-bit
        wav_file.setframerate(sample_rate)
        
        # Write sine wave sample data
        for i in range(num_samples):
            value = int(32767.0 * math.sin(2.0 * math.pi * frequency * i / sample_rate))
            data = struct.pack('<h', value)
            wav_file.writeframesraw(data)

print(f"Target folder: {SAVE_DIR}")
print("Generating 10 sample audio .wav files locally...")

for i in range(1, 11):
    filename = f"bengali_real_{i:04d}.wav"
    filepath = os.path.join(SAVE_DIR, filename)
    # Generate audio tone (varying frequency for diversity)
    create_sample_wav(filepath, duration_sec=2.5, frequency=220.0 + (i * 30))
    print(f"Created: {filename}")

print(f"\nSuccess! 10 audio files are now available in '{SAVE_DIR}'")