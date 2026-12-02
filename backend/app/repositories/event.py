"""Event repository."""

from __future__ import annotations

from app.models.event import Event
from app.repositories.base import AsyncRepository


class EventRepository(AsyncRepository[Event]):
    def __init__(self) -> None:
        super().__init__(Event)