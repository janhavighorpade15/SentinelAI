"""Alert endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_alert_service, require_roles
from app.database.session import get_db
from app.models.alert import AlertSeverity, AlertStatus
from app.schemas.alert import AlertCreate, AlertList, AlertRead, AlertUpdate

router = APIRouter(dependencies=[Depends(require_roles("operator", "admin"))])


@router.get("", response_model=AlertList)
async def list_alerts(
    session=Depends(get_db),
    service=Depends(get_alert_service),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    severity: AlertSeverity | None = None,
    status: AlertStatus | None = None,
    camera_id: UUID | None = None,
    sort_by: str = Query(default="created_at"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
) -> AlertList:
    items, meta = await service.list_alerts(
        session,
        page=page,
        size=size,
        search=search,
        severity=severity,
        status=status,
        camera_id=camera_id,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return AlertList(items=items, meta=meta)


@router.post("", response_model=AlertRead)
async def create_alert(payload: AlertCreate, session=Depends(get_db), service=Depends(get_alert_service)) -> AlertRead:
    created = await service.create(session, payload.model_dump())
    await session.commit()
    return await service.get_alert_read(session, created.id)


@router.get("/{alert_id}", response_model=AlertRead)
async def get_alert(alert_id: UUID, session=Depends(get_db), service=Depends(get_alert_service)) -> AlertRead:
    return await service.get_alert_read(session, alert_id)


@router.put("/{alert_id}", response_model=AlertRead)
async def update_alert(alert_id: UUID, payload: AlertUpdate, session=Depends(get_db), service=Depends(get_alert_service)) -> AlertRead:
    updated = await service.update(session, alert_id, payload.model_dump(exclude_unset=True))
    await session.commit()
    return await service.get_alert_read(session, updated.id)


@router.patch("/{alert_id}/acknowledge", response_model=AlertRead)
async def acknowledge_alert(alert_id: UUID, session=Depends(get_db), service=Depends(get_alert_service)) -> AlertRead:
    return await service.acknowledge(session, alert_id)


@router.patch("/{alert_id}/resolve", response_model=AlertRead)
async def resolve_alert(alert_id: UUID, session=Depends(get_db), service=Depends(get_alert_service)) -> AlertRead:
    return await service.resolve(session, alert_id)


@router.patch("/{alert_id}/dismiss", response_model=AlertRead)
async def dismiss_alert(alert_id: UUID, session=Depends(get_db), service=Depends(get_alert_service)) -> AlertRead:
    return await service.dismiss(session, alert_id)


@router.delete("/{alert_id}")
async def delete_alert(alert_id: UUID, session=Depends(get_db), service=Depends(get_alert_service)) -> dict[str, str]:
    await service.delete_alert(session, alert_id)
    return {"message": "Alert deleted"}