from pydantic import BaseModel
import os

# Suppress MediaPipe/GLOG C++ telemetry warnings
os.environ["GLOG_minloglevel"] = "2"


class PipelineConfig(BaseModel):
    yolo_model_path: str = "yolov8n.pt"
    gemma_model_name: str = "gemma4:e2b"
    db_path: str = "sqlite:///security_pipeline.db"
    target_fps: int = 5
    velocity_threshold: float = 5.0
    window_duration_seconds: int = 3
    rolling_buffer_seconds: int = 10
    anomaly_zscore_threshold: float = 2.0
    dashboard_host: str = "127.0.0.1"
    dashboard_port: int = 8000
    retain_raw_clips: bool = False


def get_config() -> PipelineConfig:
    return PipelineConfig()
