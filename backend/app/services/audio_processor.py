import io
import base64
import librosa
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def process_audio_bytes(contents: bytes):
    """Loads raw audio bytes and resamples to 16 kHz mono waveform."""
    audio_data, sr = librosa.load(io.BytesIO(contents), sr=16000, mono=True)
    return audio_data, sr

def generate_spectrogram_base64(audio_data: np.ndarray, sr: int = 16000) -> str:
    """Generates a Mel-Spectrogram image encoded in base64."""
    plt.figure(figsize=(8, 3))
    S = librosa.feature.melspectrogram(y=audio_data, sr=sr, n_mels=128, fmax=8000)
    S_dB = librosa.power_to_db(S, ref=np.max)
    
    plt.imshow(S_dB, aspect='auto', origin='lower', cmap='magma')
    plt.title("Acoustic Mel-Spectrogram Analysis", fontsize=10)
    plt.colorbar(format='%+2.0f dB')
    plt.tight_layout()
    
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close()
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')

def process_audio(contents: bytes):
    """Process audio file and return audio data with spectrogram."""
    audio_data, sr = process_audio_bytes(contents)
    spectrogram_base64 = generate_spectrogram_base64(audio_data, sr)
    return audio_data, spectrogram_base64
