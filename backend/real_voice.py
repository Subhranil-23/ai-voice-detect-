import os
from gtts import gTTS

# Ensure target folder exists
REAL_DIR = os.path.join("datasets", "bengali", "real")
os.makedirs(REAL_DIR, exist_ok=True)

# Spoken Bengali sentences representing real voice samples
BENGALI_SENTENCES = [
    "নমস্কার, আমি ভালো আছি।",
    "আজকে আবহাওয়া খুব চমৎকার।",
    "বাংলা আমাদের মাতৃভাষা।",
    "প্রযুক্তি প্রতিদিন এগিয়ে চলেছে।",
    "ভয়েস ডিটেকশন সিস্টেম কাজ করছে।",
    "আপনার অ্যাকাউন্টের নিরাপত্তা নিশ্চিত করুন।",
    "কৃত্রিম বুদ্ধিমত্তা শেখা খুব সহজ।",
    "আজকের মূল খবর শুনুন।",
    "আমরা একটি নতুন প্রজেক্ট তৈরি করছি।",
    "ধন্যবাদ আপনার সাথে যোগাযোগের জন্য।"
]

print("Generating 10 real Bengali voice samples using gTTS...\n")

for idx, sentence in enumerate(BENGALI_SENTENCES, start=1):
    output_path = os.path.join(REAL_DIR, f"bengali_real_{idx:04d}.mp3")
    try:
        tts = gTTS(text=sentence, lang='bn', slow=False)
        tts.save(output_path)
        print(f"[{idx}/10] Successfully generated: {output_path}")
    except Exception as e:
        print(f"[{idx}/10] Failed: {e}")

print("\nDone! Check your 'datasets/bengali/real' directory.")
