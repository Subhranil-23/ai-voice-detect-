import React, { useCallback, useEffect, useState } from 'react';

function formatTimestamp(isoString) {
  if (!isoString) return '—';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}

export default function UsersHistory({ apiFetch, apiUrl, onBack }) {
  const [activeTab, setActiveTab] = useState('users');
  const [historyFilter, setHistoryFilter] = useState('all'); // 'all' | 'comparison' | 'detection'
  const [selectedPhone, setSelectedPhone] = useState('');
  const [selectedUserName, setSelectedUserName] = useState('');

  const [users, setUsers] = useState([]);
  const [voiceTests, setVoiceTests] = useState([]);
  const [detectionLogs, setDetectionLogs] = useState([]);
  const [expandedId, setExpandedId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const loadData = useCallback(
    async (phoneFilter = selectedPhone) => {
      setLoading(true);
      setError('');
      try {
        const historyQuery = phoneFilter
          ? `/history?phone_number=${encodeURIComponent(phoneFilter)}`
          : '/history';

        const [usersRes, historyRes] = await Promise.all([
          apiFetch('/users'),
          apiFetch(historyQuery),
        ]);

        const usersData = await usersRes.json().catch(() => ({}));
        if (!usersRes.ok) {
          throw new Error(usersData.detail || 'Could not load users.');
        }

        const historyData = await historyRes.json().catch(() => ({}));
        if (!historyRes.ok) {
          throw new Error(historyData.detail || 'Could not load history logs.');
        }

        setUsers(Array.isArray(usersData.users) ? usersData.users : []);
        setVoiceTests(
          Array.isArray(historyData.voice_comparison_tests)
            ? historyData.voice_comparison_tests
            : []
        );
        setDetectionLogs(
          Array.isArray(historyData.detection_logs)
            ? historyData.detection_logs
            : []
        );
      } catch (err) {
        setError(
          err instanceof TypeError
            ? 'Cannot reach the backend. Start FastAPI on port 8000 and try again.'
            : err.message
        );
      } finally {
        setLoading(false);
      }
    },
    [apiFetch, selectedPhone]
  );

  useEffect(() => {
    loadData(selectedPhone);
  }, [loadData, selectedPhone]);

  const handleViewUserHistory = (user) => {
    setSelectedPhone(user.phone_number || '');
    setSelectedUserName(user.name || user.phone_number || 'User');
    setActiveTab('history');
  };

  const handleClearUserFilter = () => {
    setSelectedPhone('');
    setSelectedUserName('');
  };

  return (
    <div className="max-w-3xl w-full bg-cyan-700/90 backdrop-blur-xl border border-cyan-300/60 rounded-2xl shadow-2xl p-8">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
        <div>
          <h2 className="text-lg font-bold text-white">Users &amp; History Log</h2>
          <p className="text-xs text-cyan-100/80">
            View registered users, voice comparison tests, and detection logs stored in MongoDB.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => loadData(selectedPhone)}
            disabled={loading}
            className="rounded-lg border border-cyan-300/40 bg-cyan-950/60 px-3 py-1.5 text-xs font-semibold text-cyan-100 hover:bg-cyan-900/80 disabled:opacity-50 transition"
          >
            {loading ? 'Refreshing...' : 'Refresh'}
          </button>
          <button
            type="button"
            onClick={onBack}
            className="text-xs text-pink-300 hover:text-pink-200 font-medium"
          >
            ← Back
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 mb-5">
        <button
          type="button"
          onClick={() => setActiveTab('users')}
          className={`flex-1 py-2.5 px-4 rounded-xl text-xs font-bold transition ${
            activeTab === 'users'
              ? 'bg-gradient-to-r from-pink-500 to-purple-600 text-white shadow-md'
              : 'bg-cyan-950/50 text-cyan-100 border border-cyan-300/30 hover:bg-cyan-900/60'
          }`}
        >
          Users ({users.length})
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('history')}
          className={`flex-1 py-2.5 px-4 rounded-xl text-xs font-bold transition ${
            activeTab === 'history'
              ? 'bg-gradient-to-r from-pink-500 to-purple-600 text-white shadow-md'
              : 'bg-cyan-950/50 text-cyan-100 border border-cyan-300/30 hover:bg-cyan-900/60'
          }`}
        >
          History Log ({voiceTests.length + detectionLogs.length})
        </button>
      </div>

      {error && (
        <div className="mb-4 p-3 rounded-xl bg-red-950/80 border border-red-500/50 text-red-200 text-xs">
          {error}
        </div>
      )}

      {/* USERS TAB */}
      {activeTab === 'users' && (
        <div className="space-y-3 max-h-[60vh] overflow-y-auto pr-1">
          {!loading && users.length === 0 && !error && (
            <div className="rounded-xl border border-cyan-300/30 bg-cyan-950/40 p-6 text-center text-xs text-cyan-100/80">
              No users stored yet. Complete the Get Started form to register a user.
            </div>
          )}

          {users.map((user) => (
            <div
              key={user.id || user.phone_number}
              className="rounded-xl border border-cyan-300/30 bg-slate-950/60 p-4 flex flex-wrap items-center justify-between gap-3"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-white">
                    {user.name || 'Unnamed User'}
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                      user.otp_verified
                        ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-400/40'
                        : 'bg-amber-500/20 text-amber-200 border border-amber-400/40'
                    }`}
                  >
                    {user.otp_verified ? 'Verified' : 'Pending OTP'}
                  </span>
                </div>
                <p className="text-xs text-cyan-200">
                  {user.phone_number} {user.country ? `· ${user.country}` : ''}
                </p>
                <p className="text-[11px] text-gray-300">
                  Joined: {formatTimestamp(user.created_at)}
                  {user.last_verified_at
                    ? ` · Last verified: ${formatTimestamp(user.last_verified_at)}`
                    : ''}
                </p>
              </div>

              <div className="flex items-center gap-3">
                <div className="text-right text-[11px] text-gray-300 space-y-0.5">
                  <div>
                    Voice tests:{' '}
                    <span className="font-bold text-pink-300">
                      {user.voice_comparison_count ?? 0}
                    </span>
                  </div>
                  <div>
                    Detections:{' '}
                    <span className="font-bold text-cyan-300">
                      {user.detection_count ?? 0}
                    </span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleViewUserHistory(user)}
                  className="rounded-lg bg-cyan-600/80 hover:bg-cyan-500 px-3 py-2 text-xs font-bold text-white transition"
                >
                  View History
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* HISTORY LOG TAB */}
      {activeTab === 'history' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap gap-2">
              {[
                { id: 'all', label: `All (${voiceTests.length + detectionLogs.length})` },
                { id: 'comparison', label: `Voice Clone & Comparison (${voiceTests.length})` },
                { id: 'detection', label: `Deepfake Detection (${detectionLogs.length})` },
              ].map((pill) => (
                <button
                  key={pill.id}
                  type="button"
                  onClick={() => setHistoryFilter(pill.id)}
                  className={`rounded-lg px-3 py-1.5 text-[11px] font-semibold transition ${
                    historyFilter === pill.id
                      ? 'bg-cyan-500 text-slate-950'
                      : 'bg-cyan-950/60 text-cyan-100 border border-cyan-300/30 hover:bg-cyan-900/70'
                  }`}
                >
                  {pill.label}
                </button>
              ))}
            </div>

            {selectedPhone && (
              <div className="flex items-center gap-2 rounded-lg bg-pink-500/20 border border-pink-400/40 px-2.5 py-1 text-[11px] text-pink-200">
                <span>
                  Filtered: <strong>{selectedUserName}</strong> ({selectedPhone})
                </span>
                <button
                  type="button"
                  onClick={handleClearUserFilter}
                  className="underline hover:text-white font-semibold"
                >
                  Show All
                </button>
              </div>
            )}
          </div>

          <div className="space-y-3 max-h-[55vh] overflow-y-auto pr-1">
            {!loading &&
              voiceTests.length === 0 &&
              detectionLogs.length === 0 &&
              !error && (
                <div className="rounded-xl border border-cyan-300/30 bg-cyan-950/40 p-6 text-center text-xs text-cyan-100/80">
                  No test history found yet.
                </div>
              )}

            {(historyFilter === 'all' || historyFilter === 'comparison') &&
              voiceTests.map((test) => {
                const cardKey = `vc-${test.id}`;
                const isExpanded = expandedId === cardKey;
                const userMetrics = test.user_voice?.metrics || {};
                const aiMetrics = test.ai_voice?.metrics || {};

                return (
                  <div
                    key={cardKey}
                    className="rounded-xl border border-pink-400/30 bg-slate-950/65 p-4 space-y-2"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="rounded-md bg-pink-500/20 border border-pink-400/40 px-2 py-0.5 text-[10px] font-bold text-pink-200">
                          Voice Clone &amp; Comparison
                        </span>
                        <span className="text-xs font-bold text-white">
                          {test.user_name || 'Guest User'}
                        </span>
                        {test.phone_number && (
                          <span className="text-[11px] text-cyan-200">{test.phone_number}</span>
                        )}
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-[11px] text-gray-300">
                          {formatTimestamp(test.created_at)}
                        </span>
                        <button
                          type="button"
                          onClick={() => setExpandedId(isExpanded ? null : cardKey)}
                          className="rounded-md border border-cyan-300/30 bg-cyan-950/60 px-2 py-0.5 text-[10px] font-semibold text-cyan-200 hover:bg-cyan-900/80 transition"
                        >
                          {isExpanded ? 'Hide Details' : 'Full Details'}
                        </button>
                      </div>
                    </div>

                    {test.transcript && (
                      <p className="text-xs text-gray-200">
                        <span className="text-gray-400">Transcript ({test.language}):</span> “
                        {test.transcript}”
                      </p>
                    )}

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
                      <div className="rounded-lg bg-black/30 p-2">
                        <div className="text-gray-400">MFCC Similarity</div>
                        <div className="font-bold text-cyan-300">
                          {test.similarity?.mfcc_similarity_pct ?? '—'}%
                        </div>
                      </div>
                      <div className="rounded-lg bg-black/30 p-2">
                        <div className="text-gray-400">Feature Similarity</div>
                        <div className="font-bold text-pink-300">
                          {test.similarity?.feature_similarity_pct ?? '—'}%
                        </div>
                      </div>
                      <div className="rounded-lg bg-black/30 p-2">
                        <div className="text-gray-400">User Voice</div>
                        <div className="font-bold text-emerald-300">
                          {test.user_voice?.verdict ?? '—'} ({test.user_voice?.confidence ?? '—'}%)
                        </div>
                      </div>
                      <div className="rounded-lg bg-black/30 p-2">
                        <div className="text-gray-400">AI Voice</div>
                        <div className="font-bold text-rose-300">
                          {test.ai_voice?.verdict ?? '—'} ({test.ai_voice?.confidence ?? '—'}%)
                        </div>
                      </div>
                    </div>

                    {isExpanded && (
                      <div className="mt-2 pt-3 border-t border-white/10 space-y-2 text-[11px] text-gray-300">
                        {(test.user_audio_file_id || test.ai_audio_file_id) ? (
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pb-1">
                            {test.user_audio_file_id && (
                              <div className="rounded-lg bg-black/35 border border-cyan-400/25 p-2.5 space-y-1.5">
                                <div className="font-bold text-cyan-300">User Recording</div>
                                <audio
                                  controls
                                  preload="none"
                                  src={apiUrl(`/history/audio/${test.user_audio_file_id}`)}
                                  className="w-full h-9"
                                />
                              </div>
                            )}
                            {test.ai_audio_file_id && (
                              <div className="rounded-lg bg-black/35 border border-pink-400/25 p-2.5 space-y-1.5">
                                <div className="font-bold text-pink-300">AI Cloned Voice</div>
                                <audio
                                  controls
                                  preload="none"
                                  src={apiUrl(`/history/audio/${test.ai_audio_file_id}`)}
                                  className="w-full h-9"
                                />
                              </div>
                            )}
                          </div>
                        ) : (
                          <p className="text-[11px] text-gray-400 italic">
                            Audio playback is available for new tests recorded after this update.
                          </p>
                        )}

                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                          <div>
                            <span className="text-gray-400">Country:</span>{' '}
                            {test.country || '—'}
                          </div>
                          <div>
                            <span className="text-gray-400">Audio File:</span>{' '}
                            {test.audio_filename || '—'}
                          </div>
                          <div className="sm:col-span-2 break-all">
                            <span className="text-gray-400">SHA-256:</span>{' '}
                            {test.audio_sha256 || '—'}
                          </div>
                        </div>

                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
                          <div className="rounded-lg bg-black/30 p-2.5 space-y-1">
                            <div className="font-bold text-cyan-300">User Voice Metrics</div>
                            <div>
                              Real: {test.user_voice?.real_probability ?? '—'}% · Fake:{' '}
                              {test.user_voice?.fake_probability ?? '—'}%
                            </div>
                            <div>Mean Pitch: {userMetrics.mean_pitch_hz ?? '—'} Hz</div>
                            <div>
                              Spectral Centroid: {userMetrics.spectral_centroid_hz ?? '—'} Hz
                            </div>
                            <div>
                              Spectral Bandwidth: {userMetrics.spectral_bandwidth_hz ?? '—'} Hz
                            </div>
                            <div>
                              RMS Energy: {userMetrics.rms_energy ?? '—'} · ZCR:{' '}
                              {userMetrics.zero_crossing_rate ?? '—'}
                            </div>
                          </div>

                          <div className="rounded-lg bg-black/30 p-2.5 space-y-1">
                            <div className="font-bold text-pink-300">AI Voice Metrics</div>
                            <div>
                              Real: {test.ai_voice?.real_probability ?? '—'}% · Fake:{' '}
                              {test.ai_voice?.fake_probability ?? '—'}%
                            </div>
                            <div>Mean Pitch: {aiMetrics.mean_pitch_hz ?? '—'} Hz</div>
                            <div>
                              Spectral Centroid: {aiMetrics.spectral_centroid_hz ?? '—'} Hz
                            </div>
                            <div>
                              Spectral Bandwidth: {aiMetrics.spectral_bandwidth_hz ?? '—'} Hz
                            </div>
                            <div>
                              RMS Energy: {aiMetrics.rms_energy ?? '—'} · ZCR:{' '}
                              {aiMetrics.zero_crossing_rate ?? '—'}
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}

            {(historyFilter === 'all' || historyFilter === 'detection') &&
              detectionLogs.map((log) => {
                const isFake = String(log.verdict || '').toLowerCase().includes('fake');
                const cardKey = `det-${log.id}`;
                const isExpanded = expandedId === cardKey;

                return (
                  <div
                    key={cardKey}
                    className="rounded-xl border border-cyan-300/30 bg-slate-950/65 p-4 space-y-2"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="rounded-md bg-cyan-500/20 border border-cyan-400/40 px-2 py-0.5 text-[10px] font-bold text-cyan-200">
                          Deepfake Detection
                        </span>
                        <span className="text-xs font-bold text-white">
                          {log.user_name || 'Guest User'}
                        </span>
                        {log.phone_number && (
                          <span className="text-[11px] text-cyan-200">{log.phone_number}</span>
                        )}
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-[11px] text-gray-300">
                          {formatTimestamp(log.timestamp)}
                        </span>
                        <button
                          type="button"
                          onClick={() => setExpandedId(isExpanded ? null : cardKey)}
                          className="rounded-md border border-cyan-300/30 bg-cyan-950/60 px-2 py-0.5 text-[10px] font-semibold text-cyan-200 hover:bg-cyan-900/80 transition"
                        >
                          {isExpanded ? 'Hide Details' : 'Full Details'}
                        </button>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                      <span
                        className={`font-extrabold ${
                          isFake ? 'text-rose-400' : 'text-emerald-400'
                        }`}
                      >
                        {log.verdict} ({log.confidence}%)
                      </span>
                      <span className="text-[11px] text-gray-300">
                        Real: {log.real_probability}% · Fake: {log.fake_probability}%
                      </span>
                    </div>

                    {log.upload_location_name && (
                      <p className="text-[11px] text-gray-300">
                        Location: {log.upload_location_name}
                      </p>
                    )}

                    {isExpanded && (
                      <div className="mt-2 pt-3 border-t border-white/10 grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px] text-gray-300">
                        <div>
                          <span className="text-gray-400">Country:</span> {log.country || '—'}
                        </div>
                        <div>
                          <span className="text-gray-400">State:</span>{' '}
                          {log.upload_location_state || '—'}
                        </div>
                        <div>
                          <span className="text-gray-400">Building:</span>{' '}
                          {log.upload_building_name || '—'}
                        </div>
                        <div>
                          <span className="text-gray-400">Floor:</span>{' '}
                          {log.upload_floor_number || '—'}
                        </div>
                        <div>
                          <span className="text-gray-400">GPS:</span>{' '}
                          {log.upload_latitude != null && log.upload_longitude != null
                            ? `${log.upload_latitude}, ${log.upload_longitude} (±${Math.round(
                                log.upload_location_accuracy_m || 0
                              )} m)`
                            : '—'}
                        </div>
                        <div>
                          <span className="text-gray-400">Record ID:</span> {log.id}
                        </div>
                        <div className="sm:col-span-2 break-all">
                          <span className="text-gray-400">SHA-256:</span>{' '}
                          {log.audio_sha256 || '—'}
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
          </div>
        </div>
      )}
    </div>
  );
}
