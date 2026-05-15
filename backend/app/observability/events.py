import json
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

import redis
import structlog

from app.config.settings import settings

logger = structlog.get_logger()

_redis_client: redis.Redis | None = None


def _get_redis() -> redis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_client


def publish_session_event(
    session_id: str | UUID,
    event_type: str,
    payload: dict[str, Any] | None = None,
) -> None:
    """Publish structured events for WebSocket subscribers via Redis pub/sub."""
    message = {
        "type": event_type,
        "session_id": str(session_id),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "payload": payload or {},
    }
    channel = f"session:{session_id}"
    try:
        _get_redis().publish(channel, json.dumps(message))
    except Exception as exc:
        logger.warning("events.publish_failed", session_id=str(session_id), error=str(exc))
