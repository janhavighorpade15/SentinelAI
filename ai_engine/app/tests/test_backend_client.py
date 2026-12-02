import httpx
import pytest

from app.backend_client.client import BackendClient
from app.config.settings import Settings


@pytest.mark.asyncio
async def test_backend_health_success() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/health":
            return httpx.Response(200, json={"status": "ok"})
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        backend = BackendClient(settings=Settings(backend_url="http://test"), client=client)
        result = await backend.get_backend_health()
        assert result["status"] == "ok"


@pytest.mark.asyncio
async def test_backend_client_posts_event_with_api_key() -> None:
    seen = {"api_key": "", "path": ""}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["api_key"] = request.headers.get("X-API-Key", "")
        seen["path"] = request.url.path
        return httpx.Response(200, json={"ok": True})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        backend = BackendClient(settings=Settings(BACKEND_URL="http://test", BACKEND_API_KEY="k1"), client=client)
        ok = await backend.post_events({"event_id": "1"})
        assert ok is True

    assert seen["api_key"] == "k1"
    assert seen["path"] == "/api/v1/ai/events"


@pytest.mark.asyncio
async def test_backend_client_uses_bearer_token() -> None:
    seen = {"auth": ""}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers.get("Authorization", "")
        return httpx.Response(200, json={"status": "ok"})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        backend = BackendClient(
            settings=Settings(BACKEND_URL="http://test", BACKEND_API_KEY="k1", BACKEND_BEARER_TOKEN="token-abc"),
            client=client,
        )
        await backend.get_backend_health()

    assert seen["auth"] == "Bearer token-abc"
