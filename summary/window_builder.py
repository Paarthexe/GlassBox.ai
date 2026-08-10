import math
from datetime import datetime
from typing import List, Dict, Optional
from pydantic import BaseModel, Field
from detection.tracker import TrackedObject
from pose.pose_estimator import TrackPoseHistory
from summary.anomaly_tracker import check_and_update_anomaly, AnomalyResult
from config import get_config


config = get_config()


class TrackSummary(BaseModel):
    track_id: int
    label: str
    net_displacement: float
    pose_signals: Optional[Dict[str, float]]
    relative_distances: Dict[int, float]


class WindowSummary(BaseModel):
    timestamp: datetime
    tracks: List[TrackSummary]
    anomaly: Optional[AnomalyResult]
    previous_conclusions: List[str] = Field(default_factory=list)

    def to_llm_prompt_format(self) -> str:
        lines = [f"Time: {self.timestamp.strftime('%H:%M:%S')}"]
        if self.anomaly and self.anomaly.is_anomaly:
            lines.append(f"Statistical Anomaly Detected (Z-score: {self.anomaly.z_score:.1f})")
        
        for t in self.tracks:
            desc = f"- {t.label} moved {t.net_displacement:.1f}px"
            if t.pose_signals:
                desc += f" (verticality: {t.pose_signals.get('verticality_ratio', 0):.2f})"
            lines.append(desc)
            
        person_tracks = {t.track_id: t for t in self.tracks if t.label == "person"}
        close_encounters = set()
        for t_id, t in person_tracks.items():
            if t.pose_signals and t.pose_signals.get("verticality_ratio", 1.0) < 0.5:
                lines.append("Fall detected.")
            
            for other_id, dist in t.relative_distances.items():
                if other_id in person_tracks and dist < 120:
                    pair = tuple(sorted([t_id, other_id]))
                    if pair not in close_encounters:
                        close_encounters.add(pair)
                        lines.append("Fight detected.")
            
        return "\n".join(lines)


_active_window_tracks: Dict[int, List[TrackedObject]] = {}
_active_window_poses: Dict[int, List[TrackPoseHistory]] = {}
_window_start_time: Optional[datetime] = None
_previous_conclusions: List[str] = []


def add_frame_data(timestamp: datetime, tracks: List[TrackedObject], poses: Dict[int, TrackPoseHistory]) -> None:
    global _window_start_time

    if _window_start_time is None:
        _window_start_time = timestamp

    for track in tracks:
        if track.track_id not in _active_window_tracks:
            _active_window_tracks[track.track_id] = []
        _active_window_tracks[track.track_id].append(track)

    for t_id, pose in poses.items():
        if t_id not in _active_window_poses:
            _active_window_poses[t_id] = []
        _active_window_poses[t_id].append(pose)


def append_conclusion(conclusion: str) -> None:
    global _previous_conclusions
    _previous_conclusions.append(conclusion)
    if len(_previous_conclusions) > 2:
        _previous_conclusions.pop(0)


def should_flush_window(timestamp: datetime) -> bool:
    if _window_start_time is None:
        return False

    elapsed = (timestamp - _window_start_time).total_seconds()
    return elapsed >= config.window_duration_seconds


def flush_window(timestamp: datetime) -> Optional[WindowSummary]:
    global _active_window_tracks, _active_window_poses, _window_start_time

    if not _active_window_tracks:
        _window_start_time = timestamp
        return None

    track_summaries = []
    person_count = 0
    vehicle_count = 0

    for t_id, track_instances in _active_window_tracks.items():
        first_track = track_instances[0]
        last_track = track_instances[-1]

        if first_track.label == "person":
            person_count += 1
        elif first_track.label in ["car", "truck", "bus", "motorcycle"]:
            vehicle_count += 1

        start_bbox = first_track.bbox_history[-1]
        end_bbox = last_track.bbox_history[-1]

        start_cx = (start_bbox[0] + start_bbox[2]) / 2.0
        start_cy = (start_bbox[1] + start_bbox[3]) / 2.0

        end_cx = (end_bbox[0] + end_bbox[2]) / 2.0
        end_cy = (end_bbox[1] + end_bbox[3]) / 2.0

        displacement = math.hypot(end_cx - start_cx, end_cy - start_cy)

        pose_sig = None
        if t_id in _active_window_poses and _active_window_poses[t_id]:
            last_pose = _active_window_poses[t_id][-1]
            if last_pose.history:
                latest_feat = last_pose.history[-1]
                pose_sig = {
                    "verticality_ratio": latest_feat.verticality_ratio,
                    "vertical_velocity": latest_feat.vertical_velocity
                }

        relative_distances = {}
        for other_t_id, other_track_instances in _active_window_tracks.items():
            if t_id == other_t_id:
                continue
            other_last = other_track_instances[-1]
            other_bbox = other_last.bbox_history[-1]
            other_cx = (other_bbox[0] + other_bbox[2]) / 2.0
            other_cy = (other_bbox[1] + other_bbox[3]) / 2.0

            dist = math.hypot(end_cx - other_cx, end_cy - other_cy)
            relative_distances[other_t_id] = dist

        track_summaries.append(
            TrackSummary(
                track_id=t_id,
                label=first_track.label,
                net_displacement=displacement,
                pose_signals=pose_sig,
                relative_distances=relative_distances
            )
        )

    anomaly = check_and_update_anomaly(timestamp, person_count, vehicle_count)

    summary = WindowSummary(
        timestamp=timestamp,
        tracks=track_summaries,
        anomaly=anomaly,
        previous_conclusions=list(_previous_conclusions)
    )

    _active_window_tracks.clear()
    _active_window_poses.clear()
    _window_start_time = timestamp

    return summary
