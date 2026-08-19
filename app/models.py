from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, String
from .database import Base

class Line(Base):
    __tablename__ = "lines"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    area = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False, default="Running")
    target_output = Column(Integer, nullable=False, default=5000)

class ProductionLog(Base):
    __tablename__ = "production_logs"
    id = Column(Integer, primary_key=True)
    line_id = Column(Integer, ForeignKey("lines.id"), nullable=False)
    recorded_at = Column(DateTime, nullable=False)
    output = Column(Integer, nullable=False)
    oee = Column(Float, nullable=False)
    scrap_rate = Column(Float, nullable=False, default=1.8)

class DowntimeLog(Base):
    __tablename__ = "downtime_logs"
    id = Column(Integer, primary_key=True)
    line_id = Column(Integer, ForeignKey("lines.id"), nullable=False)
    date = Column(Date, nullable=False)
    shift_date = Column(Date, nullable=True)
    reason = Column(String(200), nullable=False)
    start_time = Column(String(5), nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    shift = Column(String(20), nullable=False)
    status = Column(String(30), nullable=False, default="Resolved")
    notes = Column(String(500), nullable=True)
