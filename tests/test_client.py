"""Tests for client.py using respx to mock httpx."""

import pytest
import respx
from httpx import Response

from think_kit.client import LLMClient
from think_kit.models import ThinkKitConfig

API_BASE = "https://mock-api.test/v1"


def _chat_response(content: str, prompt_t: int = 10, comp_t: int = 5) -> dict:
    return {
        "choices": [{"message": {"content": content}}],
        "usage": {
            "prompt_tokens": prompt_t,
            "completion_tokens": comp_t,
            "total_tokens": prompt_t + comp_t,
        },
    }


@pytest.fixture
def config():
    return ThinkKitConfig(api_base=API_BASE, api_key="test-key", model="test-model")


@pytest.fixture
def client(config):
    return LLMClient(config)


@pytest.mark.asyncio
@respx.mock
async def test_chat_single(client):
    respx.post(f"{API_BASE}/chat/completions").mock(
        return_value=Response(200, json=_chat_response("hello"))
    )
    resp = await client.chat([{"role": "user", "content": "hi"}])
    assert resp.content == "hello"
    assert resp.usage.api_calls == 1
    assert resp.usage.total_tokens == 15
    await client.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_chat_batch(client):
    respx.post(f"{API_BASE}/chat/completions").mock(
        return_value=Response(200, json=_chat_response("expanded"))
    )
    results = await client.chat_batch(
        [
            [{"role": "user", "content": "q1"}],
            [{"role": "user", "content": "q2"}],
            [{"role": "user", "content": "q3"}],
        ]
    )
    assert len(results) == 3
    assert all(r.content == "expanded" for r in results)
    await client.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_chat_retry_on_429(client):
    route = respx.post(f"{API_BASE}/chat/completions")
    route.side_effect = [
        Response(429, json={"error": "rate limited"}),
        Response(200, json=_chat_response("ok")),
    ]
    resp = await client.chat([{"role": "user", "content": "hi"}])
    assert resp.content == "ok"
    assert route.call_count == 2
    await client.aclose()


@respx.mock
def test_chat_sync(client):
    respx.post(f"{API_BASE}/chat/completions").mock(
        return_value=Response(200, json=_chat_response("sync reply"))
    )
    resp = client.chat_sync([{"role": "user", "content": "hi"}])
    assert resp.content == "sync reply"


@pytest.mark.asyncio
@respx.mock
async def test_total_usage_accumulates(client):
    respx.post(f"{API_BASE}/chat/completions").mock(
        return_value=Response(200, json=_chat_response("x", 10, 5))
    )
    await client.chat([{"role": "user", "content": "a"}])
    await client.chat([{"role": "user", "content": "b"}])
    assert client.total_usage.api_calls == 2
    assert client.total_usage.total_tokens == 30
    await client.aclose()
