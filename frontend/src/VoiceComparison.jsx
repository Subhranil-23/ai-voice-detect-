import React, { useEffect, useRef, useState } from 'react';

function encodeWavFromFloat32(samples, sampleRate) {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);

  const writeString = (offset, str) => {
    for (let i = 0; i < str.length; i += 1) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  };

  writeString(0, 'RIFF');
  view.setUint32(4, 36 + samples.length * 2, true);
  writeString(8, 'WAVE');
  writeString(12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeString(36, 'data');
  view.setUint32(40, samples.length * 2, true);

  let offset = 44;
  for (let i = 0; i < samples.length; i += 1) {
    const clamped = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(offset, clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff, true);
    offset += 2;
  }

  return new Blob([buffer], { type: 'audio/wav' });
}

function DualLineGraph({ title, subtitle, userValues, aiValues, xLabel }) {
  const width = 460;
  const height = 170;
  const padX = 28;
  const padY = 18;
  const plotW = width - padX * 2;
  const plotH = height - padY * 2;

  const allValues = [...userValues, ...aiValues];
  const minVal = Math.min(...allValues, 0);
  const maxVal = Math.max(...allValues, 1);
  const range = maxVal - minVal || 1;

  const toPoints = (values) =>
    values
      .map((v, idx) => {
        const x = padX + (idx / Math.max(values.length - 1, 1)) * plotW;
        const y = padY + plotH - ((v - minVal) / range) * plotH;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(' ');

  return (
    <div className="rounded-xl border border-cyan-300/30 bg-slate-950/70 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
        <div>
          <h4 className="text-xs font-bold text-white">{title}</h4>
          <p className="text-[10px] text-cyan-200/80">{subtitle}</p>
        </div>
        <div className="flex items-center gap-3 text-[10px] font-semibold">
          <span className="flex items-center gap-1 text-cyan-300">
            <span className="inline-block h-2 w-2 rounded-full bg-cyan-400" />
            User Voice
          </span>
          <span className="flex items-center gap-1 text-pink-300">
            <span className="inline-block h-2 w-2 rounded-full bg-pink-500" />
            AI Voice
          </span>
        </div>
      </div>

      <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto overflow-visible">
        {[0, 0.25, 0.5, 0.75, 1].map((t) => {
          const y = padY + plotH * t;
          return (
            <line
              key={t}
              x1={padX}
              y1={y}
              x2={width - padX}
              y2={y}
              stroke="rgba(148, 163, 184, 0.2)"
              strokeDasharray="3 3"
            />
          );
        })}
        <polyline
          fill="none"
          stroke="#22d3ee"
          strokeWidth="2.2"
          strokeLinejoin="round"
          strokeLinecap="round"
          points={toPoints(userValues)}
        />
        <polyline
          fill="none"
          stroke="#ec4899"
          strokeWidth="2.2"
          strokeLinejoin="round"
          strokeLinecap="round"
          points={toPoints(aiValues)}
        />
        <text x={width / 2} y={height - 2} textAnchor="middle" fill="#94a3b8" fontSize="9">
          {xLabel}
        </text>
      </svg>
    </div>
  );
}

function MetricComparisonChart({ userMetrics, aiMetrics }) {
  const rows = [
    {
      label: 'Mean Pitch',
      unit: 'Hz',
      user: userMetrics.mean_pitch_hz,
      ai: aiMetrics.mean_pitch_hz,
    },
    {
      label: 'Spectral Centroid',
      unit: 'Hz',
      user: userMetrics.spectral_centroid_hz,
      ai: aiMetrics.spectral_centroid_hz,
    },
    {
      label: 'Spectral Bandwidth',
      unit: 'Hz',
      user: userMetrics.spectral_bandwidth_hz,
      ai: aiMetrics.spectral_bandwidth_hz,
    },
    {
      label: 'RMS Energy',
      unit: '',
      user: userMetrics.rms_energy,
      ai: aiMetrics.rms_energy,
    },
    {
      label: 'Zero-Crossing Rate',
      unit: '',
      user: userMetrics.zero_crossing_rate,
      ai: aiMetrics.zero_crossing_rate,
    },
  ];

  return (
    <div className="rounded-xl border border-cyan-300/30 bg-slate-950/70 p-3 space-y-3">
      <div className="flex items-center justify-between">
        <h4 className="text-xs font-bold text-white">Acoustic Feature Comparison (User vs AI)</h4>
        <div className="flex items-center gap-3 text-[10px] font-semibold">
          <span className="flex items-center gap-1 text-cyan-300">
            <span className="inline-block h-2 w-2 rounded-full bg-cyan-400" />
            User
          </span>
          <span className="flex items-center gap-1 text-pink-300">
            <span className="inline-block h-2 w-2 rounded-full bg-pink-500" />
            AI
          </span>
        </div>
      </div>

      <div className="space-y-2.5">
        {rows.map((row) => {
          const maxVal = Math.max(row.user, row.ai, 0.0001);
          const userPct = Math.max(4, Math.round((row.user / maxVal) * 100));
          const aiPct = Math.max(4, Math.round((row.ai / maxVal) * 100));
          const unitSuffix = row.unit ? ` ${row.unit}` : '';

          return (
            <div key={row.label} className="space-y-1">
              <div className="flex justify-between text-[11px] text-gray-200">
                <span className="font-medium">{row.label}</span>
                <span className="text-[10px] text-gray-300">
                  User: <strong className="text-cyan-300">{row.user}{unitSuffix}</strong> · AI:{' '}
                  <strong className="text-pink-300">{row.ai}{unitSuffix}</strong>
                </span>
              </div>
              <div className="space-y-1">
                <div className="h-2 w-full rounded-full bg-white/10 overflow-hidden">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-cyan-400 to-blue-500 transition-all duration-500"
                    style={{ width: `${userPct}%` }}
                  />
                </div>
                <div className="h-2 w-full rounded-full bg-white/10 overflow-hidden">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-pink-500 to-purple-500 transition-all duration-500"
                    style={{ width: `${aiPct}%` }}
                  />
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default function VoiceComparison({ apiFetch, onBack, userProfile }) {
  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [userAudioBlob, setUserAudioBlob] = useState(null);
  const [userAudioUrl, setUserAudioUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [processingElapsed, setProcessingElapsed] = useState(0);
  const [estimatedSeconds, setEstimatedSeconds] = useState(30);
  const [error, setError] = useState('');
  const [comparisonResult, setComparisonResult] = useState(null);
  const [activeChart, setActiveChart] = useState('waveform');

  const streamRef = useRef(null);
  const audioContextRef = useRef(null);
  const processorRef = useRef(null);
  const chunksRef = useRef([]);
  const sampleRateRef = useRef(16000);
  const timerRef = useRef(null);
  const processingTimerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (processingTimerRef.current) clearInterval(processingTimerRef.current);
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
      if (audioContextRef.current) {
        audioContextRef.current.close().catch(() => {});
      }
      if (userAudioUrl) URL.revokeObjectURL(userAudioUrl);
    };
  }, [userAudioUrl]);

  const startRecording = async () => {
    setError('');
    setComparisonResult(null);

    if (!navigator.mediaDevices?.getUserMedia) {
      setError('Microphone recording is not supported in this browser. Upload a WAV file instead.');
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      const audioContext = new AudioCtx();
      const source = audioContext.createMediaStreamSource(stream);
      const processor = audioContext.createScriptProcessor(4096, 1, 1);

      chunksRef.current = [];
      sampleRateRef.current = audioContext.sampleRate;

      processor.onaudioprocess = (event) => {
        const channelData = event.inputBuffer.getChannelData(0);
        chunksRef.current.push(new Float32Array(channelData));
      };

      source.connect(processor);
      processor.connect(audioContext.destination);

      streamRef.current = stream;
      audioContextRef.current = audioContext;
      processorRef.current = processor;

      setRecordingSeconds(0);
      setIsRecording(true);
      timerRef.current = setInterval(() => {
        setRecordingSeconds((prev) => prev + 1);
      }, 1000);
    } catch (micErr) {
      setError(`Microphone access denied or unavailable: ${micErr.message}`);
    }
  };

  const stopRecording = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }

    if (processorRef.current) {
      processorRef.current.disconnect();
      processorRef.current = null;
    }
    if (audioContextRef.current) {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    setIsRecording(false);

    const totalLength = chunksRef.current.reduce((sum, chunk) => sum + chunk.length, 0);
    if (totalLength === 0) {
      setError('No audio was captured. Please try recording again.');
      return;
    }

    const merged = new Float32Array(totalLength);
    let offset = 0;
    for (const chunk of chunksRef.current) {
      merged.set(chunk, offset);
      offset += chunk.length;
    }

    const wavBlob = encodeWavFromFloat32(merged, sampleRateRef.current);
    if (userAudioUrl) URL.revokeObjectURL(userAudioUrl);
    setUserAudioBlob(wavBlob);
    setUserAudioUrl(URL.createObjectURL(wavBlob));
  };

  const handleFileFallback = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    setComparisonResult(null);
    if (userAudioUrl) URL.revokeObjectURL(userAudioUrl);
    setUserAudioBlob(file);
    setUserAudioUrl(URL.createObjectURL(file));
  };

  const handleGenerateAndCompare = async () => {
    if (!userAudioBlob) {
      setError('Please record your voice (or upload a WAV file) first.');
      return;
    }

    const isModelWarmed = localStorage.getItem('xtts_model_warmed') === '1';
    const baseEstimate = isModelWarmed
      ? Math.max(15, Math.round(recordingSeconds * 3 + 12))
      : 150;
    setEstimatedSeconds(baseEstimate);
    setProcessingElapsed(0);
    setLoading(true);
    setError('');
    setComparisonResult(null);

    if (processingTimerRef.current) clearInterval(processingTimerRef.current);
    processingTimerRef.current = setInterval(() => {
      setProcessingElapsed((prev) => prev + 1);
    }, 1000);

    const formData = new FormData();
    const filename = userAudioBlob.name || 'user_recording.wav';
    formData.append('file', userAudioBlob, filename);
    if (userProfile?.name) formData.append('user_name', userProfile.name);
    if (userProfile?.phoneNumber) formData.append('phone_number', userProfile.phoneNumber);
    if (userProfile?.country) formData.append('country', userProfile.country);

    try {
      const response = await apiFetch('/voice-clone-compare', {
        method: 'POST',
        body: formData,
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || 'Voice cloning and comparison failed.');
      }
      localStorage.setItem('xtts_model_warmed', '1');
      setComparisonResult(data);
    } catch (err) {
      setError(
        err instanceof TypeError
          ? 'Cannot reach the backend. Start FastAPI on port 8000 and try again.'
          : err.message
      );
    } finally {
      if (processingTimerRef.current) {
        clearInterval(processingTimerRef.current);
        processingTimerRef.current = null;
      }
      setLoading(false);
    }
  };

  const formatDuration = (secs) => {
    const mins = String(Math.floor(secs / 60)).padStart(2, '0');
    const rem = String(secs % 60).padStart(2, '0');
    return `${mins}:${rem}`;
  };

  return (
    <div className="max-w-2xl w-full bg-cyan-700/90 backdrop-blur-xl border border-cyan-300/60 rounded-2xl shadow-2xl p-8">
      <div className="flex justify-between items-center mb-4">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-950/70 text-cyan-300">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="h-4 w-4">
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3Z" />
              <path strokeLinecap="round" strokeLinejoin="round" d="M19 10v2a7 7 0 0 1-14 0v-2M12 19v3M8 22h8" />
            </svg>
          </span>
          <h2 className="text-lg font-bold text-white">Voice Clone &amp; Comparison</h2>
        </div>
        <button onClick={onBack} className="text-xs text-pink-300 hover:text-pink-200 font-medium">
          ← Back
        </button>
      </div>

      <p className="text-xs text-cyan-100/90 mb-4 leading-relaxed">
        Record your voice (3–10 seconds works best). The backend will generate an AI-cloned version of your voice using XTTS-v2 and compare both voices side by side.
      </p>

      <div className="rounded-xl border border-cyan-300/40 bg-slate-950/50 p-4 space-y-4">
        <div className="flex flex-wrap items-center gap-3">
          {!isRecording ? (
            <button
              type="button"
              onClick={startRecording}
              disabled={loading}
              className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-600 hover:to-blue-700 px-4 py-2.5 text-xs font-bold text-white shadow-md transition disabled:opacity-50"
            >
              <svg viewBox="0 0 24 24" fill="currentColor" className="h-4 w-4">
                <path d="M12 14a3 3 0 0 0 3-3V6a3 3 0 0 0-6 0v5a3 3 0 0 0 3 3Zm5-3a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.92V21h2v-3.08A7 7 0 0 0 19 11h-2Z" />
              </svg>
              Record Your Voice
            </button>
          ) : (
            <button
              type="button"
              onClick={stopRecording}
              className="flex items-center gap-2 rounded-xl bg-rose-600 hover:bg-rose-700 px-4 py-2.5 text-xs font-bold text-white shadow-md animate-pulse"
            >
              <span className="h-2.5 w-2.5 rounded-sm bg-white" />
              Stop Recording ({formatDuration(recordingSeconds)})
            </button>
          )}

          <label className="cursor-pointer rounded-xl border border-cyan-300/40 bg-white/10 hover:bg-white/20 px-3 py-2 text-xs font-semibold text-white transition">
            Or Upload WAV
            <input
              type="file"
              accept=".wav,audio/wav"
              onChange={handleFileFallback}
              disabled={isRecording || loading}
              className="hidden"
            />
          </label>
        </div>

        {userAudioUrl && (
          <div className="rounded-lg bg-black/30 p-3 space-y-1.5">
            <p className="text-[11px] font-semibold text-cyan-200">Your Recorded Voice</p>
            <audio controls src={userAudioUrl} className="w-full h-9" />
          </div>
        )}

        <button
          type="button"
          onClick={handleGenerateAndCompare}
          disabled={!userAudioBlob || isRecording || loading}
          className="w-full py-3.5 bg-gradient-to-r from-pink-500 to-purple-600 hover:from-pink-600 hover:to-purple-700 font-bold rounded-xl shadow-lg transition text-sm text-white disabled:cursor-not-allowed disabled:opacity-40"
        >
          {loading ? 'Generating AI Voice & Comparing...' : 'Generate AI Voice & Compare'}
        </button>

        {loading && (
          <div className="rounded-xl border border-cyan-300/30 bg-black/30 p-3 space-y-2">
            <div className="flex items-center justify-between text-[11px] font-semibold">
              <span className="text-cyan-200">
                Elapsed: {formatDuration(processingElapsed)}
              </span>
              <span className="text-pink-200">
                {processingElapsed < estimatedSeconds
                  ? `Est. remaining: ~${formatDuration(estimatedSeconds - processingElapsed)}`
                  : 'Still working (downloading or synthesizing)...'}
              </span>
            </div>
            <div className="h-2 w-full rounded-full bg-white/10 overflow-hidden">
              <div
                className="h-full rounded-full bg-gradient-to-r from-cyan-400 via-purple-400 to-pink-500 transition-all duration-500"
                style={{
                  width: `${Math.min(95, Math.max(5, Math.round((processingElapsed / estimatedSeconds) * 100)))}%`,
                }}
              />
            </div>
          </div>
        )}
      </div>

      {error && (
        <div className="mt-4 rounded-xl border border-red-500/50 bg-red-950/80 p-3 text-xs text-red-200" role="alert">
          {error}
        </div>
      )}

      {comparisonResult && (
        <div className="mt-6 space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-xl border border-cyan-400/40 bg-slate-950/70 p-3 text-center">
              <p className="text-[10px] uppercase tracking-wider text-cyan-200 font-semibold">
                MFCC Voiceprint Similarity
              </p>
              <p className="mt-1 text-xl font-extrabold text-cyan-300">
                {comparisonResult.similarity.mfcc_similarity_pct}%
              </p>
            </div>
            <div className="rounded-xl border border-pink-400/40 bg-slate-950/70 p-3 text-center">
              <p className="text-[10px] uppercase tracking-wider text-pink-200 font-semibold">
                Overall Feature Similarity
              </p>
              <p className="mt-1 text-xl font-extrabold text-pink-300">
                {comparisonResult.similarity.feature_similarity_pct}%
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="rounded-xl border border-cyan-400/40 bg-slate-950/70 p-3 space-y-2">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-bold text-cyan-300">User Voice</h3>
                <span className="rounded-md bg-cyan-500/20 px-2 py-0.5 text-[10px] font-bold text-cyan-200">
                  {comparisonResult.user_voice.verdict} ({comparisonResult.user_voice.confidence}%)
                </span>
              </div>
              <audio controls src={userAudioUrl} className="w-full h-9" />
              <p className="text-[10px] text-gray-300">
                Duration: {comparisonResult.user_voice.metrics.duration_s}s · Real Prob:{' '}
                {comparisonResult.user_voice.real_probability}%
              </p>
            </div>

            <div className="rounded-xl border border-pink-400/40 bg-slate-950/70 p-3 space-y-2">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-bold text-pink-300">AI-Generated Voice</h3>
                <span className="rounded-md bg-pink-500/20 px-2 py-0.5 text-[10px] font-bold text-pink-200">
                  {comparisonResult.ai_voice.verdict} ({comparisonResult.ai_voice.confidence}%)
                </span>
              </div>
              <audio controls src={comparisonResult.ai_audio_url} className="w-full h-9" />
              <div className="flex items-center justify-between text-[10px] text-gray-300">
                <span>
                  Duration: {comparisonResult.ai_voice.metrics.duration_s}s · Fake Prob:{' '}
                  {comparisonResult.ai_voice.fake_probability}%
                </span>
                <a
                  href={comparisonResult.ai_audio_url}
                  download="ai_cloned_voice.wav"
                  className="font-semibold text-pink-300 underline"
                >
                  Download
                </a>
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-white/15 bg-black/25 px-3 py-2 text-[11px] text-gray-200">
            <span className="font-semibold text-cyan-200">Spoken / Synthesized Text ({comparisonResult.language}):</span>{' '}
            &ldquo;{comparisonResult.transcript}&rdquo;
          </div>

          <div className="flex flex-wrap gap-2">
            {[
              { id: 'waveform', label: 'Audio Waveform' },
              { id: 'spectrum', label: 'Frequency Spectrum (FFT)' },
              { id: 'spectrogram', label: 'Spectrogram' },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveChart(tab.id)}
                className={`rounded-lg px-3 py-1.5 text-[11px] font-bold transition ${
                  activeChart === tab.id
                    ? 'bg-cyan-400 text-slate-950'
                    : 'bg-slate-950/60 text-gray-200 hover:bg-slate-950/80'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {activeChart === 'waveform' && (
            <div className="rounded-xl border border-cyan-300/30 bg-white p-3 space-y-2">
              {comparisonResult.plots?.waveform ? (
                <img
                  src={comparisonResult.plots.waveform}
                  alt="User vs AI Audio Waveform"
                  className="w-full h-auto rounded-lg"
                />
              ) : (
                <DualLineGraph
                  title="Waveform Amplitude Envelope (User vs AI)"
                  subtitle="Normalized amplitude over time (60 frames)"
                  userValues={comparisonResult.user_voice.metrics.envelope}
                  aiValues={comparisonResult.ai_voice.metrics.envelope}
                  xLabel="Time Progression (Normalized Frames)"
                />
              )}
              {comparisonResult.user_voice.signal_info && comparisonResult.ai_voice.signal_info && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-[11px] text-slate-800 bg-slate-100 rounded-lg p-3 font-mono">
                  <div className="space-y-0.5">
                    <p className="font-sans font-bold text-cyan-800 text-xs">User Voice</p>
                    <p>Sampling Rate: {comparisonResult.user_voice.signal_info.sampling_rate_hz} Hz</p>
                    <p>Amplitude Range: {comparisonResult.user_voice.signal_info.amplitude_range}</p>
                    <p>Bit Depth: {comparisonResult.user_voice.signal_info.bit_depth_bits} bits</p>
                  </div>
                  <div className="space-y-0.5">
                    <p className="font-sans font-bold text-rose-700 text-xs">AI-Generated Voice</p>
                    <p>Sampling Rate: {comparisonResult.ai_voice.signal_info.sampling_rate_hz} Hz</p>
                    <p>Amplitude Range: {comparisonResult.ai_voice.signal_info.amplitude_range}</p>
                    <p>Bit Depth: {comparisonResult.ai_voice.signal_info.bit_depth_bits} bits</p>
                  </div>
                </div>
              )}
            </div>
          )}

          {activeChart === 'spectrum' && (
            <div className="rounded-xl border border-cyan-300/30 bg-white p-3">
              {comparisonResult.plots?.spectrum ? (
                <img
                  src={comparisonResult.plots.spectrum}
                  alt="User vs AI Frequency Spectrum (FFT)"
                  className="w-full h-auto rounded-lg"
                />
              ) : (
                <p className="text-xs text-slate-700 text-center py-4">
                  Restart the backend server and click <strong>Generate AI Voice &amp; Compare</strong> again to load the Matplotlib Frequency Spectrum plot.
                </p>
              )}
            </div>
          )}

          {activeChart === 'spectrogram' && (
            <div className="rounded-xl border border-cyan-300/30 bg-white p-3">
              {comparisonResult.plots?.spectrogram ? (
                <img
                  src={comparisonResult.plots.spectrogram}
                  alt="User vs AI Spectrogram"
                  className="w-full h-auto rounded-lg"
                />
              ) : (
                <p className="text-xs text-slate-700 text-center py-4">
                  Restart the backend server and click <strong>Generate AI Voice &amp; Compare</strong> again to load the Matplotlib Spectrogram plot.
                </p>
              )}
            </div>
          )}

          <div className="rounded-xl border border-cyan-300/30 bg-slate-950/75 p-4 space-y-3 text-left">
            <h4 className="text-xs font-bold uppercase tracking-wider text-cyan-300">
              Mathematical Explanation (How the Graphs &amp; Scores Are Calculated)
            </h4>

            <div className="space-y-2.5 text-[11px] leading-relaxed text-gray-200">
              <div className="rounded-lg bg-white/5 p-2.5">
                <p className="font-semibold text-white">1. Voice Similarity (Cosine Similarity)</p>
                <p className="mt-1 font-mono text-[10px] text-cyan-200">
                  Similarity(%) = max(0, min(100, ( (u · a) / (||u|| × ||a||) ) × 100))
                </p>
                <p className="mt-1 text-gray-300">
                  <strong>MFCC Voiceprint Similarity ({comparisonResult.similarity.mfcc_similarity_pct}%)</strong> compares the 20-element mean MFCC vectors of User (<strong>u</strong>) and AI (<strong>a</strong>).{' '}
                  <strong>Overall Feature Similarity ({comparisonResult.similarity.feature_similarity_pct}%)</strong> compares the 25-element combined vector [20 MFCCs, Mean Pitch, RMS Energy, Spectral Centroid, Spectral Bandwidth, ZCR].
                </p>
              </div>

              {activeChart === 'waveform' && (
                <div className="rounded-lg bg-white/5 p-2.5 space-y-1">
                  <p className="font-semibold text-white">2. Audio Waveform (Time-Domain Signal x[n])</p>
                  <p className="font-mono text-[10px] text-cyan-200">
                    t[n] = n / f_s &nbsp;·&nbsp; Amplitude Range = max(x) − min(x) &nbsp;·&nbsp; f_s = 16,000 Hz
                  </p>
                  <p className="text-gray-300">
                    The continuous sound wave is sampled 16,000 times per second into discrete amplitude values x[n]. Plotting t[n] against x[n] shows speech duration, pauses, and loudness peaks for User ({comparisonResult.user_voice.metrics.duration_s}s) vs. AI ({comparisonResult.ai_voice.metrics.duration_s}s).
                  </p>
                </div>
              )}

              {activeChart === 'spectrum' && (
                <div className="rounded-lg bg-white/5 p-2.5 space-y-1">
                  <p className="font-semibold text-white">2. Frequency Spectrum (Fast Fourier Transform)</p>
                  <p className="font-mono text-[10px] text-cyan-200">
                    X[k] = Σ x[n] · e^(−i·2π·k·n / N) &nbsp;·&nbsp; Magnitude = |X[k]| &nbsp;(0 ≤ f_k ≤ f_s / 2)
                  </p>
                  <p className="text-gray-300">
                    Applying the Fast Fourier Transform (FFT) converts the time-domain waveform into frequency bins f_k up to the Nyquist limit (8,000 Hz). Plotting |X[k]| reveals dominant pitch harmonics and spectral energy distribution.
                  </p>
                </div>
              )}

              {activeChart === 'spectrogram' && (
                <div className="rounded-lg bg-white/5 p-2.5 space-y-1">
                  <p className="font-semibold text-white">2. Spectrogram (Time–Frequency Power in dB/Hz)</p>
                  <p className="font-mono text-[10px] text-cyan-200">
                    S_dB(t, f) = 10 · log10( S_xx(t, f) + ε ), &nbsp; ε = 10^(−40)
                  </p>
                  <p className="text-gray-300">
                    The signal is divided into short overlapping windows and transformed with STFT to compute Power Spectral Density S_xx(t, f). Converting to decibels (with ε preventing log(0)) maps bright regions to strong frequencies and dark regions to quiet/absent frequencies over time.
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
