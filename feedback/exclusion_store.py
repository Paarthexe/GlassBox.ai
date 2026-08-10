from db.models import ExclusionPattern
from db.session import get_session


def record_exclusion(site: str, track_pattern_signature: str, time_of_day: int) -> None:
    with get_session() as session:
        record = ExclusionPattern(
            site=site,
            track_pattern_signature=track_pattern_signature,
            time_of_day=time_of_day
        )
        session.add(record)
        session.commit()


def check_exclusion(site: str, track_pattern_signature: str, time_of_day: int) -> bool:
    with get_session() as session:
        exists = session.query(ExclusionPattern).filter(
            ExclusionPattern.site == site,
            ExclusionPattern.track_pattern_signature == track_pattern_signature,
            ExclusionPattern.time_of_day == time_of_day
        ).first()
        return exists is not None
