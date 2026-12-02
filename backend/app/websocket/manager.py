"""WebSocket connection manager for real-time event fan-out."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class WebSocketManager:
    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, channel: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[channel].add(websocket)

    def disconnect(self, channel: str, websocket: WebSocket) -> None:
        connections = self._connections.get(channel)
        if connections is not None:
            connections.discard(websocket)
            if not connections:
                self._connections.pop(channel, None)

    async def broadcast(self, channel: str, message: dict[str, Any]) -> None:
        for websocket in list(self._connections.get(channel, set())):
            try:
                await websocket.send_json(message)
            except Exception:
                self.disconnect(channel, websocket)

    def connection_count(self, channel: str | None = None) -> int:
        if channel is None:
            return sum(len(connections) for connections in self._connections.values())
        return len(self._connections.get(channel, set()))