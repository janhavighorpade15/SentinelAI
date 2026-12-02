"""Restricted zone repository."""

from __future__ import annotations

from app.models.restricted_zone import RestrictedZone
from app.repositories.base import AsyncRepository


class RestrictedZoneRepository(AsyncRepository[RestrictedZone]):
    def __init__(self) -> None:
        super().__init__(RestrictedZone)