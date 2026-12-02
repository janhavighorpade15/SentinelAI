"""Async SQLAlchemy repository primitives."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Generic, TypeVar
from uuid import UUID

from sqlalchemy import asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import SoftDeleteMixin

ModelT = TypeVar("ModelT")


class AsyncRepository(Generic[ModelT]):
    """Generic asynchronous repository."""

    def __init__(self, model: type[ModelT]) -> None:
        self.model = model

    async def get(self, session: AsyncSession, object_id: UUID, *, include_deleted: bool = False) -> ModelT | None:
        statement = select(self.model).where(self.model.id == object_id)
        if not include_deleted and issubclass(self.model, SoftDeleteMixin):
            statement = statement.where(self.model.is_deleted.is_(False))
        result = await session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_field(self, session: AsyncSession, field_name: str, value: Any, *, include_deleted: bool = False) -> ModelT | None:
        field = getattr(self.model, field_name)
        statement = select(self.model).where(field == value)
        if not include_deleted and issubclass(self.model, SoftDeleteMixin):
            statement = statement.where(self.model.is_deleted.is_(False))
        result = await session.execute(statement)
        return result.scalar_one_or_none()

    async def list(
        self,
        session: AsyncSession,
        *,
        filters: Mapping[str, Any] | None = None,
        page: int = 1,
        size: int = 20,
        order_by: str = "-created_at",
        include_deleted: bool = False,
    ) -> tuple[list[ModelT], int]:
        statement = select(self.model)
        count_statement = select(func.count()).select_from(self.model)

        if not include_deleted and issubclass(self.model, SoftDeleteMixin):
            statement = statement.where(self.model.is_deleted.is_(False))
            count_statement = count_statement.where(self.model.is_deleted.is_(False))

        if filters:
            for key, value in filters.items():
                if value is None or not hasattr(self.model, key):
                    continue
                statement = statement.where(getattr(self.model, key) == value)
                count_statement = count_statement.where(getattr(self.model, key) == value)

        sort_field_name = order_by[1:] if order_by.startswith(("-", "+")) else order_by
        if hasattr(self.model, sort_field_name):
            sort_field = getattr(self.model, sort_field_name)
            statement = statement.order_by(desc(sort_field) if order_by.startswith("-") else asc(sort_field))

        statement = statement.offset((page - 1) * size).limit(size)
        items = (await session.execute(statement)).scalars().all()
        total = int((await session.execute(count_statement)).scalar_one())
        return items, total

    async def create(self, session: AsyncSession, obj_in: dict[str, Any]) -> ModelT:
        obj = self.model(**obj_in)
        session.add(obj)
        await session.flush()
        await session.refresh(obj)
        return obj

    async def update(self, session: AsyncSession, db_obj: ModelT, obj_in: dict[str, Any]) -> ModelT:
        for field, value in obj_in.items():
            if value is not None:
                setattr(db_obj, field, value)
        await session.flush()
        await session.refresh(db_obj)
        return db_obj

    async def soft_delete(self, session: AsyncSession, db_obj: ModelT) -> ModelT:
        if isinstance(db_obj, SoftDeleteMixin):
            db_obj.soft_delete()
        await session.flush()
        await session.refresh(db_obj)
        return db_obj