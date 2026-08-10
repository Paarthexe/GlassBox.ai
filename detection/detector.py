import numpy as np
import threading
from pydantic import BaseModel
from typing import List
from ultralytics import YOLO
from config import get_config


config = get_config()
_model: YOLO | None = None
_lock = threading.Lock()


class Detection(BaseModel):
    label: str
    confidence: float
    xyxy: List[float]


def load_detector() -> None:
    global _model
    if _model is None:
        _model = YOLO(config.yolo_model_path)


def detect_objects(frame: np.ndarray) -> List[Detection]:
    if _model is None:
        load_detector()

    with _lock:
        results = _model(frame, verbose=False, imgsz=640)[0]
    detections = []

    allowed_labels = {"person", "car", "truck", "bus", "motorcycle"}

    for box in results.boxes:
        conf = float(box.conf[0].cpu().numpy())
        if conf < 0.25:
            continue
            
        cls_id = int(box.cls[0].cpu().numpy())
        label = results.names[cls_id]
        
        if label not in allowed_labels:
            continue

        coords = box.xyxy[0].cpu().numpy().tolist()

        detections.append(
            Detection(
                label=label,
                confidence=conf,
                xyxy=coords
            )
        )

    return detections


def should_sample_frame(frame_index: int, source_fps: float) -> bool:
    if config.target_fps >= source_fps:
        return True
    
    interval = source_fps / config.target_fps
    return int(frame_index % interval) == 0
