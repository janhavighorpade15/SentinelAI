"""Notification repository."""

from __future__ import annotations

from app.models.notification import Notification
from app.repositories.base import AsyncRepository


class NotificationRepository(AsyncRepository[Notification]):
    def __init__(self) -> None:
        super().__init__(Notification)