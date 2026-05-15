import uuid
from sqlalchemy import Column, Integer, String, DateTime, func, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from app.storage.database import Base
from sqlalchemy.orm import relationship

class BuildLog(Base):
    __tablename__ = "build_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    iteration_id = Column(UUID(as_uuid=True), ForeignKey("iterations.id"))
    command = Column(String(255))
    exit_code = Column(Integer)
    stdout = Column(Text)
    stderr = Column(Text)
    execution_time_ms = Column(Integer)
    created_at = Column(DateTime, server_default=func.now())

    iteration = relationship("Iteration", back_populates="build_logs")
