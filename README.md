# GlassBox AI — Security Pipeline

A real-time security video analysis pipeline that detects, verifies, and redacts safety incidents using computer vision and local LLM reasoning (Gemma). Built to fix the problem of current public security and surveillance system being blackboxes.

---

## Features

- **Real-Time Detection & Tracking**: Combines YOLOv8 and ByteTrack to track people and vehicles across frames.
- **Fast-Path Heuristics**: Detects falls, fights, collisions, and erratic movements instantly using MediaPipe pose estimation and spatial tracking.
- **Dual-Layer LLM Verification**:
  - **Layer 1 (Triage)**: Quickly checks 3-second video windows for potential threats.
  - **Layer 2 (Verification)**: Confirms severity using Gemma to eliminate false alarms before notifying operators.
- **Privacy Redaction**: Automatically blurs bystanders in extracted incident clips to protect privacy.
- **Live Web Dashboard**: Modern React interface to monitor feeds, stream annotated video, and review flagged incident clips.

---

## Quick Start

### 1. Requirements

- Python 3.10+
- Node.js 18+
- [Ollama](https://ollama.com/) running locally with the Gemma model pulled:
  ```bash
  ollama pull gemma4:e2b
  ```

### 2. Backend Setup

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Frontend Setup

```bash
cd ui
npm install
```

---

## Running the Project

### Option A: Run Backend API & Dashboard Server

Start the API server (runs on `http://127.0.0.1:8000`):

```bash
python output/dashboard_server.py
```

### Option B: Process a Video File via CLI

Run the pipeline directly on an MP4 file:

```bash
python main.py /path/to/video.mp4
```

### Start the React Dashboard

In a separate terminal:

```bash
cd ui
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Project Structure

```
security_pipeline/
├── main.py                 # Pipeline entry point & execution loop
├── config.py               # Configurable thresholds and settings
├── detection/              # YOLOv8 object detection & ByteTrack tracking
├── pose/                   # MediaPipe pose estimation & fall/verticality signals
├── summary/                # 3-second window builder & anomaly tracking
├── reasoning/              # Layer 1 & Layer 2 Gemma LLM verification
├── buffer/                 # Continuous 10s rolling memory buffer & clip exporter
├── privacy/                # Automated bystander face/body blurring
├── db/                     # SQLite database models & sessions
├── output/                 # FastAPI dashboard server & incident logger
└── ui/                     # React + Vite web application
```

---

## Configuration (`config.py`)

Key parameters you can adjust in `config.py`:

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `target_fps` | `5` | Sampling rate for detection & tracking |
| `window_duration_seconds` | `3` | Duration of video window sent to Layer 1 |
| `rolling_buffer_seconds` | `10` | Buffer size kept in RAM for clip extraction |
| `gemma_model_name` | `gemma4:e2b` | Ollama model name |
| `db_path` | `sqlite:///security_pipeline.db` | SQLite database connection string |
