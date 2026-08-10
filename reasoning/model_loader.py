import time
import json
import base64
import cv2
import ollama
from typing import Type, TypeVar, Optional, Any
from config import get_config
from timing import latency_tracker


config = get_config()
T = TypeVar('T')


LAYER_ONE_SYSTEM_PROMPT = (
    "You are a high-recall security video analysis engine. Flag ANY suspicious "
    "or anomalous activity based on the provided tracking summaries. False positives "
    "are acceptable; false negatives are not. If ambiguous, escalate. "
    "Keep justification under 15 words. "
    "Output valid JSON matching the required schema."
)

LAYER_TWO_SYSTEM_PROMPT = (
    "You are a critical security escalation engine. Your primary job is to classify the severity of incidents flagged by Layer 1. "
    "DO NOT dismiss an incident unless you are absolutely certain it is a benign false alarm. "
    "If Layer 1 explicitly detected a 'Fight' or 'Fall', or if there is ANY doubt, you MUST confirm the incident (confirmed=true). "
    "Prioritize human safety and high recall above all else. "
    "Output valid JSON matching the required schema."
)

LAYER_TWO_COUNTER_PROMPT = (
    "Argue the strongest case that this is a benign event or false alarm. "
    "Return JSON with a single boolean field 'strong_counter'."
)


def load_inference_engine() -> None:
    try:
        ollama.pull(config.gemma_model_name)
    except Exception as e:
        print(f"Error pulling ollama model: {e}")


def _extract_frames_b64(video_path: str, num_frames: int = 2) -> list[str]:
    cap = cv2.VideoCapture(video_path)
    frames_b64 = []
    if not cap.isOpened():
        return frames_b64
        
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames > 0:
        step = max(1, total_frames // num_frames)
        for i in range(num_frames):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i * step)
            ret, frame = cap.read()
            if ret:
                # Resize to limit base64 payload size
                frame = cv2.resize(frame, (640, 360))
                _, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                b64_str = base64.b64encode(buffer).decode('utf-8')
                frames_b64.append(b64_str)
                
    cap.release()
    return frames_b64


def execute_inference(
    system_prompt: str,
    user_prompt: str,
    schema: Type[T],
    tracking_id: float,
    layer_name: str,
    video_path: Optional[str] = None,
    audio_path: Optional[str] = None
) -> T:
    start_time = time.time()

    skeleton = {}
    for k, v in schema.model_fields.items():
        if hasattr(v.annotation, '__members__'):
            opts = [e.value for e in v.annotation]
            skeleton[k] = f"one of: {opts}"
        else:
            skeleton[k] = getattr(v.annotation, '__name__', str(v.annotation))
            
    skeleton_str = json.dumps(skeleton, indent=2)
    full_system_prompt = (
        f"{system_prompt}\n\n"
        f"You must respond ONLY with a raw JSON object. Do not add markdown formatting or schema definitions.\n"
        f"Your JSON must have exactly these keys and follow this structure:\n{skeleton_str}"
    )

    user_msg = {"role": "user", "content": user_prompt}
    
    # Removed base64 image extraction. Passing raw base64 images to a local 
    # text-only LLM like Gemma causes massive context bloat and stalling.

    messages = [
        {"role": "system", "content": full_system_prompt},
        user_msg
    ]

    response = ollama.chat(
        model=config.gemma_model_name,
        messages=messages,
        format='json'
    )
    
    response_text = response['message']['content']
    
    try:
        result = schema.model_validate_json(response_text)
    except Exception as e:
        print(f"\n[Error parsing JSON] {e}\nRaw output: {response_text}\n")
        if schema.__name__ == "LayerOneOutput":
            result = schema(escalate=False, justification="Parse error", incident_type="none", confidence=0.0)
        elif schema.__name__ == "LayerTwoOutput":
            result = schema(confirmed=False, severity="monitor", incident_briefing="Parse error", evidence_points=[])
        else:
            result = schema(strong_counter=False)

    end_time = time.time()

    if layer_name == "layer_one":
        latency_tracker.record_layer_one(tracking_id, start_time, end_time)
    elif layer_name == "layer_two":
        latency_tracker.record_layer_two(tracking_id, start_time, end_time)

    return result
