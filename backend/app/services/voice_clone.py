import base64
import io
import os
import tempfile
from functools import lru_cache
from pathlib import Path

import librosa
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from scipy.fft import fft
from scipy.signal import spectrogram

from app.services.detector import predict_audio

XTTS_SUPPORTED_LANGUAGES = frozenset({
    "en", "es", "fr", "de", "it", "pt", "pl", "tr",
    "ru", "nl", "cs", "ar", "zh-cn", "hu", "ko", "ja", "hi",
})


def resolve_xtts_language(detected_language: str | None) -> str:
    if not detected_language:
        return "en"
    normalized = detected_language.strip().lower().replace("_", "-")
    if normalized in XTTS_SUPPORTED_LANGUAGES:
        return normalized
    if normalized.startswith("zh"):
        return "zh-cn"
    primary = normalized.split("-", 1)[0]
    return primary if primary in XTTS_SUPPORTED_LANGUAGES else "en"


@lru_cache(maxsize=1)
def get_xtts_model():
    os.environ.setdefault("COQUI_TOS_AGREED", "1")
    try:
        import torch
        import transformers

        if not hasattr(transformers, "BeamSearchScorer"):
            try:
                from transformers.generation.beam_search import BeamSearchScorer
                transformers.BeamSearchScorer = BeamSearchScorer
            except ImportError as exc:
                raise RuntimeError(
                    "Incompatible transformers version for Coqui TTS. Run: "
                    ".\\.venv\\Scripts\\python.exe -m pip install \"transformers>=4.33.0,<4.48.0\""
                ) from exc

        # PyTorch 2.6+ defaults torch.load(..., weights_only=True), which breaks Coqui TTS 0.22 checkpoints.
        _original_torch_load = torch.load
        if not getattr(_original_torch_load, "_xtts_patched", False):
            def _compat_torch_load(*args, **kwargs):
                kwargs.setdefault("weights_only", False)
                return _original_torch_load(*args, **kwargs)

            _compat_torch_load._xtts_patched = True
            torch.load = _compat_torch_load

        # Newer torchaudio versions require torchcodec in torchaudio.load; fall back to librosa.
        import torchaudio

        _original_torchaudio_load = torchaudio.load
        if not getattr(_original_torchaudio_load, "_xtts_patched", False):
            def _compat_torchaudio_load(uri, *args, **kwargs):
                try:
                    return _original_torchaudio_load(uri, *args, **kwargs)
                except ImportError:
                    audio_np, sr = librosa.load(str(uri), sr=None, mono=False)
                    if audio_np.ndim == 1:
                        tensor = torch.from_numpy(audio_np).unsqueeze(0).float()
                    else:
                        tensor = torch.from_numpy(audio_np).float()
                    return tensor, int(sr)

            _compat_torchaudio_load._xtts_patched = True
            torchaudio.load = _compat_torchaudio_load

        from TTS.api import TTS
    except ImportError as exc:
        raise RuntimeError(
            "Coqui TTS / PyTorch is not installed. Run: "
            ".\\.venv\\Scripts\\python.exe -m pip install torch torchaudio \"transformers>=4.33.0,<4.48.0\" TTS"
        ) from exc

    device = "cuda" if torch.cuda.is_available() else "cpu"
    return TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)


def _downsample_envelope(audio_data: np.ndarray, points: int = 60) -> list[float]:
    if len(audio_data) == 0:
        return [0.0] * points
    abs_audio = np.abs(audio_data)
    peak = float(np.max(abs_audio))
    if peak > 0:
        abs_audio = abs_audio / peak
    chunks = np.array_split(abs_audio, points)
    return [round(float(np.mean(chunk)) if len(chunk) else 0.0, 4) for chunk in chunks]


def _extract_comparison_metrics(audio_data: np.ndarray, sample_rate: int = 16000) -> dict:
    if len(audio_data) == 0:
        return {
            "duration_s": 0.0,
            "mean_pitch_hz": 0.0,
            "rms_energy": 0.0,
            "spectral_centroid_hz": 0.0,
            "spectral_bandwidth_hz": 0.0,
            "zero_crossing_rate": 0.0,
            "mfcc_means": [0.0] * 20,
            "envelope": [0.0] * 60,
        }

    mfcc = librosa.feature.mfcc(y=audio_data, sr=sample_rate, n_mfcc=20)
    rms = float(np.mean(librosa.feature.rms(y=audio_data)))
    centroid = float(np.mean(librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)))
    bandwidth = float(np.mean(librosa.feature.spectral_bandwidth(y=audio_data, sr=sample_rate)))
    zcr = float(np.mean(librosa.feature.zero_crossing_rate(y=audio_data)))

    yin_pitch = librosa.yin(audio_data, fmin=65, fmax=500, sr=sample_rate)
    valid_pitch = yin_pitch[np.isfinite(yin_pitch) & (yin_pitch > 65) & (yin_pitch < 500)]
    mean_pitch = float(np.mean(valid_pitch)) if len(valid_pitch) else 0.0

    return {
        "duration_s": round(len(audio_data) / sample_rate, 2),
        "mean_pitch_hz": round(mean_pitch, 2),
        "rms_energy": round(rms, 4),
        "spectral_centroid_hz": round(centroid, 1),
        "spectral_bandwidth_hz": round(bandwidth, 1),
        "zero_crossing_rate": round(zcr, 4),
        "mfcc_means": [round(float(v), 3) for v in np.mean(mfcc, axis=1)],
        "envelope": _downsample_envelope(audio_data, points=60),
    }


def _cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    norm_a = float(np.linalg.norm(vec_a))
    norm_b = float(np.linalg.norm(vec_b))
    if norm_a <= 1e-12 or norm_b <= 1e-12:
        return 0.0
    similarity = float(np.dot(vec_a, vec_b) / (norm_a * norm_b))
    return round(max(0.0, min(100.0, similarity * 100.0)), 1)


def _fig_to_data_url(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _generate_comparison_plots(
    user_audio: np.ndarray,
    ai_audio: np.ndarray,
    sample_rate: int = 16000,
) -> dict:
    # 1. Audio Waveform (Time Domain)
    t_user = np.linspace(0, len(user_audio) / sample_rate, num=len(user_audio), endpoint=False)
    t_ai = np.linspace(0, len(ai_audio) / sample_rate, num=len(ai_audio), endpoint=False)
    max_amp = max(
        float(np.max(np.abs(user_audio))) if len(user_audio) else 0.1,
        float(np.max(np.abs(ai_audio))) if len(ai_audio) else 0.1,
        0.05,
    ) * 1.1

    fig_wave, (ax_u, ax_a) = plt.subplots(2, 1, figsize=(8, 5.2), sharex=False)
    ax_u.plot(t_user, user_audio, color="#1f77b4", linewidth=0.7)
    ax_u.set_title("User Voice — Audio Waveform", fontsize=11, fontweight="bold")
    ax_u.set_ylabel("Amplitude")
    ax_u.set_ylim(-max_amp, max_amp)
    ax_u.grid(True, alpha=0.4)

    ax_a.plot(t_ai, ai_audio, color="#d62728", linewidth=0.7)
    ax_a.set_title("AI-Generated Voice — Audio Waveform", fontsize=11, fontweight="bold")
    ax_a.set_xlabel("Time (s)")
    ax_a.set_ylabel("Amplitude")
    ax_a.set_ylim(-max_amp, max_amp)
    ax_a.grid(True, alpha=0.4)
    fig_wave.tight_layout()
    waveform_url = _fig_to_data_url(fig_wave)

    # 2. Frequency Spectrum (FFT)
    spec_u = fft(user_audio)
    freq_u = np.fft.fftfreq(len(spec_u), 1 / sample_rate)
    half_u = len(freq_u) // 2

    spec_a = fft(ai_audio)
    freq_a = np.fft.fftfreq(len(spec_a), 1 / sample_rate)
    half_a = len(freq_a) // 2

    fig_fft, (ax_fu, ax_fa) = plt.subplots(2, 1, figsize=(8, 5.2), sharex=True)
    ax_fu.plot(freq_u[:half_u], np.abs(spec_u[:half_u]), color="#1f77b4", linewidth=0.8)
    ax_fu.set_title("User Voice — Frequency Spectrum (FFT)", fontsize=11, fontweight="bold")
    ax_fu.set_ylabel("Amplitude")
    ax_fu.grid(True, alpha=0.4)

    ax_fa.plot(freq_a[:half_a], np.abs(spec_a[:half_a]), color="#d62728", linewidth=0.8)
    ax_fa.set_title("AI-Generated Voice — Frequency Spectrum (FFT)", fontsize=11, fontweight="bold")
    ax_fa.set_xlabel("Frequency (Hz)")
    ax_fa.set_ylabel("Amplitude")
    ax_fa.grid(True, alpha=0.4)
    fig_fft.tight_layout()
    spectrum_url = _fig_to_data_url(fig_fft)

    # 3. Spectrogram
    epsilon = 1e-40
    fu, tu, sxx_u = spectrogram(user_audio, fs=sample_rate)
    fa, ta, sxx_a = spectrogram(ai_audio, fs=sample_rate)

    fig_spec, (ax_su, ax_sa) = plt.subplots(2, 1, figsize=(8, 5.6))
    mesh_u = ax_su.pcolormesh(tu, fu, 10 * np.log10(sxx_u + epsilon), shading="gouraud")
    ax_su.set_title("User Voice — Spectrogram", fontsize=11, fontweight="bold")
    ax_su.set_ylabel("Frequency (Hz)")
    fig_spec.colorbar(mesh_u, ax=ax_su, label="Power/Frequency (dB/Hz)")

    mesh_a = ax_sa.pcolormesh(ta, fa, 10 * np.log10(sxx_a + epsilon), shading="gouraud")
    ax_sa.set_title("AI-Generated Voice — Spectrogram", fontsize=11, fontweight="bold")
    ax_sa.set_xlabel("Time (s)")
    ax_sa.set_ylabel("Frequency (Hz)")
    fig_spec.colorbar(mesh_a, ax=ax_sa, label="Power/Frequency (dB/Hz)")
    fig_spec.tight_layout()
    spectrogram_url = _fig_to_data_url(fig_spec)

    return {
        "waveform": waveform_url,
        "spectrum": spectrum_url,
        "spectrogram": spectrogram_url,
    }


def _read_signal_metadata(wav_path: str, audio_data: np.ndarray) -> dict:
    raw_audio, raw_sr = sf.read(wav_path)
    bit_depth = int(raw_audio.dtype.itemsize)
    amplitude_range = float(np.max(audio_data) - np.min(audio_data)) if len(audio_data) else 0.0
    return {
        "sampling_rate_hz": int(raw_sr),
        "amplitude_range": amplitude_range,
        "bit_depth_bits": bit_depth,
    }


def clone_and_compare_voice(
    user_wav_path: str,
    spoken_text: str,
    detected_language: str | None = None,
) -> dict:
    xtts_language = resolve_xtts_language(detected_language)
    tts = get_xtts_model()

    ai_wav_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_ai:
            ai_wav_path = tmp_ai.name

        tts.tts_to_file(
            text=spoken_text,
            speaker_wav=user_wav_path,
            language=xtts_language,
            file_path=ai_wav_path,
            split_sentences=False,
        )

        user_audio, _ = librosa.load(user_wav_path, sr=16000, mono=True)
        ai_audio, _ = librosa.load(ai_wav_path, sr=16000, mono=True)

        user_metrics = _extract_comparison_metrics(user_audio, sample_rate=16000)
        ai_metrics = _extract_comparison_metrics(ai_audio, sample_rate=16000)

        mfcc_similarity = _cosine_similarity(
            np.asarray(user_metrics["mfcc_means"], dtype=np.float32),
            np.asarray(ai_metrics["mfcc_means"], dtype=np.float32),
        )
        user_summary_vec = np.asarray(
            [
                *user_metrics["mfcc_means"],
                user_metrics["mean_pitch_hz"],
                user_metrics["rms_energy"],
                user_metrics["spectral_centroid_hz"],
                user_metrics["spectral_bandwidth_hz"],
                user_metrics["zero_crossing_rate"],
            ],
            dtype=np.float32,
        )
        ai_summary_vec = np.asarray(
            [
                *ai_metrics["mfcc_means"],
                ai_metrics["mean_pitch_hz"],
                ai_metrics["rms_energy"],
                ai_metrics["spectral_centroid_hz"],
                ai_metrics["spectral_bandwidth_hz"],
                ai_metrics["zero_crossing_rate"],
            ],
            dtype=np.float32,
        )
        overall_feature_similarity = _cosine_similarity(user_summary_vec, ai_summary_vec)

        user_verdict, user_conf, user_real_p, user_fake_p, _, _ = predict_audio(user_audio)
        ai_verdict, ai_conf, ai_real_p, ai_fake_p, _, _ = predict_audio(ai_audio)

        plots = _generate_comparison_plots(user_audio, ai_audio, sample_rate=16000)
        user_signal_info = _read_signal_metadata(user_wav_path, user_audio)
        ai_signal_info = _read_signal_metadata(ai_wav_path, ai_audio)

        ai_wav_bytes = Path(ai_wav_path).read_bytes()
        ai_audio_data_url = "data:audio/wav;base64," + base64.b64encode(ai_wav_bytes).decode("ascii")

        return {
            "transcript": spoken_text,
            "language": xtts_language,
            "ai_audio_url": ai_audio_data_url,
            "plots": plots,
            "similarity": {
                "mfcc_similarity_pct": mfcc_similarity,
                "feature_similarity_pct": overall_feature_similarity,
            },
            "user_voice": {
                "verdict": user_verdict,
                "confidence": round(float(user_conf), 2),
                "real_probability": round(float(user_real_p), 2),
                "fake_probability": round(float(user_fake_p), 2),
                "signal_info": user_signal_info,
                "metrics": user_metrics,
            },
            "ai_voice": {
                "verdict": ai_verdict,
                "confidence": round(float(ai_conf), 2),
                "real_probability": round(float(ai_real_p), 2),
                "fake_probability": round(float(ai_fake_p), 2),
                "signal_info": ai_signal_info,
                "metrics": ai_metrics,
            },
        }
    finally:
        if ai_wav_path and Path(ai_wav_path).exists():
            Path(ai_wav_path).unlink(missing_ok=True)
