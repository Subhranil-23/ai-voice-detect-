from pathlib import Path
import librosa
import numpy as np

BASE_DIR = Path(__file__).resolve().parent
REAL_DIR = BASE_DIR / "datasets" / "bengali" / "real"
FAKE_DIR = BASE_DIR / "datasets" / "bengali" / "fake"

def extract_mfcc(file_path):
    try:
        audio, sr = librosa.load(file_path, sr=16000, mono=True)
        # Extract 40 MFCCs
        mfccs = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=40)
        # Extract Delta MFCCs (captures speech dynamics)
        delta_mfccs = librosa.feature.delta(mfccs)
        
        # Combine mean and standard deviation for richer features
        combined = np.hstack((np.mean(mfccs.T, axis=0), np.std(mfccs.T, axis=0),
                              np.mean(delta_mfccs.T, axis=0), np.std(delta_mfccs.T, axis=0)))
        return combined
    except Exception as e:
        print(f"❌ Error processing {file_path.name}: {e}")
        return None

def build_dataset():
    features, labels = [], []
    
    print("Extracting features from REAL voices...")
    for file_path in REAL_DIR.glob("*.wav"):
        data = extract_mfcc(file_path)
        if data is not None:
            features.append(data)
            labels.append(0)
            
    print("Extracting features from FAKE voices...")
    for file_path in FAKE_DIR.glob("*.wav"):
        data = extract_mfcc(file_path)
        if data is not None:
            features.append(data)
            labels.append(1)
            
    X = np.array(features)
    y = np.array(labels)
    
    np.save(BASE_DIR / "X.npy", X)
    np.save(BASE_DIR / "y.npy", y)
    print(f"\n🎉 Enhanced feature extraction complete! Total samples: {len(X)}")

if __name__ == "__main__":
    build_dataset()
