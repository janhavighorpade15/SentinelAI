from __future__ import annotations

from datetime import datetime
import mimetypes
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from fastapi import HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.deps import get_evidence_service, require_roles
from app.core.constants import TOKEN_TYPE_ACCESS
from app.core.security import TokenError, decode_token
from app.database.session import get_db
from app.repositories.user import UserRepository
from app.schemas.evidence import EvidenceList

router = APIRouter()
http_bearer = HTTPBearer(auto_error=False)


def _media_type_for(path: Path) -> str:
    guessed, _encoding = mimetypes.guess_type(str(path))
    return guessed or "application/octet-stream"


def _parse_range_header(range_header: str, file_size: int) -> tuple[int, int] | None:
    if not range_header.startswith("bytes="):
        return None
    value = range_header.replace("bytes=", "", 1).strip()
    if "," in value:
        return None

    start_text, end_text = value.split("-", 1)
    try:
        if not start_text:
            suffix_length = int(end_text)
            if suffix_length <= 0:
                return None
            start = max(file_size - suffix_length, 0)
            end = file_size - 1
        else:
            start = int(start_text)
            end = int(end_text) if end_text else file_size - 1
    except ValueError:
        return None

    if start < 0 or end < start or start >= file_size:
        return None
    end = min(end, file_size - 1)
    return start, end


def _iter_file_chunks(path: Path, start: int, end: int, chunk_size: int = 1024 * 64):
    with path.open("rb") as handle:
        handle.seek(start)
        remaining = end - start + 1
        while remaining > 0:
            read_size = min(chunk_size, remaining)
            data = handle.read(read_size)
            if not data:
                break
            remaining -= len(data)
            yield data


async def authorize_media_access(
    token: str | None = Query(default=None),
    credentials: HTTPAuthorizationCredentials | None = Depends(http_bearer),
    session=Depends(get_db),
) -> None:
    raw_token = None
    if credentials is not None and credentials.scheme.lower() == 'bearer':
        raw_token = credentials.credentials
    elif token:
        raw_token = token

    if not raw_token:
        raise HTTPException(status_code=401, detail='Not authenticated')

    try:
        payload = decode_token(raw_token)
    except TokenError as exc:
        raise HTTPException(status_code=401, detail='Invalid access token') from exc

    if payload.get('type') != TOKEN_TYPE_ACCESS:
        raise HTTPException(status_code=401, detail='Invalid access token')

    user_id = payload.get('sub')
    if user_id is None:
        raise HTTPException(status_code=401, detail='Invalid access token')

    user = await UserRepository().get(session, UUID(str(user_id)))
    if user is None or user.is_deleted or not user.is_active:
        raise HTTPException(status_code=401, detail='Not authenticated')

    role_names = {role.name for role in user.roles}
    if not user.is_superuser and not role_names.intersection({'operator', 'admin'}):
        raise HTTPException(status_code=403, detail='Forbidden')


@router.get('', response_model=EvidenceList)
async def list_evidence(
    _auth=Depends(require_roles('operator', 'admin')),
    session=Depends(get_db),
    service=Depends(get_evidence_service),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    camera_id: UUID | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
) -> EvidenceList:
    items, meta = await service.list_evidence(
        session,
        page=page,
        size=size,
        search=search,
        camera_id=camera_id,
        date_from=date_from,
        date_to=date_to,
    )
    return EvidenceList(items=items, meta=meta)


@router.delete('/{event_id}')
async def delete_evidence(
    event_id: UUID,
    _auth=Depends(require_roles('operator', 'admin')),
    session=Depends(get_db),
    service=Depends(get_evidence_service),
) -> dict[str, str]:
    await service.delete_evidence(session, event_id)
    return {'message': 'Evidence deleted'}


@router.get('/media/{path:path}')
async def get_media_file(path: str, request: Request, _auth=Depends(authorize_media_access), service=Depends(get_evidence_service)):
    resolved = service.resolve_media_path(path)
    if resolved is None:
        raise HTTPException(status_code=404, detail="Evidence file not found")

    file_size = resolved.stat().st_size
    media_type = _media_type_for(resolved)
    common_headers = {
        "Accept-Ranges": "bytes",
        "Cache-Control": "private, max-age=60",
    }

    range_header = request.headers.get("range")
    if not range_header:
        return FileResponse(path=resolved, media_type=media_type, headers=common_headers)

    parsed_range = _parse_range_header(range_header, file_size)
    if parsed_range is None:
        raise HTTPException(status_code=416, detail="Invalid range")

    start, end = parsed_range
    length = end - start + 1
    headers = {
        **common_headers,
        "Content-Range": f"bytes {start}-{end}/{file_size}",
        "Content-Length": str(length),
    }
    return StreamingResponse(
        _iter_file_chunks(resolved, start, end),
        status_code=206,
        media_type=media_type,
        headers=headers,
    )
