"""Authentication service."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import TOKEN_TYPE_REFRESH
from app.core.exceptions import AuthenticationError
from app.core.security import create_access_token, create_refresh_token, decode_token, verify_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import AuthResponse, TokenPair
from app.services.user import UserService


class TokenRevocationService:
    def __init__(self, redis_client: Redis | None) -> None:
        self.redis_client = redis_client

    async def is_revoked(self, jti: str) -> bool:
        if self.redis_client is None:
            return False
        return bool(await self.redis_client.get(f"token:blacklist:{jti}"))

    async def revoke(self, token: str) -> None:
        if self.redis_client is None:
            return
        payload = decode_token(token)
        ttl = int(payload["exp"]) - int(datetime.now(timezone.utc).timestamp())
        if ttl > 0:
            await self.redis_client.setex(f"token:blacklist:{payload['jti']}", ttl, "1")


class AuthService:
    def __init__(self, user_service: UserService | None = None, revocation_service: TokenRevocationService | None = None) -> None:
        self.user_service = user_service or UserService()
        self.user_repository: UserRepository = self.user_service.user_repository
        self.revocation_service = revocation_service or TokenRevocationService(None)

    async def authenticate(self, session: AsyncSession, email: str, password: str) -> AuthResponse:
        user = await self.user_repository.get_by_email(session, email)
        if user is None or user.is_deleted or not user.is_active or not verify_password(password, user.password_hash):
            raise AuthenticationError()
        tokens = self._build_tokens(user)
        return AuthResponse(user=user, **tokens)

    async def refresh(self, session: AsyncSession, refresh_token: str) -> TokenPair:
        payload = decode_token(refresh_token)
        if payload.get("type") != TOKEN_TYPE_REFRESH:
            raise AuthenticationError("Invalid refresh token")
        if await self.revocation_service.is_revoked(str(payload["jti"])):
            raise AuthenticationError("Token has been revoked")

        subject = payload.get("sub")
        if subject is None:
            raise AuthenticationError()

        user = await self.user_repository.get(session, UUID(str(subject)))
        if user is None or user.is_deleted or not user.is_active:
            raise AuthenticationError()
        return TokenPair(**self._build_tokens(user))

    async def logout(self, access_token: str | None = None, refresh_token: str | None = None) -> None:
        if access_token:
            await self.revocation_service.revoke(access_token)
        if refresh_token:
            await self.revocation_service.revoke(refresh_token)

    def _build_tokens(self, user: User) -> dict[str, object]:
        role_names = [role.name for role in user.roles]
        claims = {"roles": role_names, "is_superuser": user.is_superuser}
        access_token = create_access_token(subject=str(user.id), extra_claims=claims)
        refresh_token = create_refresh_token(subject=str(user.id), extra_claims=claims)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_in": 15 * 60,
            "token_type": "bearer",
        }