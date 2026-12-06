# Deepfake Voice Detection

A full-stack web application built with a **React + Vite** frontend and a **FastAPI + Python** backend, backed by **MongoDB**. It provides:

1. **Voice Authenticity Check** — Detects whether an uploaded WAV voice clip is **Real** or **Fake / Spoofed** using a trained Random Forest classifier, logs the result with approximate GPS location, and generates a silent, watermarked copy for real-voice uploads.
2. **Voice Clone & Comparison (User vs. AI)** — Records your voice directly in the browser, clones your voice using **Coqui XTTS-v2**, and compares **User Voice vs. AI-Generated Voice** with Matplotlib **Audio Waveform**, **Frequency Spectrum (FFT)**, and **Spectrogram** plots, signal metadata (`Sampling Rate`, `Amplitude Range`, `Bit Depth`), and mathematical explanations.
3. **Voice Translator** — Transcribes speech with **Faster-Whisper** and translates it into 21 languages.
4. **TOTP Authenticator & Contact Form** — Secures access with a 6-digit authenticator app code and stores contact messages in MongoDB.

---

## Project Layout

```text
deepfake-voice-detection/
├── backend/
│   ├── app/
│   │   ├── db/
│   │   │   ├── database.py          # MongoDB Atlas / local MongoDB connection & indexes
│   │   │   └── models.py            # MongoDB collection names & document builders
│   │   └── services/
│   │       ├── detector.py          # 73-feature extraction + Random Forest classifier
│   │       ├── voice_clone.py       # XTTS-v2 cloning, Matplotlib plots & similarity math
│   │       └── voice_protection.py  # Silent-copy WAV generator with SHA-256 metadata
│   ├── datasets/                    # Sample audio files
│   ├── storage/
│   │   └── voice_detector.joblib    # Pre-trained scikit-learn Random Forest model
│   ├── .env.example                 # Example environment variables
│   ├── main.py                      # FastAPI server and all API endpoints
│   └── requirements.txt             # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── App.jsx                  # Main React UI & navigation
│   │   └── VoiceComparison.jsx      # Browser WAV recorder, XTTS comparison & graphs
│   ├── package.json                 # Frontend dependencies & scripts
│   └── vite.config.js               # Vite dev server & API proxy to port 8000
└── README.md
```

---

## Prerequisites

Before you start, make sure you have:

- **Windows 10 or 11**
- **Python 3.11** (recommended; verify with `py -3.11 --version`)
- **Node.js 18 or newer** with `npm` (verify with `node -v` and `npm -v`)
- **MongoDB Atlas** account (free tier works) or a local MongoDB Community Server
- **Internet connection** (needed for MongoDB Atlas and first-time download of Faster-Whisper & XTTS-v2 models)

---

## Step-by-Step Setup (For Beginners)

Run all commands from the project root folder (`deepfake-voice-detection`).

### Step 1: Clone the Repository

```powershell
git clone https://github.com/Subhranil-23/ai-voice-detect-.git
cd ai-voice-detect-
```

*(If you already have the folder locally, just `cd` into `deepfake-voice-detection`.)*

### Step 2: Create a Python Virtual Environment & Install Backend Packages

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

> **Note:** `backend/requirements.txt` includes `pymongo[srv]` for MongoDB Atlas, `torch` + `torchaudio`, `transformers>=4.33.0,<4.48.0` (pinned for Coqui TTS compatibility), `TTS`, `faster-whisper`, `librosa`, `matplotlib`, `scipy`, and `scikit-learn`. Installing PyTorch and TTS may take a few minutes.

### Step 3: Set Up MongoDB Atlas & Configure `backend/.env`

1. In [MongoDB Atlas](https://www.mongodb.com/atlas), create a free cluster and a database user (username + password).
2. Under **Security → Network Access**, add your current IP address (or `0.0.0.0/0` for development) so your PC can connect.
3. Copy your connection string (`mongodb+srv://...`).
4. Create `backend/.env` from the example file:

   ```powershell
   Copy-Item backend\.env.example backend\.env
   ```

5. Open `backend/.env` and set your MongoDB connection string and database name:

   ```dotenv
   MONGODB_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
   MONGODB_DB_NAME=deepfake_voice_detection
   ```

   *(Never commit `backend/.env` to GitHub—`.gitignore` already excludes it.)*

### Step 4: Install Frontend Dependencies

```powershell
Set-Location frontend
npm install
Set-Location ..
```

---

## Running the Application

You need **two terminals** open at the same time—one for the Python backend and one for the React frontend.

### Terminal 1: Start the Backend (FastAPI)

From `deepfake-voice-detection/`:

```powershell
.\.venv\Scripts\python.exe .\backend\main.py
```

When it starts, you should see:
- `Connected to MongoDB database: deepfake_voice_detection`
- `Uvicorn running on http://127.0.0.1:8000`

### Terminal 2: Start the Frontend (React + Vite)

From `deepfake-voice-detection/`:

```powershell
Set-Location frontend
npm run dev
```

Vite will print a local URL, usually **`http://localhost:5173`**. Open that URL in Chrome or Edge.

---

## How Each Feature Works (User Guide)

### 1. Get Started & TOTP Authenticator
1. Click **Start** on the home screen.
2. Enter your **Name**, select your **Country**, and enter your **10-digit local phone number**.
3. Click **Set Up Free Authenticator**. The backend generates a TOTP secret, stores it in MongoDB (`authenticator_credentials`), and returns a QR code + setup key.
4. Scan the QR code with **Google Authenticator**, **Microsoft Authenticator**, or **Authy** (or click **Copy setup key** and paste it into your app).
   - *Note:* Clicking **Open in Authenticator** only works if your device has an app registered for `otpauth://` links; on Windows desktop, scan the QR code or copy the key instead.
   - Make sure your **PC and phone clocks** are synced (automatic date & time), since TOTP codes expire every 30 seconds.
5. Enter the 6-digit code and click **Continue** to reach **Select the Service**.

### 2. Check Voice Authenticity
1. Choose **Check voice authenticity**.
2. Upload a `.wav` audio file and allow **Browser Location (GPS)** permission when prompted.
3. Click **Detect Deepfake**.
4. The backend extracts **73 acoustic features** (20 MFCC means & stds, RMS energy, spectral centroid/bandwidth/rolloff, zero-crossing rate, pYIN pitch percentiles/std/voiced fraction, spectral flatness, and spectral contrast) and runs the 300-tree `RandomForestClassifier` in `backend/storage/voice_detector.joblib`.
5. Results are logged to MongoDB (`detection_logs`) and `backend/audit_log.csv`. If classified as **Real**, a temporary single-use silent WAV copy with a SHA-256 metadata marker is generated for download.

### 3. Translate Voice to Text
1. Choose **Translate voice to text**.
2. Select a target language (21 supported languages) and upload an audio file (`.wav`, `.mp3`, `.m4a`, `.flac`, `.ogg`, `.webm`).
3. **Faster-Whisper (`small`)** transcribes/translates the speech to English, and `deep-translator` (Google Translate with MyMemory fallback) converts it to the target language.

### 4. Voice Clone & Comparison (User vs. AI)
1. Choose **Voice** (microphone icon) on **Select the Service**.
2. Click **Record Your Voice** (3–10 seconds works best) or upload a `.wav` file.
   - The browser captures mono PCM via Web Audio API and encodes it directly to 16-bit `.wav`.
3. Click **Generate AI Voice & Compare**.
   - **First run only:** Faster-Whisper (`small`, ~500 MB) and Coqui **XTTS-v2** (~2 GB) download and cache locally on your PC. An elapsed & estimated timer tracks progress. Future runs skip downloading.
   - Whisper transcribes what you said, and XTTS-v2 synthesizes an AI-cloned version of your voice speaking that text.
4. View the results:
   - **Similarity Scores:** **MFCC Voiceprint Similarity (%)** and **Overall Feature Similarity (%)** using Cosine Similarity:
     $$\text{Similarity}(\%) = \max\left(0,\min\left(100, \frac{\mathbf{u} \cdot \mathbf{a}}{\|\mathbf{u}\| \|\mathbf{a}\|} \times 100\right)\right)$$
   - **Side-by-Side Audio Players & Detector Scores:** Play both **User Voice** and **AI-Generated Voice** (plus download the AI WAV) and see how the Random Forest detector scores each one.
   - **Matplotlib Comparison Graphs** (with a live **Mathematical Explanation** panel below each):
     - **Audio Waveform:** Time-domain amplitude $x[n]$ vs. time $t[n] = n / f_s$, plus `Sampling Rate`, `Amplitude Range = max(x) - min(x)`, and `Bit Depth`.
     - **Frequency Spectrum (FFT):** Magnitude $|X[k]|$ vs. frequency (Hz) up to the Nyquist limit ($f_s / 2 = 8{,}000\text{ Hz}$).
     - **Spectrogram:** 2D time–frequency power in dB/Hz: $S_{\text{dB}}(t, f) = 10 \cdot \log_{10}(S_{xx}(t, f) + 10^{-40})$.

### 5. Contact Us
- Click **Contact Us** on the home screen to submit your name, email, and message. Submissions are saved to MongoDB (`contact_messages`).

---

## Backend API Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Built-in backend status & evaluation page |
| `POST` | `/predict` | Analyze uploaded audio, log to MongoDB, and create a protected silent WAV for real results |
| `GET` | `/protected-audio/{token}` | Download a temporary, single-use protected WAV |
| `POST` | `/voice-clone-compare` | Transcribe recording, clone voice with XTTS-v2, and return audio + Matplotlib comparison plots |
| `POST` | `/translate` | Detect spoken language and translate speech to the selected target language |
| `POST` | `/otp/setup` | Generate and store a TOTP QR code and setup key |
| `POST` | `/otp/verify` | Verify a 6-digit TOTP code |
| `POST` | `/contact` | Validate and save a contact message to MongoDB |
| `POST` | `/voice-registry/enroll` | Enroll a consent-attested speaker embedding (requires `VOICE_REGISTRY_PLATFORM_KEYS`) |
| `POST` | `/voice-registry/check` | Check a candidate embedding against enrolled voices |
| `POST` | `/voice-registry/authorize-clone` | Authorize or block voice generation against enrolled voices |
| `DELETE` | `/voice-registry/enroll/{registration_id}` | Revoke an enrollment owned by the calling platform |

---

## MongoDB Collections

- `detection_logs` — Voice authenticity predictions, probabilities, SHA-256 hash, timestamp, and optional GPS metadata.
- `authenticator_credentials` — Phone number, TOTP secret, and creation timestamp.
- `contact_messages` — Contact form submissions (`name`, `email`, `message`, `created_at`).
- `voiceprint_registrations` — Shared voice registry embeddings and consent metadata.

---

## Troubleshooting

- **MongoDB connection fails or returns `503`:**
  - Verify `MONGODB_URI` in `backend/.env` is correct and has no unescaped special characters in the password.
  - In MongoDB Atlas **Network Access**, confirm your IP address (or `0.0.0.0/0`) is whitelisted.
- **OTP returns `401 Unauthorized`:**
  - Ensure your Windows PC and your phone both have **automatic date & time** enabled so their TOTP clocks match.
- **First Voice Clone / Translation takes a long time:**
  - Faster-Whisper and XTTS-v2 download (~2.5 GB total) on the very first run. Watch the backend terminal for download progress; subsequent runs use the local cache.
- **`ImportError: cannot import name 'BeamSearchScorer' from 'transformers'`:**
  - Run `.\.venv\Scripts\python.exe -m pip install "transformers>=4.33.0,<4.48.0"`.
- **Frontend cannot reach backend:**
  - Confirm the backend is running at `http://127.0.0.1:8000` in a separate terminal.

---

## Development Checks

```powershell
# Backend Python syntax check
.\.venv\Scripts\python.exe -m py_compile backend\main.py backend\app\db\database.py backend\app\db\models.py backend\app\services\voice_clone.py

# Frontend production build check
Set-Location frontend
npm run build
```
