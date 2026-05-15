import uuid
from sqlalchemy import Column, Integer, String, DateTime, func, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.storage.database import Base
from sqlalchemy.orm import relationship

class Iteration(Base):
    __tablename__ = "iterations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"))
    iteration_number = Column(Integer, nullable=False)
    status = Column(String(50)) # SUCCESS, FAILED
    created_at = Column(DateTime, server_default=func.now())

    session = relationship("Session", back_populates="iterations")
    build_logs = relationship("BuildLog", back_populates="iteration")
    patches = relationship("Patch", back_populates="iteration")
    agent_outputs = relationship("AgentOutput", back_populates="iteration")
