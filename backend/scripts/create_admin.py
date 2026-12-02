"""Bootstrap an initial administrator account."""

from __future__ import annotations

import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config.settings import get_settings
from app.database.session import AsyncSessionLocal
from app.models.role import Role
from app.repositories.role import RoleRepository
from app.services.user import UserService


async def main() -> None:
    settings = get_settings()
    if not settings.default_admin_email or not settings.default_admin_password:
        raise RuntimeError("DEFAULT_ADMIN_EMAIL and DEFAULT_ADMIN_PASSWORD must be set")

    async with AsyncSessionLocal() as session:
        role_repository = RoleRepository()
        admin_role = await role_repository.get_by_field(session, "name", "admin")
        if admin_role is None:
            admin_role = Role(name="admin", description="Platform administrator")
            session.add(admin_role)
            await session.flush()

        user_service = UserService(role_repository=role_repository)
        existing_user = await user_service.user_repository.get_by_email(session, settings.default_admin_email)
        if existing_user is None:
            await user_service.create(
                session,
                {
                    "email": settings.default_admin_email,
                    "full_name": "System Administrator",
                    "password": settings.default_admin_password,
                    "is_active": True,
                    "is_superuser": True,
                    "role_ids": [str(admin_role.id)],
                },
            )
        await session.commit()


if __name__ == "__main__":
    asyncio.run(main())