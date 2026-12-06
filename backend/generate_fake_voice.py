import os

import librosa
import numpy as np
import soundfile as sf
from scipy import signal


def smooth_echo(audio, sr=16000):
    echo = np.zeros_like(audio)
    delays = [int(0.03 * sr), int(0.07 * sr)]
    gains = [0.18, 0.08]
    for delay, gain in zip(delays, gains):
        if delay >= len(audio):
            continue
        echo[delay:] += gain * audio[:-delay]
    return audio + 0.22 * echo


def flatten_tone(audio):
    b, a = signal.butter(4, 4500 / (16000 / 2), btype="low")
    filtered = signal.filtfilt(b, a, audio)
    return filtered


def make_fake_voice_like_real(real_path, output_path, target_seconds=10.0):
    audio, sr = librosa.load(real_path, sr=16000, mono=True)

    if len(audio) == 0:
        raise ValueError(f"Audio file is empty: {real_path}")

    desired_samples = int(target_seconds * sr)
    if len(audio) < desired_samples:
        repeats = int(np.ceil(desired_samples / len(audio)))
        audio = np.tile(audio, repeats)[:desired_samples]
    else:
        audio = audio[:desired_samples]

    fake_audio = librosa.effects.pitch_shift(audio, sr=sr, n_steps=-0.6)
    fake_audio = librosa.effects.time_stretch(fake_audio, rate=1.02)
    fake_audio = smooth_echo(fake_audio, sr)
    fake_audio = flatten_tone(fake_audio)
    fake_audio = np.clip(fake_audio, -1.0, 1.0)
    fake_audio = fake_audio / max(np.max(np.abs(fake_audio)), 1e-6)
    fake_audio = fake_audio * 0.82

    if len(fake_audio) > desired_samples:
        fake_audio = fake_audio[:desired_samples]
    elif len(fake_audio) < desired_samples:
        pad_length = desired_samples - len(fake_audio)
        fake_audio = np.pad(fake_audio, (0, pad_length), mode="constant")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    sf.write(output_path, fake_audio, sr, subtype="PCM_16")

    return output_path


def create_fake_voice():
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    real_path = os.path.join(backend_dir, "datasets", "bengali", "real", "real-sad.wav")
    output_path = os.path.join(backend_dir, "datasets", "bengali", "fake", "fake-sad.wav")

    if not os.path.exists(real_path):
        raise FileNotFoundError(f"Missing real voice file: {real_path}")

    generated = make_fake_voice_like_real(real_path, output_path, target_seconds=10.0)
    print(f"Fake voice created: {generated}")


if __name__ == "__main__":
    create_fake_voice()
