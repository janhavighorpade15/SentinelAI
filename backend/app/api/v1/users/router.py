"""User management endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_user_service, require_roles
from app.database.session import get_db
from app.schemas.user import UserCreate, UserList, UserRead, UserUpdate

router = APIRouter(dependencies=[Depends(require_roles("admin"))])


@router.get("", response_model=UserList)
async def list_users(session=Depends(get_db), service=Depends(get_user_service), page: int = Query(default=1, ge=1), size: int = Query(default=20, ge=1, le=100)) -> UserList:
    items, meta = await service.list(session, page=page, size=size)
    return UserList(items=items, meta=meta)


@router.post("", response_model=UserRead)
async def create_user(payload: UserCreate, session=Depends(get_db), service=Depends(get_user_service)) -> UserRead:
    return await service.create(session, payload.model_dump())


@router.get("/{user_id}", response_model=UserRead)
async def get_user(user_id: UUID, session=Depends(get_db), service=Depends(get_user_service)) -> UserRead:
    return await service.get(session, user_id)


@router.put("/{user_id}", response_model=UserRead)
async def update_user(user_id: UUID, payload: UserUpdate, session=Depends(get_db), service=Depends(get_user_service)) -> UserRead:
    return await service.update(session, user_id, payload.model_dump(exclude_unset=True))


@router.delete("/{user_id}")
async def delete_user(user_id: UUID, session=Depends(get_db), service=Depends(get_user_service)) -> dict[str, str]:
    await service.delete(session, user_id)
    return {"message": "User deleted"}