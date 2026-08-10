import os
import urllib.request
import numpy as np
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from pydantic import BaseModel, Field
from typing import List, Dict
from detection.tracker import TrackedObject
from config import get_config


config = get_config()

MODEL_URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task"
MODEL_PATH = "pose_landmarker_lite.task"

if not os.path.exists(MODEL_PATH):
    urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)

base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
options = vision.PoseLandmarkerOptions(
    base_options=base_options,
    output_segmentation_masks=False)
_pose_estimator = vision.PoseLandmarker.create_from_options(options)


class PoseFeatures(BaseModel):
    verticality_ratio: float
    vertical_velocity: float


class TrackPoseHistory(BaseModel):
    track_id: int
    history: List[PoseFeatures] = Field(default_factory=list)


_pose_history: Dict[int, TrackPoseHistory] = {}
_previous_vertical_centroids: Dict[int, float] = {}


def extract_pose_features(frame: np.ndarray, active_tracks: List[TrackedObject]) -> Dict[int, TrackPoseHistory]:
    global _pose_history, _previous_vertical_centroids

    current_track_ids = set()

    for track in active_tracks:
        if track.label != "person":
            continue

        speed = float(np.linalg.norm(track.velocity))
        if speed < config.velocity_threshold:
            continue

        current_track_ids.add(track.track_id)

        bbox = track.bbox_history[-1]
        x1, y1, x2, y2 = map(int, bbox)
        
        x1 = max(0, x1)
        y1 = max(0, y1)
        x2 = min(frame.shape[1], x2)
        y2 = min(frame.shape[0], y2)

        if x2 <= x1 or y2 <= y1:
            continue

        crop = frame[y1:y2, x1:x2]
        crop_rgb = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=crop_rgb)
        
        results = _pose_estimator.detect(mp_image)
        
        if not results.pose_landmarks:
            continue

        landmarks = results.pose_landmarks[0]
        
        shoulder_y = (landmarks[11].y + landmarks[12].y) / 2.0
        hip_y = (landmarks[23].y + landmarks[24].y) / 2.0
        ankle_y = (landmarks[27].y + landmarks[28].y) / 2.0
                   
        upper_body_height = abs(hip_y - shoulder_y)
        lower_body_height = abs(ankle_y - hip_y)
        
        verticality_ratio = upper_body_height / max(0.001, lower_body_height)
        vertical_centroid = (shoulder_y + hip_y + ankle_y) / 3.0
        
        prev_centroid = _previous_vertical_centroids.get(track.track_id, vertical_centroid)
        vertical_velocity = vertical_centroid - prev_centroid
        _previous_vertical_centroids[track.track_id] = vertical_centroid

        features = PoseFeatures(
            verticality_ratio=verticality_ratio,
            vertical_velocity=vertical_velocity
        )

        if track.track_id not in _pose_history:
            _pose_history[track.track_id] = TrackPoseHistory(track_id=track.track_id)
            
        _pose_history[track.track_id].history.append(features)
        
        if len(_pose_history[track.track_id].history) > 30:
            _pose_history[track.track_id].history.pop(0)

    lost_ids = set(_pose_history.keys()) - set([t.track_id for t in active_tracks])
    for l_id in lost_ids:
        del _pose_history[l_id]
        if l_id in _previous_vertical_centroids:
            del _previous_vertical_centroids[l_id]

    return _pose_history
