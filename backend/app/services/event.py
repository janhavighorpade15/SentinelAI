"""Event service."""

from __future__ import annotations

from app.repositories.event import EventRepository
from app.services.base import CRUDService


class EventService(CRUDService):
    def __init__(self, repository: EventRepository | None = None) -> None:
        super().__init__(repository or EventRepository())