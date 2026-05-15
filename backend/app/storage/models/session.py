import uuid
from sqlalchemy import Column, String, DateTime, func, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.storage.database import Base
from sqlalchemy.orm import relationship

class Repository(Base):
    __tablename__ = "repositories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner = Column(String(255), nullable=False)
    name = Column(String(255), nullable=False)
    clone_url = Column(String(255), nullable=False)
    default_branch = Column(String(255))
    created_at = Column(DateTime, server_default=func.now())

    sessions = relationship("Session", back_populates="repository")

class Session(Base):
    __tablename__ = "sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repository_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id"))
    status = Column(String(50), nullable=False, default="PENDING")
    start_time = Column(DateTime, server_default=func.now())
    end_time = Column(DateTime, nullable=True)
    base_commit_sha = Column(String(40), nullable=True)
    branch_name = Column(String(255), nullable=True)

    repository = relationship("Repository", back_populates="sessions")
