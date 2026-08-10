from db.models import BaselineCount
from db.session import get_session
from config import get_config
from datetime import datetime
from typing import Tuple
from pydantic import BaseModel


config = get_config()


class AnomalyResult(BaseModel):
    is_anomaly: bool
    z_score: float


def check_and_update_anomaly(timestamp: datetime, person_count: int, vehicle_count: int) -> AnomalyResult:
    with get_session() as session:
        day = timestamp.weekday()
        hour = timestamp.hour

        record = session.query(BaselineCount).filter(
            BaselineCount.day_of_week == day,
            BaselineCount.hour_of_day == hour
        ).first()

        if not record:
            record = BaselineCount(
                day_of_week=day,
                hour_of_day=hour,
                person_count=person_count,
                vehicle_count=vehicle_count,
                sample_count=1
            )
            session.add(record)
            session.commit()
            return AnomalyResult(is_anomaly=False, z_score=0.0)

        mean_person = record.person_count / record.sample_count
        mean_vehicle = record.vehicle_count / record.sample_count

        var_person = max(1.0, mean_person)
        var_vehicle = max(1.0, mean_vehicle)

        z_person = (person_count - mean_person) / (var_person ** 0.5)
        z_vehicle = (vehicle_count - mean_vehicle) / (var_vehicle ** 0.5)

        max_z = max(z_person, z_vehicle)
        is_anomaly = max_z > config.anomaly_zscore_threshold

        record.person_count += person_count
        record.vehicle_count += vehicle_count
        record.sample_count += 1

        session.commit()

        return AnomalyResult(is_anomaly=is_anomaly, z_score=float(max_z))
