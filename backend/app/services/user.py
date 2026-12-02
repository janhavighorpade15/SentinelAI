"""User service."""

from __future__ import annotations

from collections.abc import Mapping
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import get_password_hash
from app.models.user import User
from app.repositories.role import RoleRepository
from app.repositories.user import UserRepository
from app.services.base import CRUDService


class UserService(CRUDService):
    def __init__(self, user_repository: UserRepository | None = None, role_repository: RoleRepository | None = None) -> None:
        super().__init__(user_repository or UserRepository())
        self.user_repository = self.repository
        self.role_repository = role_repository or RoleRepository()

    async def create(self, session: AsyncSession, payload: Mapping[str, object]) -> User:
        data = dict(payload)
        existing_user = await self.user_repository.get_by_email(session, str(data["email"]))
        if existing_user is not None:
            raise ConflictError("User already exists")

        password = str(data.pop("password"))
        role_ids = [UUID(role_id) for role_id in data.pop("role_ids", [])]
        roles = []
        for role_id in role_ids:
            role = await self.role_repository.get(session, role_id)
            if role is None:
                raise NotFoundError("Role not found")
            roles.append(role)

        data["password_hash"] = get_password_hash(password)
        data["roles"] = roles
        return await self.user_repository.create(session, data)

    async def update(self, session: AsyncSession, object_id: UUID, payload: Mapping[str, object]) -> User:
        data = dict(payload)
        role_ids = data.pop("role_ids", None)
        password = data.pop("password", None)
        user = await self.get(session, object_id)
        if password:
            data["password_hash"] = get_password_hash(str(password))
        updated_user = await self.user_repository.update(session, user, data)

        if role_ids is not None:
            roles = []
            for role_id in role_ids:
                role = await self.role_repository.get(session, UUID(str(role_id)))
                if role is None:
                    raise NotFoundError("Role not found")
                roles.append(role)
            updated_user.roles = roles
            await session.flush()

        return updated_user