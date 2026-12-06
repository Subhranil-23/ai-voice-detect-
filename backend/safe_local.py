import os
import torch

# CRITICAL FIX: Limit CPU threads so your laptop never freezes or hangs
torch.set_num_threads(2)
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"

print("Starting safe local voice cloning environment...")

# Import TTS after throttling the CPU threads
from TTS.api import TTS

# Force CPU mode with low resource usage
device = "cpu"
print("Loading open-source XTTS model (optimized for low CPU usage)...")
tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)

# Define what your cloned voice should say
text_to_speak = "This is my local voice clone running safely on my laptop for free."

# Generate audio using your real-sad reference file
print("Synthesizing audio... (this will run smoothly without lagging your PC)")
tts.tts_to_file(
    text=text_to_speak,
    speaker_wav="real-sad.wav",  # Your reference audio file
    language="en",
    file_path="safe_local_output.wav"
)

print("Success! Your cloned voice audio is saved as 'safe_local_output.wav'.")
