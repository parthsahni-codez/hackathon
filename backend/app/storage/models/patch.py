import uuid
from sqlalchemy import Column, String, DateTime, func, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from app.storage.database import Base
from sqlalchemy.orm import relationship

class Patch(Base):
    __tablename__ = "patches"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    iteration_id = Column(UUID(as_uuid=True), ForeignKey("iterations.id"))
    file_path = Column(String(255))
    unified_diff = Column(Text)
    status = Column(String(50)) # APPLIED, REJECTED, ROLLED_BACK
    created_at = Column(DateTime, server_default=func.now())

    iteration = relationship("Iteration", back_populates="patches")
