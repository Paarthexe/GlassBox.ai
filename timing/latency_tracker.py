from db.models import LatencyRecord
from db.session import get_session
from typing import Dict, Any, Tuple


_in_memory_records: Dict[float, Dict[str, float]] = {}


def record_trigger(tracking_id: float, trigger_time: float) -> None:
    if tracking_id not in _in_memory_records:
        _in_memory_records[tracking_id] = {}
    _in_memory_records[tracking_id]["trigger_frame_timestamp"] = trigger_time


def record_layer_one(tracking_id: float, start: float, end: float) -> None:
    if tracking_id not in _in_memory_records:
        _in_memory_records[tracking_id] = {}
    _in_memory_records[tracking_id]["layer_one_received"] = start
    _in_memory_records[tracking_id]["layer_one_returned"] = end


def record_clip_extraction(tracking_id: float, finish_time: float) -> None:
    if tracking_id not in _in_memory_records:
        _in_memory_records[tracking_id] = {}
    _in_memory_records[tracking_id]["clip_extracted"] = finish_time


def record_layer_two(tracking_id: float, start: float, end: float) -> None:
    if tracking_id not in _in_memory_records:
        _in_memory_records[tracking_id] = {}
    _in_memory_records[tracking_id]["layer_two_received"] = start
    _in_memory_records[tracking_id]["layer_two_returned"] = end


def record_briefing_written(tracking_id: float, write_time: float) -> None:
    if tracking_id not in _in_memory_records:
        _in_memory_records[tracking_id] = {}
    
    rec = _in_memory_records[tracking_id]
    rec["briefing_written"] = write_time
    
    trigger_time = rec.get("trigger_frame_timestamp", write_time)
    end_to_end = write_time - trigger_time
    rec["end_to_end_duration"] = end_to_end

    with get_session() as session:
        db_rec = LatencyRecord(
            trigger_frame_timestamp=rec.get("trigger_frame_timestamp"),
            layer_one_received=rec.get("layer_one_received"),
            layer_one_returned=rec.get("layer_one_returned"),
            clip_extracted=rec.get("clip_extracted"),
            layer_two_received=rec.get("layer_two_received"),
            layer_two_returned=rec.get("layer_two_returned"),
            briefing_written=write_time,
            end_to_end_duration=end_to_end
        )
        session.add(db_rec)
        session.commit()

    # Clean up in-memory record after persisting
    del _in_memory_records[tracking_id]


def get_latency_stats() -> Tuple[float, float]:
    with get_session() as session:
        records = session.query(LatencyRecord.end_to_end_duration).all()
        if not records:
            return 0.0, 0.0
        
        durations = [r[0] for r in records if r[0] is not None]
        if not durations:
            return 0.0, 0.0
            
        avg_latency = sum(durations) / len(durations)
        worst_latency = max(durations)
        return avg_latency, worst_latency
