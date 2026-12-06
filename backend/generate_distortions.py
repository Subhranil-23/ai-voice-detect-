import os
from pathlib import Path
import random
import librosa
import numpy as np
import soundfile as sf

# Paths setup
BASE_DIR = Path(__file__).parent.parent
INPUT_FAKE_DIR = BASE_DIR / "datasets" / "bengali" / "fake"
OUTPUT_DISTORTED_DIR = BASE_DIR / "datasets" / "bengali" / "fake_distorted"

OUTPUT_DISTORTED_DIR.mkdir(parents=True, exist_ok=True)


def add_white_noise(audio: np.ndarray, noise_factor: float = 0.008) -> np.ndarray:
    """Injects background white noise into the audio stream."""
    noise = np.random.randn(len(audio))
    return audio + noise_factor * noise


def shift_pitch(audio: np.ndarray, sr: int, n_steps: int) -> np.ndarray:
    """Shifts the pitch up or down by n_steps semitones."""
    return librosa.effects.pitch_shift(y=audio, sr=sr, n_steps=n_steps)


def apply_speed_change(audio: np.ndarray, rate: float = 1.15) -> np.ndarray:
    """Speeds up or slows down audio without pitch preservation."""
    return librosa.effects.time_stretch(y=audio, rate=rate)


def apply_spectral_masking(audio: np.ndarray, mask_ratio: float = 0.1) -> np.ndarray:
    """Simulates compression artifacts by zeroing out random frequency bins."""
    stft = librosa.stft(audio)
    num_bins = stft.shape[0]
    num_to_mask = int(num_bins * mask_ratio)
    mask_indices = random.sample(range(num_bins), num_to_mask)
    stft[mask_indices, :] = 0.0
    return librosa.istft(stft)


def process_and_save_distortions():
    audio_files = list(INPUT_FAKE_DIR.glob("*.wav")) + list(INPUT_FAKE_DIR.glob("*.mp3"))
    
    if not audio_files:
        print(f"No audio files found in {INPUT_FAKE_DIR}")
        return

    print(f"Processing {len(audio_files)} synthetic audio files for distortion...")

    for file_path in audio_files:
        audio, sr = librosa.load(file_path, sr=16000, mono=True)
        filename = file_path.stem

        # 1. White Noise Injection
        noisy_audio = add_white_noise(audio, noise_factor=0.01)
        sf.write(OUTPUT_DISTORTED_DIR / f"{filename}_dist_noise.wav", noisy_audio, sr)

        # 2. Pitch Shift (Simulating pitch manipulation tools)
        pitch_up = shift_pitch(audio, sr, n_steps=3)
        sf.write(OUTPUT_DISTORTED_DIR / f"{filename}_dist_pitchup.wav", pitch_up, sr)

        pitch_down = shift_pitch(audio, sr, n_steps=-3)
        sf.write(OUTPUT_DISTORTED_DIR / f"{filename}_dist_pitchdown.wav", pitch_down, sr)

        # 3. Spectral Frequency Masking (Simulating aggressive MP3/compression loss)
        masked_audio = apply_spectral_masking(audio, mask_ratio=0.15)
        sf.write(OUTPUT_DISTORTED_DIR / f"{filename}_dist_masked.wav", masked_audio, sr)

    print(f"Successfully created distorted audio samples inside '{OUTPUT_DISTORTED_DIR}'")


if __name__ == "__main__":
    process_and_save_distortions()
