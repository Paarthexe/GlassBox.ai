from summary.window_builder import WindowSummary
from reasoning.schemas import LayerOneOutput
from reasoning.model_loader import execute_inference, LAYER_ONE_SYSTEM_PROMPT
from feedback.exclusion_store import check_exclusion


from reasoning.schemas import LayerOneOutput, IncidentType

def process_layer_one(window_summary: WindowSummary, site_id: str) -> LayerOneOutput:
    if not window_summary.tracks and not (window_summary.anomaly and window_summary.anomaly.is_anomaly):
        return LayerOneOutput(
            escalate=False,
            justification="No objects or anomalies detected in window.",
            incident_type=IncidentType.NONE,
            confidence=1.0
        )

    # Heuristic Short-Circuits for High-Sensitivity & Zero Latency
    persons = [t for t in window_summary.tracks if t.label == "person"]
    vehicles = [t for t in window_summary.tracks if t.label in ["car", "truck", "bus", "motorcycle"]]

    for i, p1 in enumerate(persons):
        # 1. Fall Detection
        if p1.pose_signals and p1.pose_signals.get("verticality_ratio", 1.0) < 0.5:
            return LayerOneOutput(
                escalate=True,
                justification="Suspected fall.",
                incident_type=IncidentType.FALL,
                confidence=0.95
            )
        
        # 2. Altercation Detection
        for p2 in persons[i+1:]:
            dist = p1.relative_distances.get(p2.track_id)
            if dist is not None and dist < 120:
                return LayerOneOutput(
                    escalate=True,
                    justification="Suspected fight.",
                    incident_type=IncidentType.ALTERCATION,
                    confidence=0.90
                )
                
        # 3. Vehicle-Pedestrian Collision / Accident
        for v in vehicles:
            dist = p1.relative_distances.get(v.track_id)
            if dist is not None and dist < 150:
                return LayerOneOutput(
                    escalate=True,
                    justification="Suspected vehicle-pedestrian accident.",
                    incident_type=IncidentType.VEHICLE_COLLISION,
                    confidence=0.95
                )
                
        # 4. Fleeing / Erratic Sprinting
        if p1.net_displacement > 400:
            return LayerOneOutput(
                escalate=True,
                justification="Suspected fleeing or erratic running.",
                incident_type=IncidentType.ERRATIC_BEHAVIOR,
                confidence=0.85
            )

    # 5. Speeding Vehicle
    for v in vehicles:
        if v.net_displacement > 600:
            return LayerOneOutput(
                escalate=True,
                justification="Suspected speeding vehicle.",
                incident_type=IncidentType.SPEEDING,
                confidence=0.85
            )

    prompt = window_summary.to_llm_prompt_format()
    tracking_id = window_summary.timestamp.timestamp()
    
    result = execute_inference(
        system_prompt=LAYER_ONE_SYSTEM_PROMPT,
        user_prompt=prompt,
        schema=LayerOneOutput,
        tracking_id=tracking_id,
        layer_name="layer_one"
    )

    if result.escalate:
        pattern_signature = result.incident_type.value
        time_of_day = window_summary.timestamp.hour
        
        is_excluded = check_exclusion(
            site=site_id,
            track_pattern_signature=pattern_signature,
            time_of_day=time_of_day
        )
        
        if is_excluded:
            result.escalate = False
            result.justification = f"Suppressed by exclusion pattern: {pattern_signature}"

    return result
