import sys
import os
import cv2
import time
import threading
from datetime import datetime, timedelta

from config import get_config
from db.session import init_db, get_session
from detection.detector import load_detector, detect_objects, should_sample_frame
from detection.tracker import reset_tracker, process_tracking
from pose.pose_estimator import extract_pose_features
from summary.window_builder import add_frame_data, should_flush_window, flush_window, append_conclusion
from reasoning.model_loader import load_inference_engine
from reasoning.layer_one import process_layer_one
from reasoning.layer_two import process_layer_two
from buffer.rolling_buffer import initialize_buffer, add_frame
from buffer.clip_extractor import extract_incident_clip
from privacy.deidentifier import process_deidentification

from timing.latency_tracker import record_trigger, get_latency_stats
from backend_state import update_state


config = get_config()
consecutive_fights = 0
_fights_lock = threading.Lock()


def _async_inference_task(summary, current_time_sec, current_dt):
    tracking_id = summary.timestamp.timestamp()
    record_trigger(tracking_id, time.time())

    # Removed noisy "AI Analyzing window" UI logs as requested by the user.

    global consecutive_fights
    
    l1_result = process_layer_one(summary, site_id="default_site")
    
    from reasoning.schemas import IncidentType
    with _fights_lock:
        if l1_result.escalate and (l1_result.incident_type == IncidentType.ALTERCATION or getattr(l1_result.incident_type, "value", l1_result.incident_type) == "altercation"):
            consecutive_fights += 1
        else:
            consecutive_fights = 0
        local_fight_count = consecutive_fights

    update_state(reasoning_log=f"Layer 1 Triage: {l1_result.justification} (Count: {local_fight_count})")
    print(f"[Layer 1] Escalate: {l1_result.escalate}, Type: {l1_result.incident_type.value}, Conf: {l1_result.confidence:.2f}")
    print(f"[Layer 1] Justification: {l1_result.justification}")

    if l1_result.escalate:
        print("[Buffer] Extracting clip...")
        raw_clip_path, raw_audio_path = extract_incident_clip(current_time_sec)

        if raw_clip_path:
            # Eagerly show the incident on the UI as 'Risk' while Layer 2 processes
            dt = datetime.fromtimestamp(tracking_id)
            with get_session() as session:
                from db.models import Incident
                temp_incident = Incident(
                    timestamp=dt,
                    severity="risk",
                    briefing="Pending Layer 2 verification...",
                    clip_path=raw_clip_path
                )
                session.add(temp_incident)
                session.commit()
                temp_incident_id = temp_incident.id
            
            if local_fight_count >= 3:
                update_state(reasoning_log="Sustained fighting detected. Bypassing Layer 2 for immediate critical escalation.")
                print("[Layer 2 Bypass] Sustained fight detected 3+ times.")
                from reasoning.schemas import LayerTwoOutput, SeverityLevel
                l2_result = LayerTwoOutput(
                    confirmed=True,
                    severity=SeverityLevel.DISPATCH,
                    incident_briefing="CRITICAL: Sustained violent altercation detected over multiple consecutive frames. Immediate dispatch required.",
                    evidence_points=["Heuristic triggered 3+ consecutive times", "Sustained rapid movement and proximity"]
                )
                
                print(f"[Layer 2] Confirmed: {l2_result.confirmed}, Severity: {l2_result.severity.value}")
                update_state(reasoning_log=f"Layer 2 Verification: Confirmed. {l2_result.incident_briefing}")
                
                with get_session() as session:
                    inc = session.query(Incident).filter(Incident.id == temp_incident_id).first()
                    if inc:
                        inc.severity = l2_result.severity.value
                        inc.briefing = l2_result.incident_briefing
                        session.commit()
                
                # Blur clip in background
                print("[Privacy] De-identifying clip (post-bypass)...")
                flagged_bboxes = [t.bbox_history[-1] for t in summary.tracks if t.bbox_history]
                try:
                    deid_clip_path = process_deidentification(raw_clip_path, flagged_bboxes)
                    with get_session() as session:
                        inc = session.query(Incident).filter(Incident.id == temp_incident_id).first()
                        if inc:
                            inc.clip_path = deid_clip_path
                            session.commit()
                except Exception as e:
                    print(f"Failed to de-identify bypassed clip: {e}")
                    
            else:
                print("[Privacy] De-identifying clip...")
                flagged_bboxes = [t.bbox_history[-1] for t in summary.tracks if t.bbox_history]
                try:
                    deid_clip_path = process_deidentification(raw_clip_path, flagged_bboxes)
                except Exception as e:
                    print(f"Failed to de-identify clip: {e}")
                    deid_clip_path = raw_clip_path
                
                print("[Layer 2] Verifying incident...")
                update_state(reasoning_log="Sent to Layer 2 for verification.")
                l2_result = process_layer_two(
                    window_summary=summary,
                    layer_one_output=l1_result,
                    video_path=deid_clip_path,
                    audio_path=raw_audio_path or ""
                )

                print(f"[Layer 2] Confirmed: {l2_result.confirmed}, Severity: {l2_result.severity.value}")
                if l2_result.confirmed:
                    update_state(reasoning_log=f"Layer 2 Verification: Confirmed. {l2_result.incident_briefing}")
                    print(f"[Layer 2] Briefing: {l2_result.incident_briefing}")
                    
                    with get_session() as session:
                        inc = session.query(Incident).filter(Incident.id == temp_incident_id).first()
                        if inc:
                            inc.severity = l2_result.severity.value
                            inc.briefing = l2_result.incident_briefing
                            inc.clip_path = deid_clip_path
                            session.commit()
                    append_conclusion(f"Escalated {l1_result.incident_type.value} -> Confirmed {l2_result.severity.value}")
                else:
                    update_state(reasoning_log=f"Layer 2 Verification: Dismissed. {l2_result.incident_briefing}")
                    append_conclusion(f"Escalated {l1_result.incident_type.value} -> Dismissed as false alarm")
                    with get_session() as session:
                        inc = session.query(Incident).filter(Incident.id == temp_incident_id).first()
                        if inc:
                            session.delete(inc)
                            session.commit()
                        
                    if os.path.exists(deid_clip_path):
                        try:
                            os.remove(deid_clip_path)
                        except OSError:
                            pass

                avg_lat, worst_lat = get_latency_stats()
                print(f"[Timing] Running Latency -> Avg: {avg_lat:.2f}s | Worst: {worst_lat:.2f}s")
                update_state(last_latency_avg=avg_lat)
        else:
            print("[Buffer] Failed to extract clip.")
            append_conclusion(f"Escalated {l1_result.incident_type.value} -> Failed to extract clip")
    else:
        append_conclusion("No incident")


def run_pipeline(video_path: str) -> None:
    update_state(is_running=True, current_video=video_path, progress_message="Initializing database...", clear_logs=True)
    print("Initializing database...")
    init_db()

    update_state(progress_message="Loading models...")
    print("Loading models...")
    load_detector()
    load_inference_engine()
    reset_tracker()

    print(f"Opening video: {video_path}")
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Error opening video file: {video_path}")
        return

    source_fps = cap.get(cv2.CAP_PROP_FPS)
    if source_fps <= 0:
        source_fps = 30.0

    initialize_buffer(source_fps, 44100)

    frame_idx = 0
    base_timestamp = datetime.now()

    while True:
        loop_start = time.time()
        
        ret, frame = cap.read()
        if not ret:
            break
            
        if frame_idx % 30 == 0:
             update_state(progress_message=f"Processing frame {frame_idx}...")

        current_time_sec = frame_idx / source_fps
        current_dt = base_timestamp + timedelta(seconds=current_time_sec)

        add_frame(frame, current_time_sec)

        if should_sample_frame(frame_idx, source_fps):
            detections = detect_objects(frame)
            active_tracks, created, lost = process_tracking(detections)
            pose_history = extract_pose_features(frame, active_tracks)

            add_frame_data(current_dt, active_tracks, pose_history)
            
            # Annotate and push the live frame
            annotated_frame = frame.copy()
            for track in active_tracks:
                if track.bbox_history:
                    x1, y1, x2, y2 = map(int, track.bbox_history[-1])
                    cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(annotated_frame, track.label.capitalize(), (x1, max(0, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            ret, buffer = cv2.imencode('.jpg', annotated_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
            if ret:
                update_state(latest_frame=buffer.tobytes())

            if should_flush_window(current_dt):
                summary = flush_window(current_dt)
                if summary:
                    print("\n" + "=" * 50)
                    print(f"[{current_dt.strftime('%H:%M:%S')}] WINDOW SUMMARY")
                    print(f"Active Tracks: {len(summary.tracks)}")
                    if summary.anomaly and summary.anomaly.is_anomaly:
                        print(f"Anomaly detected! Z-Score: {summary.anomaly.z_score:.2f}")

                    threading.Thread(target=_async_inference_task, args=(summary, current_time_sec, current_dt)).start()

        frame_idx += 1
        
        loop_duration = time.time() - loop_start
        target_duration = 1.0 / source_fps
        if loop_duration < target_duration:
            time.sleep(target_duration - loop_duration)

    print("\n" + "=" * 50)
    print("PIPELINE RUN COMPLETE")
    avg_lat, worst_lat = get_latency_stats()
    print(f"Final Latency -> Average: {avg_lat:.2f}s | Worst Case: {worst_lat:.2f}s")
    
    update_state(is_running=False, progress_message="Pipeline run complete.", last_latency_avg=avg_lat)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python main.py <path_to_mp4>")
        sys.exit(1)

    run_pipeline(sys.argv[1])
