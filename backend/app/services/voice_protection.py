import hashlib
import io
from pathlib import Path
import re
import struct

import librosa
import numpy as np
from scipy.io import wavfile


WATERMARK_KEY = "bengali_voice_guard_v1"


def _sha256_bits(key: str, length: int = 64):
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    bits = []
    for ch in digest[:length]:
        bits.append(int(ch, 16) % 2)
    return bits


def embed_watermark(audio_data, sample_rate: int = 16000, key: str = WATERMARK_KEY):
    """Embed a SHA256-derived watermark by shifting the mean of each chunk slightly."""
    signal = np.asarray(audio_data, dtype=np.float64).copy()
    if signal.size == 0:
        return signal

    bits = _sha256_bits(key, length=64)
    frame_size = max(256, min(4096, signal.size // max(1, len(bits))))
    signal = signal.copy()
    strength = 0.04

    for idx, bit in enumerate(bits):
        start = min(idx * frame_size, signal.size - frame_size)
        if start < 0:
            continue
        chunk = signal[start:start + frame_size]
        if chunk.size == 0:
            continue

        offset = strength if bit == 1 else -strength
        signal[start:start + frame_size] = chunk + offset

    signal = signal / max(np.max(np.abs(signal)), 1e-6)
    return signal


def detect_watermark(audio_data, sample_rate: int = 16000, key: str = WATERMARK_KEY, threshold: float = 0.75):
    """Detect the watermark by checking whether each chunk mean matches the expected sign bit."""
    if len(audio_data) == 0:
        return False

    bits = _sha256_bits(key, length=64)
    frame_size = max(256, min(4096, len(audio_data) // max(1, len(bits))))
    matches = 0
    used = 0

    for idx, expected_bit in enumerate(bits):
        start = min(idx * frame_size, len(audio_data) - frame_size)
        if start < 0 or start + frame_size > len(audio_data):
            continue

        chunk = np.asarray(audio_data[start:start + frame_size], dtype=np.float64)
        if chunk.size == 0:
            continue

        chunk_mean = float(np.mean(chunk))
        agreement = 1 if (chunk_mean >= 0 and expected_bit == 1) or (chunk_mean < 0 and expected_bit == 0) else 0
        matches += agreement
        used += 1

    if used == 0:
        return False

    ratio = matches / used
    return bool(ratio >= threshold)


def verify_voice_protection(audio_data, sample_rate: int = 16000):
    """Return a stronger protection verdict using a SHA256-derived watermark signature."""
    watermarked = detect_watermark(audio_data, sample_rate=sample_rate)
    status = "protected" if watermarked else "needs_verification"
    return {
        "watermark_detected": watermarked,
        "protection_status": status,
        "watermark_key": WATERMARK_KEY,
        "watermark_hash": hashlib.sha256(WATERMARK_KEY.encode("utf-8")).hexdigest(),
    }


def create_voice_removed_copy(
    audio_data,
    sample_rate: int = 16000,
    watermark_hash: str | None = None,
) -> bytes:
    """Create a silent WAV copy with an optional SHA-256 provenance watermark."""
    signal = np.asarray(audio_data, dtype=np.float64)
    if signal.ndim != 1 or signal.size == 0 or not np.isfinite(signal).all():
        raise ValueError("Voice protection requires a non-empty mono audio signal.")
    if not isinstance(sample_rate, (int, np.integer)) or sample_rate <= 0:
        raise ValueError("Voice protection requires a valid sample rate.")

    wav_buffer = io.BytesIO()
    wavfile.write(wav_buffer, int(sample_rate), np.zeros(signal.shape, dtype=np.int16))
    wav_data = wav_buffer.getvalue()
    if watermark_hash is None:
        return wav_data
    if not re.fullmatch(r"[0-9a-f]{64}", watermark_hash):
        raise ValueError("Watermark must be a lowercase SHA-256 hexadecimal digest.")
    if wav_data[:4] != b"RIFF" or wav_data[8:12] != b"WAVE":
        raise ValueError("Could not add a watermark to the generated WAV file.")

    comment = f"SHA-256:{watermark_hash}".encode("ascii") + b"\0"
    info_chunk = b"ICMT" + struct.pack("<I", len(comment)) + comment
    if len(comment) % 2:
        info_chunk += b"\0"
    watermark_chunk = b"LIST" + struct.pack("<I", len(info_chunk) + 4) + b"INFO" + info_chunk
    watermarked_wav = bytearray(wav_data + watermark_chunk)
    watermarked_wav[4:8] = struct.pack("<I", len(watermarked_wav) - 8)
    return bytes(watermarked_wav)


def save_protected_real_voice(file_path, output_dir: str | None = None):
    """Embed a SHA256-derived watermark into a real voice file and save the protected copy."""
    audio_data, sample_rate = librosa.load(file_path, sr=16000, mono=True)
    protected_signal = embed_watermark(audio_data, sample_rate=sample_rate)

    source_path = Path(file_path)
    if output_dir is None:
        output_dir = source_path.parent
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    protected_name = f"protected_{source_path.name}"
    output_path = output_dir / protected_name

    max_abs = np.max(np.abs(protected_signal)) if protected_signal.size else 1.0
    safe_signal = protected_signal / max(max_abs, 1e-6)
    wav_data = np.int16(np.clip(safe_signal, -1.0, 1.0) * 32767)
    wavfile.write(str(output_path), int(sample_rate), wav_data)
    return str(output_path)
