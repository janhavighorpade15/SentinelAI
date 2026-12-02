from __future__ import annotations

import asyncio
from typing import Any

import httpx

from app.config.settings import Settings
from app.logging.logger import get_logger

logger = get_logger("backend.client")


class BackendClient:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self.settings = settings
        self._owns_client = client is None
        headers = self._build_auth_headers()
        self.client = client or httpx.AsyncClient(
            base_url=settings.backend_url,
            timeout=settings.request_timeout,
            headers=headers,
        )
        if client is not None and headers:
            self.client.headers.update(headers)

    def _build_auth_headers(self) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.settings.backend_bearer_token:
            headers["Authorization"] = f"Bearer {self.settings.backend_bearer_token}"
        elif self.settings.backend_api_key:
            headers["X-AI-API-Key"] = self.settings.backend_api_key
        return headers

    async def close(self) -> None:
        if self._owns_client:
            await self.client.aclose()

    async def get_backend_health(self) -> dict[str, Any]:
        response = await self._request("GET", "/health")
        return response.json() if response is not None else {"status": "unavailable"}

    async def post_detections(self, payload: dict[str, Any]) -> bool:
        response = await self._request("POST", "/api/v1/ai/detections", json=payload)
        return response is not None

    async def post_events(self, payload: dict[str, Any]) -> bool:
        response = await self._request("POST", "/api/v1/ai/events", json=payload)
        return response is not None

    async def post_heartbeat(self, payload: dict[str, Any]) -> bool:
        response = await self._request("POST", "/api/v1/ai/heartbeat", json=payload)
        return response is not None

    async def post_snapshots(self, payload: dict[str, Any]) -> bool:
        response = await self._request("POST", "/api/v1/ai/snapshots", json=payload)
        return response is not None

    async def post_videos(self, payload: dict[str, Any]) -> bool:
        response = await self._request("POST", "/api/v1/ai/videos", json=payload)
        return response is not None

    async def post_stream_frame(self, camera_code: str, payload: dict[str, Any]) -> bool:
        response = await self._request("POST", f"/api/v1/stream/{camera_code}/frame", json=payload)
        return response is not None

    async def _request(self, method: str, url: str, **kwargs: Any) -> httpx.Response | None:
        retries = max(0, self.settings.max_retries)
        backoff = max(0.01, self.settings.retry_delay)

        for attempt in range(retries + 1):
            try:
                response = await self.client.request(method, url, **kwargs)
                if 200 <= response.status_code < 400:
                    return response
                logger.warning(
                    "backend_http_error",
                    extra={"url": url, "status_code": response.status_code, "attempt": attempt},
                )
            except httpx.HTTPError as exc:
                logger.error("backend_request_failed", extra={"url": url, "attempt": attempt, "error": str(exc)})

            if attempt < retries:
                await asyncio.sleep(backoff * (2**attempt))

        return None
