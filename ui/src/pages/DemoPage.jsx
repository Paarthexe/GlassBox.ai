import { useState, useEffect, useRef } from 'react';

const API_BASE = '/api';

export default function DemoPage() {
  const [status, setStatus] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [frameTick, setFrameTick] = useState(Date.now());
  const [activeAlert, setActiveAlert] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const seenAlertIds = useRef(new Set());
  const fileInputRef = useRef(null);
  const isInitialLoad = useRef(true);

  const fetchStatus = async () => {
    try {
      const res = await fetch(`${API_BASE}/status`);
      const data = await res.json();
      setStatus(data);
    } catch (e) {
      console.error('Failed to fetch status');
    }
  };

  const fetchIncidents = async () => {
    try {
      const res = await fetch(`${API_BASE}/incidents`);
      const data = await res.json();

      if (isInitialLoad.current) {
        data.forEach((inc) => seenAlertIds.current.add(inc.id));
        isInitialLoad.current = false;
        return;
      }

      const newSevere = data.find(
        (inc) =>
          (inc.severity === 'dispatch' || inc.severity === 'notify') &&
          !seenAlertIds.current.has(inc.id)
      );

      if (newSevere && !activeAlert) {
        setActiveAlert(newSevere);
        seenAlertIds.current.add(newSevere.id);
      }
    } catch (e) {
      console.error('Failed to fetch incidents');
    }
  };

  useEffect(() => {
    fetchStatus();
    fetchIncidents();
    const statusInterval = setInterval(() => {
      fetchStatus();
      fetchIncidents();
    }, 2000);
    const frameInterval = setInterval(() => setFrameTick(Date.now()), 333);
    return () => {
      clearInterval(statusInterval);
      clearInterval(frameInterval);
    };
  }, []);

  const handleFileUpload = async (file) => {
    if (!file) return;
    setIsUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      await fetch(`${API_BASE}/process`, {
        method: 'POST',
        body: formData,
      });
      fetchStatus();
    } catch (e) {
      alert('Failed to upload video');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleInputChange = (e) => {
    handleFileUpload(e.target.files[0]);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFileUpload(file);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setDragActive(true);
  };

  const handleDragLeave = () => setDragActive(false);

  const resetDashboard = async () => {
    try {
      await fetch(`${API_BASE}/reset`, { method: 'POST' });
      setStatus(null);
    } catch (err) {
      console.error(err);
    }
  };

  const isProcessing = status?.is_running || status?.current_video;

  return (
    <div className="demo-page">
      {/* Alert Modal */}
      {activeAlert && (
        <div className="modal-overlay">
          <div className="modal-content">
            <h2>CRITICAL INCIDENT</h2>
            <div style={{ textAlign: 'center', marginBottom: '1.25rem' }}>
              <span className={`badge ${activeAlert.severity}`}>{activeAlert.severity}</span>
            </div>
            {activeAlert.clip_url && (
              <div className="video-container" style={{ marginBottom: '1.25rem' }}>
                <video autoPlay loop muted controls src={`${API_BASE.replace('/api', '')}${activeAlert.clip_url}`} />
              </div>
            )}
            <div className="briefing" style={{ marginBottom: '1.5rem' }}>
              {activeAlert.briefing}
            </div>
            <button
              className="btn btn-primary"
              onClick={() => setActiveAlert(null)}
              style={{ width: '100%' }}
              id="acknowledge-alert"
            >
              Acknowledge Alert
            </button>
          </div>
        </div>
      )}

      {/* Page Header */}
      <div className="demo-header">
        <h1>Run a Demo</h1>
        <p>Upload security footage and watch the AI pipeline process it in real time.</p>
      </div>

      {isProcessing ? (
        <>
          {/* Live Processing View */}
          <div className="processing-layout">
            {/* Video Panel */}
            <div className="panel">
              <div className="panel-header">
                <h2>
                  <span className={`status-dot ${status?.is_running ? 'live' : 'done'}`} />
                  {status?.is_running ? 'Live Feed' : 'Processing Complete'}
                </h2>
                {!status?.is_running && (
                  <button className="btn btn-sm btn-secondary" onClick={resetDashboard} id="upload-new">
                    Upload New Video
                  </button>
                )}
              </div>
              <div className="panel-body">
                <p className="progress-text">{status?.progress_message}</p>
                <img
                  src={`${API_BASE}/stream_frame?t=${frameTick}`}
                  className="live-frame"
                  alt="Live Feed"
                  style={{ marginTop: '1rem' }}
                  onError={(e) => { e.target.style.display = 'none'; }}
                  onLoad={(e) => { e.target.style.display = 'block'; }}
                />
                {status?.last_latency_avg > 0 && (
                  <div className="latency-chip">
                    <span className="dot" />
                    LLM Latency: {status.last_latency_avg.toFixed(2)}s
                  </div>
                )}
              </div>
            </div>

            {/* Reasoning Logs Panel */}
            <div className="panel">
              <div className="panel-header">
                <h2>AI Reasoning</h2>
              </div>
              <div className="panel-body">
                <div className="logs-container">
                  {status?.reasoning_logs?.map((log, i) => (
                    <div key={i} className="log-entry">{log}</div>
                  ))}
                  {(!status?.reasoning_logs || status.reasoning_logs.length === 0) && (
                    <div className="log-entry" style={{ color: 'var(--text-muted)' }}>
                      {status?.is_running
                        ? 'Waiting for first summary window…'
                        : 'No reasoning logs generated.'}
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        </>
      ) : (
        /* Upload Zone */
        <div
          className={`upload-zone ${dragActive ? 'drag-active' : ''}`}
          onClick={() => fileInputRef.current?.click()}
          onDrop={handleDrop}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          id="upload-zone"
        >
          <div className="upload-zone-inner">
            <div className="upload-icon-wrapper"></div>
            <h2>{isUploading ? 'Uploading…' : 'Upload Security Footage'}</h2>
            <p className="upload-hint">Drag & drop or click to select a video file</p>
            <div className="upload-formats">
              <span className="format-tag">MP4</span>
              <span className="format-tag">MPEG</span>
              <span className="format-tag">MPG</span>
            </div>
            <input
              type="file"
              accept="video/mp4,video/mpeg"
              className="file-input"
              ref={fileInputRef}
              onChange={handleInputChange}
              disabled={isUploading}
              id="file-input"
            />
          </div>
        </div>
      )}
    </div>
  );
}
