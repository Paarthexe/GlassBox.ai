from pydantic import BaseModel
from enum import Enum
from typing import List


class IncidentType(str, Enum):
    FALL = "fall"
    ALTERCATION = "altercation"
    INTRUSION = "intrusion"
    UNATTENDED_OBJECT = "unattended_object"
    ANOMALY = "anomaly"
    VEHICLE_COLLISION = "vehicle_collision"
    ERRATIC_BEHAVIOR = "erratic_behavior"
    SPEEDING = "speeding"
    NONE = "none"


class LayerOneOutput(BaseModel):
    escalate: bool
    justification: str
    incident_type: IncidentType
    confidence: float


class SeverityLevel(str, Enum):
    MONITOR = "monitor"
    NOTIFY = "notify"
    DISPATCH = "dispatch"


class LayerTwoOutput(BaseModel):
    confirmed: bool
    severity: SeverityLevel
    incident_briefing: str
    evidence_points: List[str]
