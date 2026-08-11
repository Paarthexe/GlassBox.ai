import { Link } from 'react-router-dom';

export default function LandingPage() {
  return (
    <>
      {/* ── Hero ─────────────────────────────────── */}
      <section className="hero" id="hero-section">
        <span className="hero-badge">
          <span className="dot" />
          Open Source
        </span>

        <h1>
          <span className="gradient-text">Automated</span> Security Monitoring
        </h1>

        <p className="hero-subtitle">
          Upload footage, get structured incident reports. Dual-layer verification
          reduces false positives while keeping recall high. Everything runs locally.
        </p>

        <div className="hero-actions">
          <Link to="/demo" className="btn btn-primary" id="hero-try-demo">
            Run Demo
          </Link>
          <Link to="/feed" className="btn btn-secondary" id="hero-view-feed">
            View Incidents
          </Link>
        </div>
      </section>

      {/* ── How It Works ─────────────────────────── */}
      <section className="section" id="how-it-works">
        <div className="section-header">
          <span className="section-label">Pipeline</span>
          <h2 className="section-title">How It Works</h2>
          <p className="section-desc">
            Drop a video file. The pipeline handles detection, reasoning, privacy, and reporting.
          </p>
        </div>

        <div className="steps-grid">
          <div className="step-card">
            <div className="step-number">1</div>
            <h3>Ingest</h3>
            <p>
              Frames are streamed through YOLOv8 object detection and ByteTrack
              multi-object tracking at 5 FPS. Fast-moving people get pose estimation
              via MediaPipe.
            </p>
          </div>
          <div className="step-card">
            <div className="step-number">2</div>
            <h3>Reason</h3>
            <p>
              Rolling 3-second windows are summarized and sent to a dual-layer
              Gemma pipeline. Layer 1 triages with high recall. Layer 2 verifies
              using the de-identified clip.
            </p>
          </div>
          <div className="step-card">
            <div className="step-number">3</div>
            <h3>Report</h3>
            <p>
              Confirmed incidents get severity grades (monitor / notify / dispatch),
              privacy-blurred clips, and plain-language briefings. False alarms are
              discarded automatically.
            </p>
          </div>
        </div>
      </section>

      {/* ── Features ─────────────────────────────── */}
      <section className="section" id="features-section">
        <div className="section-header">
          <span className="section-label">Capabilities</span>
          <h2 className="section-title">What It Detects</h2>
          <p className="section-desc">
            Built around heuristic short-circuits and LLM fallback for coverage.
          </p>
        </div>

        <div className="features-grid">
          <div className="feature-card">
            <div className="feature-icon detect">⚡</div>
            <h3>Object Detection & Tracking</h3>
            <p>
              YOLOv8 nano + ByteTrack with custom re-identification for lost tracks.
              Velocity-gated MediaPipe pose estimation on fast-moving individuals only.
            </p>
          </div>
          <div className="feature-card">
            <div className="feature-icon reason">◇</div>
            <h3>Dual-Layer Verification</h3>
            <p>
              Layer 1 uses heuristic short-circuits (proximity, pose, displacement)
              for sub-second triage. Layer 2 runs Gemma for confirmation using
              structured context and the video clip.
            </p>
          </div>
          <div className="feature-card">
            <div className="feature-icon privacy">⊘</div>
            <h3>Privacy De-identification</h3>
            <p>
              IoU-based blurring of uninvolved bystanders before any clip reaches
              Layer 2 or the operator dashboard. Raw clips are deleted by default.
            </p>
          </div>
          <div className="feature-card">
            <div className="feature-icon alert">△</div>
            <h3>Severity-Graded Alerts</h3>
            <p>
              Three tiers — monitor, notify, dispatch — with natural-language
              briefings. Sustained altercations bypass Layer 2 for immediate
              critical escalation.
            </p>
          </div>
        </div>
      </section>

      {/* ── Tech Stack ───────────────────────────── */}
      <div className="tech-bar" id="tech-section">
        <span className="tech-item">YOLOv8</span>
        <span className="tech-item">ByteTrack</span>
        <span className="tech-item">MediaPipe</span>
        <span className="tech-item">Gemma</span>
        <span className="tech-item">FastAPI</span>
        <span className="tech-item">SQLite</span>
      </div>

      {/* ── Footer ───────────────────────────────── */}
      <footer className="footer" id="footer">
        <p>
          Built with{' '}
          <a href="https://ai.google.dev/gemma" target="_blank" rel="noopener noreferrer">Gemma</a>,
          YOLOv8, MediaPipe & FastAPI.
          &nbsp;·&nbsp; GlassBox © {new Date().getFullYear()}
        </p>
      </footer>
    </>
  );
}
