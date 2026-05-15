from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, HttpUrl, Field


class RepositorySubmit(BaseModel):
    url: HttpUrl


class SessionResponse(BaseModel):
    session_id: UUID
    status: str
    message: str = "Repair session queued"


class SessionDetail(BaseModel):
    session_id: UUID
    status: str
    source_url: str | None = None
    pr_url: str | None = None
    branch_name: str | None = None
    current_iteration: int | None = None
    iteration_count: int | None = None
    error_message: str | None = None
    repository: dict[str, Any] | None = None
    created_at: datetime | None = None


class PatchItem(BaseModel):
    id: UUID
    file_path: str
    status: str
    created_at: datetime | None = None


class IterationItem(BaseModel):
    id: UUID
    iteration_number: int
    status: str
    patches: list[PatchItem] = Field(default_factory=list)
