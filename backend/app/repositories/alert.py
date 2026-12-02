"""Alert repository."""

from __future__ import annotations

from app.models.alert import Alert
from app.repositories.base import AsyncRepository


class AlertRepository(AsyncRepository[Alert]):
    def __init__(self) -> None:
        super().__init__(Alert)