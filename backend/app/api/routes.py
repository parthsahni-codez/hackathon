from uuid import UUID, uuid4

import structlog
from celery.result import AsyncResult
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.schemas import (
    IterationItem,
    PatchItem,
    RepositorySubmit,
    SessionDetail,
    SessionResponse,
)
from app.orchestration.github_url import validate_public_repository
from app.orchestration.session import SessionManager
from app.storage.models.iteration import Iteration
from app.storage.models.patch import Patch
from app.storage.models.session import Repository, Session as SessionModel
from app.tasks.repair_tasks import start_repair_session
from app.tasks.worker import celery_app
from app.websocket.manager import manager
from app.websocket.redis_bridge import subscribe_session_channel

logger = structlog.get_logger()
router = APIRouter()


@router.post("/sessions", response_model=SessionResponse, status_code=202)
async def submit_repository(repo: RepositorySubmit, db: Session = Depends(get_db)):
    """Submit a public GitHub repository URL for autonomous repair."""
    try:
        parsed = await validate_public_repository(str(repo.url))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    session_id = uuid4()
    repository = Repository(
        id=uuid4(),
        owner=parsed.owner,
        name=parsed.name,
        clone_url=parsed.clone_url,
        default_branch=parsed.default_branch,
        source_url=str(repo.url),
    )
    session = SessionModel(
        id=session_id,
        repository_id=repository.id,
        status="PENDING",
        branch_name=f"ai/fix-build-{session_id}",
    )
    db.add(repository)
    db.add(session)
    db.commit()

    task = start_repair_session.delay(str(session_id))
    session.celery_task_id = task.id
    db.commit()

    logger.info("api.session_created", session_id=str(session_id), url=str(repo.url))
    return SessionResponse(session_id=session_id, status="PENDING")


@router.get("/sessions/{session_id}", response_model=SessionDetail)
async def get_session_status(session_id: UUID, db: Session = Depends(get_db)):
    session = db.get(SessionModel, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    repo_data = None
    if session.repository:
        repo_data = {
            "owner": session.repository.owner,
            "name": session.repository.name,
            "clone_url": session.repository.clone_url,
            "source_url": session.repository.source_url,
        }

    return SessionDetail(
        session_id=session.id,
        status=session.status,
        source_url=session.repository.source_url if session.repository else None,
        pr_url=session.pr_url,
        branch_name=session.branch_name,
        current_iteration=session.current_iteration,
        iteration_count=session.iteration_count,
        error_message=session.error_message,
        repository=repo_data,
        created_at=session.start_time,
    )


@router.get("/sessions/{session_id}/patches")
async def get_session_patches(session_id: UUID, db: Session = Depends(get_db)):
    session = db.get(SessionModel, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    iterations = (
        db.query(Iteration)
        .filter(Iteration.session_id == session_id)
        .order_by(Iteration.iteration_number)
        .all()
    )
    result: list[IterationItem] = []
    for it in iterations:
        patches = db.query(Patch).filter(Patch.iteration_id == it.id).all()
        result.append(
            IterationItem(
                id=it.id,
                iteration_number=it.iteration_number,
                status=it.status or "UNKNOWN",
                patches=[
                    PatchItem(id=p.id, file_path=p.file_path, status=p.status, created_at=p.created_at)
                    for p in patches
                ],
            )
        )
    return {"session_id": str(session_id), "iterations": result}


@router.post("/sessions/{session_id}/cancel")
async def cancel_session(session_id: UUID, db: Session = Depends(get_db)):
    session = db.get(SessionModel, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    manager_session = SessionManager(db, session_id)
    if not manager_session.cancel():
        raise HTTPException(status_code=409, detail=f"Cannot cancel session in status {session.status}")

    if session.celery_task_id:
        celery_app.control.revoke(session.celery_task_id, terminate=True, signal="SIGTERM")

    return {"session_id": str(session_id), "status": "CANCELLED"}


@router.post("/sessions/{session_id}/retry", response_model=SessionResponse, status_code=202)
async def retry_session(session_id: UUID, db: Session = Depends(get_db)):
    session = db.get(SessionModel, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.status not in ("FAILED", "CANCELLED"):
        raise HTTPException(status_code=409, detail="Only failed or cancelled sessions can be retried")

    session.status = "PENDING"
    session.error_message = None
    task = start_repair_session.delay(str(session_id))
    session.celery_task_id = task.id
    db.commit()

    return SessionResponse(session_id=session_id, status="PENDING", message="Retry queued")


@router.get("/sessions/{session_id}/task")
async def get_task_status(session_id: UUID, db: Session = Depends(get_db)):
    session = db.get(SessionModel, session_id)
    if not session or not session.celery_task_id:
        raise HTTPException(status_code=404, detail="Task not found")
    result = AsyncResult(session.celery_task_id, app=celery_app)
    return {"session_id": str(session_id), "task_id": session.celery_task_id, "state": result.state}


@router.websocket("/sessions/{session_id}/stream")
async def websocket_endpoint(websocket: WebSocket, session_id: UUID):
    """Stream live repair events via Redis pub/sub bridge."""
    await manager.connect(session_id, websocket)
    try:
        await subscribe_session_channel(session_id, websocket)
    except WebSocketDisconnect:
        manager.disconnect(session_id, websocket)
        logger.info("api.websocket.disconnected", session_id=str(session_id))
