from fastapi import APIRouter, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, HttpUrl
from uuid import UUID, uuid4
import structlog

from app.tasks.repair_tasks import start_repair_session
from app.websocket.manager import manager

logger = structlog.get_logger()

router = APIRouter()

class RepositorySubmit(BaseModel):
    url: HttpUrl

class SessionResponse(BaseModel):
    session_id: UUID
    status: str

@router.post("/sessions", response_model=SessionResponse, status_code=202)
async def submit_repository(repo: RepositorySubmit):
    """
    Submits a new repository URL for the autonomous repair process.
    """
    session_id = uuid4()
    logger.info("api.submit_repository", url=str(repo.url), session_id=str(session_id))
    
    # Trigger celery task
    start_repair_session.delay(str(session_id))
    
    return SessionResponse(session_id=session_id, status="PENDING")

@router.get("/sessions/{session_id}")
async def get_session_status(session_id: UUID):
    """
    Fetches the current state of a repair session.
    """
    # Placeholder
    return {"session_id": str(session_id), "status": "IN_PROGRESS"}

@router.websocket("/sessions/{session_id}/stream")
async def websocket_endpoint(websocket: WebSocket, session_id: UUID):
    """
    WebSocket endpoint for real-time log streaming from Celery tasks.
    """
    await manager.connect(session_id, websocket)
    try:
        while True:
            # We keep the connection open. Clients shouldn't need to send data,
            # but we wait for text to detect client disconnects.
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(session_id, websocket)
        logger.info("api.websocket.client_disconnected", session_id=str(session_id))
