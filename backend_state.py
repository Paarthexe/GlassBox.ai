from pydantic import BaseModel
from typing import Optional

class PipelineState(BaseModel):
    is_running: bool = False
    current_video: Optional[str] = None
    progress_message: str = "Idle"
    start_time: Optional[float] = None
    last_latency_avg: float = 0.0
    latest_frame: bytes = b""
    reasoning_logs: list[str] = []

# Global singleton state
state = PipelineState()

def update_state(
    is_running: bool = None, 
    current_video: str = None, 
    progress_message: str = None, 
    last_latency_avg: float = None,
    latest_frame: bytes = None,
    reasoning_log: str = None,
    clear_logs: bool = False
):
    if clear_logs:
        state.reasoning_logs = []
    if is_running is not None:
        state.is_running = is_running
    if current_video is not None:
        state.current_video = current_video
    if progress_message is not None:
        state.progress_message = progress_message
    if last_latency_avg is not None:
        state.last_latency_avg = last_latency_avg
    if latest_frame is not None:
        state.latest_frame = latest_frame
    if reasoning_log is not None:
        state.reasoning_logs.append(reasoning_log)
