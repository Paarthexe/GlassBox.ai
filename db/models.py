from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class BaselineCount(Base):
    __tablename__ = "baseline_counts"
    id = Column(Integer, primary_key=True, index=True)
    day_of_week = Column(Integer, index=True)
    hour_of_day = Column(Integer, index=True)
    person_count = Column(Integer, default=0)
    vehicle_count = Column(Integer, default=0)
    sample_count = Column(Integer, default=0)


class Incident(Base):
    __tablename__ = "incidents"
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True)
    severity = Column(String)
    briefing = Column(String)
    clip_path = Column(String)


class ExclusionPattern(Base):
    __tablename__ = "exclusion_patterns"
    id = Column(Integer, primary_key=True, index=True)
    site = Column(String, index=True)
    track_pattern_signature = Column(String)
    time_of_day = Column(Integer)


class LatencyRecord(Base):
    __tablename__ = "latency_records"
    id = Column(Integer, primary_key=True, index=True)
    trigger_frame_timestamp = Column(Float)
    layer_one_received = Column(Float)
    layer_one_returned = Column(Float)
    clip_extracted = Column(Float)
    layer_two_received = Column(Float)
    layer_two_returned = Column(Float)
    briefing_written = Column(Float)
    end_to_end_duration = Column(Float)
