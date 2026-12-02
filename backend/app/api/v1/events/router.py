"""Event endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_event_service, require_roles
from app.database.session import get_db
from app.schemas.event import EventCreate, EventList, EventRead, EventUpdate

router = APIRouter(dependencies=[Depends(require_roles("operator", "admin"))])


@router.get("", response_model=EventList)
async def list_events(session=Depends(get_db), service=Depends(get_event_service), page: int = Query(default=1, ge=1), size: int = Query(default=20, ge=1, le=100)) -> EventList:
    items, meta = await service.list(session, page=page, size=size)
    return EventList(items=items, meta=meta)


@router.post("", response_model=EventRead)
async def create_event(payload: EventCreate, session=Depends(get_db), service=Depends(get_event_service)) -> EventRead:
    return await service.create(session, payload.model_dump())


@router.get("/{event_id}", response_model=EventRead)
async def get_event(event_id: UUID, session=Depends(get_db), service=Depends(get_event_service)) -> EventRead:
    return await service.get(session, event_id)


@router.put("/{event_id}", response_model=EventRead)
async def update_event(event_id: UUID, payload: EventUpdate, session=Depends(get_db), service=Depends(get_event_service)) -> EventRead:
    return await service.update(session, event_id, payload.model_dump(exclude_unset=True))