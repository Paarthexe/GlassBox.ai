import numpy as np
import supervision as sv
from pydantic import BaseModel, Field
from typing import List, Dict, Tuple
from detection.detector import Detection
import math

class TrackedObject(BaseModel):
    track_id: int
    label: str
    bbox_history: List[List[float]] = Field(default_factory=list)
    velocity: List[float] = Field(default_factory=lambda: [0.0, 0.0])


_tracker = sv.ByteTrack()
_active_tracks: Dict[int, TrackedObject] = {}
_id_mapping: Dict[int, int] = {}
_lost_tracks_cache: Dict[int, dict] = {}
_frame_count: int = 0


def reset_tracker() -> None:
    global _tracker, _active_tracks, _id_mapping, _lost_tracks_cache, _frame_count
    _tracker = sv.ByteTrack()
    _active_tracks.clear()
    _id_mapping.clear()
    _lost_tracks_cache.clear()
    _frame_count = 0


def process_tracking(detections: List[Detection]) -> Tuple[List[TrackedObject], List[TrackedObject], List[TrackedObject]]:
    global _active_tracks, _id_mapping, _lost_tracks_cache, _frame_count
    _frame_count += 1

    if not detections:
        sv_detections = sv.Detections.empty()
        labels_map = {}
    else:
        xyxy = np.array([d.xyxy for d in detections])
        confidence = np.array([d.confidence for d in detections])
        class_ids = np.array(range(len(detections)))
        labels_map = {i: detections[i].label for i in range(len(detections))}
        
        sv_detections = sv.Detections(
            xyxy=xyxy,
            confidence=confidence,
            class_id=class_ids
        )

    tracked = _tracker.update_with_detections(detections=sv_detections)

    current_track_ids = set()
    just_created = []
    
    if len(tracked) > 0:
        for i in range(len(tracked)):
            original_tracker_id = int(tracked.tracker_id[i])
            tracker_id = _id_mapping.get(original_tracker_id, original_tracker_id)
            bbox = tracked.xyxy[i].tolist()
            cls_id = int(tracked.class_id[i])
            label = labels_map.get(cls_id, "unknown")

            # Custom fallback matching for newly detected track IDs
            if tracker_id not in _active_tracks and original_tracker_id not in _id_mapping:
                curr_cx = (bbox[0] + bbox[2]) / 2.0
                curr_cy = (bbox[1] + bbox[3]) / 2.0
                
                best_match_id = None
                min_dist = float('inf')
                
                for l_id, l_info in list(_lost_tracks_cache.items()):
                    if _frame_count - l_info['frame'] > 15:
                        del _lost_tracks_cache[l_id]
                        continue
                        
                    if l_info['label'] != label:
                        continue
                        
                    l_bbox = l_info['bbox']
                    l_cx = (l_bbox[0] + l_bbox[2]) / 2.0
                    l_cy = (l_bbox[1] + l_bbox[3]) / 2.0
                    
                    dist = math.hypot(curr_cx - l_cx, curr_cy - l_cy)
                    if dist < 150 and dist < min_dist:
                        min_dist = dist
                        best_match_id = l_id
                        
                if best_match_id is not None:
                    tracker_id = best_match_id
                    _id_mapping[original_tracker_id] = best_match_id
                    _active_tracks[tracker_id] = _lost_tracks_cache[best_match_id]['track']
                    del _lost_tracks_cache[best_match_id]

            current_track_ids.add(tracker_id)

            if tracker_id not in _active_tracks:
                new_track = TrackedObject(
                    track_id=tracker_id,
                    label=label,
                    bbox_history=[bbox],
                    velocity=[0.0, 0.0]
                )
                _active_tracks[tracker_id] = new_track
                just_created.append(new_track)
            else:
                track = _active_tracks[tracker_id]
                prev_bbox = track.bbox_history[-1]

                prev_cx = (prev_bbox[0] + prev_bbox[2]) / 2.0
                prev_cy = (prev_bbox[1] + prev_bbox[3]) / 2.0

                curr_cx = (bbox[0] + bbox[2]) / 2.0
                curr_cy = (bbox[1] + bbox[3]) / 2.0

                track.velocity = [curr_cx - prev_cx, curr_cy - prev_cy]
                track.bbox_history.append(bbox)

                if len(track.bbox_history) > 30:
                    track.bbox_history.pop(0)

    just_lost = []
    lost_ids = set(_active_tracks.keys()) - current_track_ids
    for l_id in lost_ids:
        track = _active_tracks[l_id]
        just_lost.append(track)
        _lost_tracks_cache[l_id] = {
            'track': track,
            'frame': _frame_count,
            'label': track.label,
            'bbox': track.bbox_history[-1] if track.bbox_history else [0, 0, 0, 0]
        }
        del _active_tracks[l_id]

    updated_active = list(_active_tracks.values())

    return updated_active, just_created, just_lost
