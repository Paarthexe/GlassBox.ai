# Python Security Video Pipeline

This pipeline processes MP4 security video files to produce structured incident detections using a robust three-stage architecture. It ingests video, samples frames for YOLO object detection, tracks movement and relative velocities using ByteTrack, extracts MediaPipe pose signals for fast-moving individuals, and accumulates all contextual signals into 3-second rolling windows. These summaries are evaluated by a high-recall reasoning layer (Layer 1) to quickly flag anomalies or escalating events, utilizing a local Gemma 4 E2B model. If flagged, a continuous 10-second rolling buffer extracts a video clip spanning the event, applies privacy-preserving blurring to innocent bystanders, and passes the multimodal clip to a high-precision reasoning layer (Layer 2) using the same Gemma instance to definitively confirm incidents, lower false alarms, and store the actionable results in a local SQLite database for review via a minimal web dashboard.

## Modules

- `main.py`: Accepts video files, wires the pipeline components together sequentially, and coordinates the end-to-end execution.
- `config.py`: Stores all tunable thresholds, target rates, and database/model paths.
- `detection/detector.py`: Loads the YOLO model once and runs single-frame inference to yield bounding boxes, labels, and confidences.
- `detection/tracker.py`: Wraps ByteTrack to convert raw bounding boxes into stable track IDs across frames with velocity tracking.
- `pose/pose_estimator.py`: Runs MediaPipe on fast-moving tracked persons to extract verticality ratios and centroid velocities without leaking raw keypoints.
- `summary/window_builder.py`: Accumulates frames into 3-second windows to compute displacements and relational distances, yielding a structured LLM prompt payload.
- `summary/anomaly_tracker.py`: Maintains and evaluates statistical z-scores of person/vehicle counts against historical SQLite baseline records.
- `reasoning/schemas.py`: Defines the strictly typed Pydantic models required for the outputs of Layer 1 and Layer 2.
- `reasoning/model_loader.py`: Initializes the Gemma 4 E2B inference client exactly once and manages dual-prompt switching between recall and precision behaviors.
- `reasoning/layer_one.py`: Calls the inference client on window summaries with a high-recall prompt to flag potential incidents.
- `reasoning/layer_two.py`: Evaluates flagged multimodal clips against a high-precision prompt and adversarial counter-arguments to definitively confirm severity.
- `buffer/rolling_buffer.py`: Maintains a strict memory-bound circular buffer of the last 10 seconds of raw decoded video frames and audio.
- `buffer/clip_extractor.py`: Slices a 6-second window around a flagged timestamp from the rolling buffer and muxes the video/audio into a physical file.
- `privacy/deidentifier.py`: Computes intersection-over-union overlaps against flagged bounding boxes to aggressively blur non-involved pedestrians in the clip.
- `feedback/exclusion_store.py`: Persists and checks known false-alarm patterns manually dismissed by operators to preempt future Layer 1 escalations.
- `output/incident_writer.py`: Commits finalized Layer 2 confirmations to the local database and conditionally pushes briefings to webhooks.
- `output/dashboard_server.py`: Runs a lightweight FastAPI/Uvicorn server providing an HTML interface to review incident briefings and raw video evidence.
- `timing/latency_tracker.py`: Tracks and averages the precise milliseconds elapsed across all pipeline boundaries for a given incident, storing metrics in the database.
- `db/models.py`: Defines the SQLAlchemy ORM tables (Baselines, Exclusions, Incidents, Latencies).
- `db/session.py`: Manages the synchronous SQLite engine and connection sessions.

## Setup Instructions

1. Clone or copy the project to a clean environment.
2. Create and activate a fresh virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```
3. Install the specific required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Obtain the `yolov8n.pt` weights (these will auto-download upon first run if missing).
5. Obtain the Gemma 4 E2B weights. You will need a valid HuggingFace token and access. Use the `huggingface-cli` to authenticate:
   ```bash
   huggingface-cli login
   ```
   *Note: Ensure your environment has appropriate CUDA/GPU support installed for local Transformers execution if running on GPU hardware.*

## Execution

Run the pipeline against an MP4 file directly from the CLI. This will spool up the database automatically if it's the first run, load the models into memory once, and stream logs:

```bash
python main.py /path/to/security_footage.mp4
```

## Configuration Guide (`config.py`)

- `yolo_model_path`: Filepath or name of the YOLO model (default: `yolov8n.pt`).
- `gemma_model_name`: The HuggingFace hub path for the LLM inference (default: `google/gemma-4-e2b`).
- `db_path`: The SQLAlchemy connection string for local storage (default: `sqlite:///security_pipeline.db`).
- `target_fps`: The framerate (Hz) at which the pipeline samples and evaluates logic (default: `7`).
- `velocity_threshold`: The minimum speed required to trigger the MediaPipe pose estimator, saving compute (default: `5.0`).
- `window_duration_seconds`: How often (in seconds) the pipeline flushes rolling context to Layer 1 (default: `3`).
- `rolling_buffer_seconds`: Total continuous duration of raw frames kept in RAM to support retrospective clip extraction (default: `10`).
- `anomaly_zscore_threshold`: Statistical threshold beyond which the background crowd baseline is flagged as anomalous (default: `2.0`).
- `dashboard_host`: The bind address for the local web dashboard (default: `127.0.0.1`).
- `dashboard_port`: The port for the local web dashboard (default: `8000`).
- `retain_raw_clips`: If `True`, unblurred clips are left on disk; otherwise, they are safely destroyed post-de-identification (default: `False`).

## Dashboard

Once the pipeline has completed at least one incident escalation, you can launch the interactive review dashboard via:

```bash
python -c "from output.dashboard_server import start_server; start_server()"
```

Navigate to `http://127.0.0.1:8000` in your browser to watch the de-identified clips and optionally mark false alarms to populate the exclusion store.
