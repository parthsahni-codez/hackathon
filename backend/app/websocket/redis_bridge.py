import asyncio
import json
from uuid import UUID

import redis.asyncio as aioredis
from fastapi import WebSocket
from starlette.websockets import WebSocketDisconnect

from app.config.settings import settings
from app.websocket.manager import manager


async def subscribe_session_channel(session_id: UUID, websocket: WebSocket) -> None:
    """Forward Redis pub/sub messages to all WebSocket clients for this session."""
    client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    pubsub = client.pubsub()
    channel = f"session:{session_id}"

    await pubsub.subscribe(channel)
    await manager.broadcast(session_id, {"type": "connected", "session_id": str(session_id)})

    async def wait_for_disconnect() -> None:
        try:
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            return

    disconnect_task = asyncio.create_task(wait_for_disconnect())

    try:
        while not disconnect_task.done():
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if message and message.get("type") == "message":
                data = json.loads(message["data"])
                await manager.broadcast(session_id, data)
            await asyncio.sleep(0.05)
    finally:
        disconnect_task.cancel()
        await pubsub.unsubscribe(channel)
        await pubsub.close()
        await client.close()
