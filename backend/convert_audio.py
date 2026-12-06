from pathlib import Path
import subprocess
import imageio_ffmpeg

BASE_DIR = Path(__file__).parent.parent if "backend" in str(Path(__file__).parent) else Path(__file__).parent
DATASETS_DIR = BASE_DIR / "datasets"

SUPPORTED_EXTENSIONS = {".wav", ".mp3", ".flac", ".ogg", ".m4a", ".webm", ".aac"}


def convert_with_ffmpeg(input_file: Path, ffmpeg_exe: str) -> bool:
    """Converts ANY audio file/container into standard 16-bit PCM WAV at 16kHz mono."""
    if input_file.stat().st_size == 0:
        print(f"⚠️ Skipped 0-byte empty file: {input_file.name}")
        return False

    temp_output = input_file.with_name(f"{input_file.stem}_fixed.wav")

    cmd = [
        ffmpeg_exe,
        "-y",                     # Overwrite output if exists
        "-i", str(input_file),    # Input file
        "-ar", "16000",           # 16 kHz sample rate (ML standard)
        "-ac", "1",               # Mono channel
        "-c:a", "pcm_s16le",      # Standard 16-bit PCM WAV codec
        str(temp_output)
    ]

    try:
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode == 0 and temp_output.exists():
            # Replace original file with the cleanly converted WAV
            input_file.unlink(missing_ok=True)
            temp_output.rename(input_file.with_suffix(".wav"))
            return True
        else:
            print(f"❌ FFmpeg error on '{input_file.name}': {result.stderr.splitlines()[-1] if result.stderr else 'Unknown error'}")
            if temp_output.exists():
                temp_output.unlink()
            return False
    except Exception as e:
        print(f"❌ Exception converting '{input_file.name}': {e}")
        if temp_output.exists():
            temp_output.unlink()
        return False


def batch_fix_datasets():
    if not DATASETS_DIR.exists():
        print(f"Directory not found: {DATASETS_DIR}")
        return

    try:
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:
        print(f"Failed to locate FFmpeg executable: {e}")
        return

    audio_files = [
        f for f in DATASETS_DIR.rglob("*") 
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    ]

    if not audio_files:
        print(f"No audio files found inside '{DATASETS_DIR}'.")
        return

    print(f"Found {len(audio_files)} audio file(s). Repairing audio formats using FFmpeg...\n")
    fixed_count = 0

    for file_path in audio_files:
        if convert_with_ffmpeg(file_path, ffmpeg_exe):
            rel_path = file_path.relative_to(DATASETS_DIR)
            print(f"✅ Repaired & Standardized: {rel_path}")
            fixed_count += 1

    print(f"\nDone! {fixed_count}/{len(audio_files)} files successfully converted to true 16-bit PCM WAV.")


if __name__ == "__main__":
    batch_fix_datasets()
