"""Role repository."""

from __future__ import annotations

from app.models.role import Role
from app.repositories.base import AsyncRepository


class RoleRepository(AsyncRepository[Role]):
    def __init__(self) -> None:
        super().__init__(Role)