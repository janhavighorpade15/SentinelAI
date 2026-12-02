"""Authentication endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_auth_service, get_current_user
from app.database.session import get_db
from app.schemas.auth import AuthResponse, LoginRequest, LogoutRequest, RefreshRequest, TokenPair
from app.schemas.user import UserRead

router = APIRouter()


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, session=Depends(get_db), auth_service=Depends(get_auth_service)) -> AuthResponse:
    return await auth_service.authenticate(session, str(payload.email), payload.password)


@router.post("/refresh", response_model=TokenPair)
async def refresh(payload: RefreshRequest, session=Depends(get_db), auth_service=Depends(get_auth_service)) -> TokenPair:
    return await auth_service.refresh(session, payload.refresh_token)


@router.post("/logout")
async def logout(payload: LogoutRequest, auth_service=Depends(get_auth_service)) -> dict[str, str]:
    await auth_service.logout(payload.access_token, payload.refresh_token)
    return {"message": "Logged out"}


@router.get("/me", response_model=UserRead)
async def me(current_user=Depends(get_current_user)) -> UserRead:
    return current_user