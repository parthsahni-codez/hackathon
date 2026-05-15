import uuid
from sqlalchemy import Column, String, DateTime, Integer, Text, func, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.storage.database import Base
from sqlalchemy.orm import relationship


class Repository(Base):
    __tablename__ = "repositories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner = Column(String(255), nullable=False)
    name = Column(String(255), nullable=False)
    clone_url = Column(String(512), nullable=False)
    default_branch = Column(String(255), default="main")
    source_url = Column(String(512), nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    sessions = relationship("Session", back_populates="repository")


class Session(Base):
    __tablename__ = "sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repository_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id"), nullable=False)
    status = Column(String(50), nullable=False, default="PENDING")
    celery_task_id = Column(String(255), nullable=True)
    start_time = Column(DateTime, server_default=func.now())
    end_time = Column(DateTime, nullable=True)
    base_commit_sha = Column(String(40), nullable=True)
    branch_name = Column(String(255), nullable=True)
    fork_owner = Column(String(255), nullable=True)
    pr_url = Column(String(512), nullable=True)
    error_message = Column(Text, nullable=True)
    workspace_path = Column(String(512), nullable=True)
    current_iteration = Column(Integer, nullable=True)
    iteration_count = Column(Integer, nullable=True)

    repository = relationship("Repository", back_populates="sessions")
    iterations = relationship("Iteration", back_populates="session")
