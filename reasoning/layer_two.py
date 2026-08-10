from pydantic import BaseModel
from summary.window_builder import WindowSummary
from reasoning.schemas import LayerOneOutput, LayerTwoOutput, SeverityLevel
from reasoning.model_loader import execute_inference, LAYER_TWO_SYSTEM_PROMPT, LAYER_TWO_COUNTER_PROMPT


class CounterArgumentOutput(BaseModel):
    strong_counter: bool


def process_layer_two(
    window_summary: WindowSummary,
    layer_one_output: LayerOneOutput,
    video_path: str,
    audio_path: str
) -> LayerTwoOutput:
    prompt = (
        f"Layer 1 Findings:\n{layer_one_output.model_dump_json(indent=2)}\n\n"
        f"Window Summary:\n{window_summary.to_llm_prompt_format()}"
    )
    tracking_id = window_summary.timestamp.timestamp()

    result = execute_inference(
        system_prompt=LAYER_TWO_SYSTEM_PROMPT,
        user_prompt=prompt,
        schema=LayerTwoOutput,
        tracking_id=tracking_id,
        layer_name="layer_two",
        video_path=video_path,
        audio_path=audio_path
    )

    # Removed the second LLM counter-argument pass to halve latency.
    # Severity is now strictly determined by the first pass.

    return result
