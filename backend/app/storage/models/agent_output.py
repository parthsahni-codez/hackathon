import uuid
from sqlalchemy import Column, Integer, String, DateTime, func, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.storage.database import Base
from sqlalchemy.orm import relationship

class AgentOutput(Base):
    __tablename__ = "agent_outputs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    iteration_id = Column(UUID(as_uuid=True), ForeignKey("iterations.id"))
    agent_name = Column(String(50))
    prompt_tokens = Column(Integer)
    completion_tokens = Column(Integer)
    raw_response = Column(JSONB)
    created_at = Column(DateTime, server_default=func.now())

    iteration = relationship("Iteration", back_populates="agent_outputs")
