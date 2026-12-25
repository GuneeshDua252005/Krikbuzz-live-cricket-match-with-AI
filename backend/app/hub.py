"""Per-match WebSocket broadcaster with gap-free replay-before-live delivery."""

import asyncio
from collections import defaultdict
from typing import Any

from fastapi import WebSocket

from app.database import Database


class WebSocketHub:
    """In-process fan-out hub. Replace the transport with Redis for multi-worker use."""

    def __init__(self) -> None:
        self._subscribers: dict[str, set[WebSocket]] = defaultdict(set)
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    async def persist_and_broadcast_ball(
        self,
        database: Database,
        match_id: str,
        delivery: dict[str, Any],
        max_overs: int,
    ) -> dict[str, Any]:
        """Commit and broadcast under the same lock used by replay subscriptions."""
        async with self._locks[match_id]:
            ball = database.create_ball(match_id, delivery, max_overs)
            await self._broadcast_locked(match_id, {"type": "ball", **ball})
            return ball

    async def replay_then_subscribe(
        self, websocket: WebSocket, database: Database, match_id: str, since: int
    ) -> None:
        """Send all missed rows before registering the socket for future live events."""
        async with self._locks[match_id]:
            missed_balls = database.list_balls(match_id, since=since)
            for ball in missed_balls:
                await websocket.send_json({"type": "ball", **ball})
            self._subscribers[match_id].add(websocket)

    async def broadcast(self, match_id: str, event: dict[str, Any]) -> None:
        async with self._locks[match_id]:
            await self._broadcast_locked(match_id, event)

    async def _broadcast_locked(
        self, match_id: str, event: dict[str, Any]
    ) -> None:
        subscribers = list(self._subscribers[match_id])
        if not subscribers:
            return
        results = await asyncio.gather(
            *(socket.send_json(event) for socket in subscribers),
            return_exceptions=True,
        )
        for socket, result in zip(subscribers, results):
            if isinstance(result, Exception):
                self._subscribers[match_id].discard(socket)

    async def remove(self, match_id: str, websocket: WebSocket) -> None:
        async with self._locks[match_id]:
            self._subscribers[match_id].discard(websocket)


hub = WebSocketHub()
