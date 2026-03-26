"""Tests for core.py — end-to-end pipeline tests."""

import pytest
import respx
from httpx import Response

from think_kit.core import ThinkKit
from think_kit.models import ThinkKitConfig, ThinkMode

API_BASE = "https://mock-api.test/v1"

SKELETON_RESP = "1. Point A\n2. Point B\n3. Point C"


def _chat_response(content: str) -> dict:
    return {
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
    }


@pytest.fixture
def config():
    return ThinkKitConfig(
        api_base=API_BASE,
        api_key="k",
        auto_route=False,
        default_mode=ThinkMode.sot_php,
        max_php_rounds=2,
        php_similarity_threshold=0.85,
    )


# -- direct mode ------------------------------------------------------------


@pytest.mark.asyncio
@respx.mock
async def test_direct_mode(config):
    respx.post(f"{API_BASE}/chat/completions").mock(
        return_value=Response(200, json=_chat_response("Paris."))
    )
    config.default_mode = ThinkMode.direct
    async with ThinkKit(config=config) as tk:
        result = await tk.agenerate("Capital of France?")
    assert result.final_answer == "Paris."
    assert result.mode_used == ThinkMode.direct
    assert result.token_usage.api_calls == 1


# -- php_only mode ----------------------------------------------------------


@pytest.mark.asyncio
@respx.mock
async def test_php_only_mode(config):
    route = respx.post(f"{API_BASE}/chat/completions")
    route.side_effect = [
        Response(200, json=_chat_response("v1 answer")),
        Response(200, json=_chat_response("v1 answer")),  # converges
    ]
    config.default_mode = ThinkMode.php_only
    async with ThinkKit(config=config) as tk:
        result = await tk.agenerate("Solve x=2")
    assert result.mode_used == ThinkMode.php_only
    assert result.converged is True
    assert result.iterations_count == 2


# -- sot_php mode -----------------------------------------------------------


@pytest.mark.asyncio
@respx.mock
async def test_sot_php_mode(config):
    route = respx.post(f"{API_BASE}/chat/completions")
    route.side_effect = [
        # SoT skeleton
        Response(200, json=_chat_response(SKELETON_RESP)),
        # SoT expansions (3 points)
        Response(200, json=_chat_response("Expanded A.")),
        Response(200, json=_chat_response("Expanded B.")),
        Response(200, json=_chat_response("Expanded C.")),
        # PHP refinement — converges immediately
        Response(
            200,
            json=_chat_response(
                "1. Point A: Expanded A.\n\n2. Point B: Expanded B.\n\n3. Point C: Expanded C."
            ),
        ),
    ]
    config.default_mode = ThinkMode.sot_php
    async with ThinkKit(config=config) as tk:
        result = await tk.agenerate("benefits of remote work")
    assert result.mode_used == ThinkMode.sot_php
    assert len(result.skeleton_points) == 3
    assert result.iterations_count >= 2
    assert result.latency_ms > 0


# -- forced mode override ---------------------------------------------------


@pytest.mark.asyncio
@respx.mock
async def test_forced_mode(config):
    respx.post(f"{API_BASE}/chat/completions").mock(
        return_value=Response(200, json=_chat_response("Direct answer."))
    )
    async with ThinkKit(config=config) as tk:
        result = await tk.agenerate("anything", mode=ThinkMode.direct)
    assert result.mode_used == ThinkMode.direct


# -- sync generate ----------------------------------------------------------


@respx.mock
def test_sync_generate(config):
    route = respx.post(f"{API_BASE}/chat/completions")
    route.side_effect = [
        Response(200, json=_chat_response("sync answer")),
    ]
    config.default_mode = ThinkMode.direct
    tk = ThinkKit(config=config)
    result = tk.generate("hello")
    assert result.final_answer == "sync answer"


# -- constructor shorthand --------------------------------------------------


def test_constructor_shorthand():
    tk = ThinkKit(api_base="http://localhost/v1", api_key="k", model="m")
    assert tk.config.api_base == "http://localhost/v1"
    assert tk.config.api_key == "k"
    assert tk.config.model == "m"
