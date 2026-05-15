from uuid import UUID

import structlog
from celery.exceptions import SoftTimeLimitExceeded

from app.observability.events import publish_session_event
from app.orchestration.workflow import RepairWorkflow
from app.storage.database import SessionLocal
from app.storage.models.session import Session as SessionModel
from app.tasks.worker import celery_app

logger = structlog.get_logger()


@celery_app.task(bind=True, max_retries=2, soft_time_limit=3300, time_limit=3600)
def start_repair_session(self, session_id: str):
    """Celery entrypoint: run the full repair workflow for a session."""
    logger.info("repair_task.started", session_id=session_id, task_id=self.request.id)
    db = SessionLocal()

    try:
        session = db.get(SessionModel, UUID(session_id))
        if not session:
            raise ValueError(f"Session not found: {session_id}")

        session.celery_task_id = self.request.id
        session.status = "RUNNING"
        db.commit()

        publish_session_event(session_id, "task_started", {"task_id": self.request.id})

        workflow = RepairWorkflow(db=db, session_id=UUID(session_id))
        result = workflow.run()

        session = db.get(SessionModel, UUID(session_id))
        if session and session.status not in ("COMPLETED", "FAILED", "CANCELLED"):
            session.status = "COMPLETED" if result.get("status") == "completed" else "FAILED"
            db.commit()

        logger.info("repair_task.completed", session_id=session_id, result=result)
        return result

    except SoftTimeLimitExceeded:
        session = db.get(SessionModel, UUID(session_id))
        if session:
            session.status = "FAILED"
            session.error_message = "Task exceeded time limit"
            db.commit()
        publish_session_event(session_id, "failed", {"error": "timeout"})
        raise

    except Exception as exc:
        logger.exception("repair_task.error", session_id=session_id)
        session = db.get(SessionModel, UUID(session_id))
        if session:
            session.status = "FAILED"
            session.error_message = str(exc)[:2000]
            db.commit()
        publish_session_event(session_id, "failed", {"error": str(exc)})
        raise

    finally:
        db.close()
