from uuid import UUID

import structlog
from sqlalchemy.orm import Session as OrmSession

from app.storage.models.session import Session as SessionModel

logger = structlog.get_logger()


class SessionManager:
    """Manages repair session state transitions in PostgreSQL."""

    def __init__(self, db: OrmSession, session_id: UUID):
        self.db = db
        self.session_id = session_id

    def get(self) -> SessionModel | None:
        return self.db.get(SessionModel, self.session_id)

    def mark_status(self, status: str) -> None:
        session = self.get()
        if not session:
            raise ValueError(f"Session not found: {self.session_id}")
        session.status = status
        self.db.commit()
        logger.info("session.status_update", session_id=str(self.session_id), status=status)

    def cancel(self) -> bool:
        session = self.get()
        if not session:
            return False
        if session.status in ("COMPLETED", "FAILED", "CANCELLED"):
            return False
        session.status = "CANCELLED"
        self.db.commit()
        return True
