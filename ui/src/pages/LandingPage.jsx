import { Link } from 'react-router-dom';

export default function LandingPage() {
  return (
    <>
      {/* ── Hero ─────────────────────────────────── */}
      <section className="hero" id="hero-section">
        <span className="hero-badge">
          <span className="dot" />
          Powered by Gemma&nbsp;4
        </span>

        <h1>
          <span className="gradient-text">AI-Powered</span>{' '}
          Security Intelligence
        </h1>

        <p className="hero-subtitle">
          Real-time multimodal incident triaging with dual-layer reasoning,
          automated privacy de-identification, and severity-graded briefings
          — all running locally on your hardware.
        </p>

        <div className="hero-actions">
          <Link to="/demo" className="btn btn-primary" id="hero-try-demo">
            Try Demo
          </Link>
          <Link to="/feed" className="btn btn-secondary" id="hero-view-feed">
            View Incident Feed
          </Link>
        </div>
      </section>

      {/* ── How It Works ─────────────────────────── */}
      <section className="section" id="how-it-works">
        <div className="section-header">
          <span className="section-label">How It Works</span>
          <h2 className="section-title">Three Steps to Safer Spaces</h2>
          <p className="section-desc">
            Upload any security footage and let the pipeline handle everything from detection to actionable briefings.
          </p>
        </div>

        <div className="steps-grid">
          <div className="step-card">
            <div className="step-number">1</div>
            <h3>Upload Footage</h3>
            <p>
              Drop any MP4 video file. The pipeline begins streaming frames
              through YOLOv8 object detection and ByteTrack in real time.
            </p>
          </div>
          <div className="step-card">
            <div className="step-number">2</div>
            <h3>AI Analyzes</h3>
            <p>
              Dual-layer Gemma reasoning evaluates rolling 3-second windows.
              Layer 1 triages with high recall; Layer 2 verifies with high
              precision using the video clip.
            </p>
          </div>
          <div className="step-card">
            <div className="step-number">3</div>
            <h3>Get Briefings</h3>
            <p>
              Confirmed incidents are stored with severity grades, privacy-blurred
              clips, and natural-language briefings ready for security operators.
            </p>
          </div>
        </div>
      </section>

      {/* ── Features ─────────────────────────────── */}
      <section className="section" id="features-section">
        <div className="section-header">
          <span className="section-label">Capabilities</span>
          <h2 className="section-title">Built for Real-World Security</h2>
          <p className="section-desc">
            Every component designed for accuracy, speed, and privacy compliance.
          </p>
        </div>

        <div className="features-grid">
          <div className="feature-card">
            <div className="feature-icon detect">RT</div>
            <h3>Real-Time Detection</h3>
            <p>
              YOLOv8 nano detection at 5 FPS with ByteTrack multi-object tracking
              and velocity-gated MediaPipe pose estimation for fast-moving individuals.
            </p>
          </div>
          <div className="feature-card">
            <div className="feature-icon reason">AI</div>
            <h3>Dual-Layer AI Reasoning</h3>
            <p>
              Layer 1 uses structured context for high-recall triage. Layer 2
              ingests the actual de-identified video clip for multimodal
              high-precision confirmation via Gemma 4.
            </p>
          </div>
          <div className="feature-card">
            <div className="feature-icon privacy">PV</div>
            <h3>Privacy-First Design</h3>
            <p>
              Automated IoU-based de-identification aggressively blurs uninvolved
              bystanders before any clip reaches Layer 2 or the operator dashboard.
            </p>
          </div>
          <div className="feature-card">
            <div className="feature-icon alert">AL</div>
            <h3>Instant Severity Alerts</h3>
            <p>
              Incidents are graded into monitor, notify, and dispatch severity
              levels with natural-language briefings and automated operator
              notifications.
            </p>
          </div>
        </div>
      </section>

      {/* ── Stats ────────────────────────────────── */}
      <div className="stats-bar" id="stats-section">
        <div className="stat-item">
          <div className="stat-value">&lt; 8s</div>
          <div className="stat-label">End-to-End Latency</div>
        </div>
        <div className="stat-item">
          <div className="stat-value">2-Layer</div>
          <div className="stat-label">Verification Pipeline</div>
        </div>
        <div className="stat-item">
          <div className="stat-value">On-Device</div>
          <div className="stat-label">Local Processing</div>
        </div>
        <div className="stat-item">
          <div className="stat-value">24/7</div>
          <div className="stat-label">Continuous Monitoring</div>
        </div>
      </div>

      {/* ── Footer ───────────────────────────────── */}
      <footer className="footer" id="footer">
        <p>
          Built with <a href="https://ai.google.dev/gemma" target="_blank" rel="noopener noreferrer">Gemma</a>,
          YOLOv8, MediaPipe &amp; FastAPI.
          &nbsp;·&nbsp; GlassBox.AI © {new Date().getFullYear()}
        </p>
      </footer>
    </>
  );
}
