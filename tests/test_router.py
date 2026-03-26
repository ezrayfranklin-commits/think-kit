"""Tests for router.py."""

import pytest
import respx
from httpx import Response

from think_kit.client import LLMClient
from think_kit.models import ThinkKitConfig, ThinkMode
from think_kit.router import llm_route, regex_route, route

API_BASE = "https://mock-api.test/v1"


def _chat_response(content: str) -> dict:
    return {
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 1, "total_tokens": 6},
    }


# -- regex_route -----------------------------------------------------------


def test_regex_math():
    assert regex_route("Solve x^2 + 3x - 4 = 0") == ThinkMode.php_only


def test_regex_code():
    assert regex_route("Write a Python function to sort a list") == ThinkMode.php_only


def test_regex_calculate():
    assert regex_route("Calculate the integral of sin(x)") == ThinkMode.php_only


def test_regex_step_by_step():
    assert regex_route("Explain step by step how to bake bread") == ThinkMode.php_only


def test_regex_general():
    assert regex_route("What are the benefits of remote work?") == ThinkMode.sot_php


def test_regex_direct_capital():
    assert regex_route("What is the capital of France?") == ThinkMode.direct


def test_regex_direct_who():
    assert regex_route("Who is the president of the US?") == ThinkMode.direct


def test_regex_chinese_general():
    assert regex_route("远程办公的优势有哪些？") == ThinkMode.sot_php


# -- llm_route -------------------------------------------------------------


@pytest.mark.asyncio
@respx.mock
async def test_llm_route_returns_a():
    config = ThinkKitConfig(api_base=API_BASE, api_key="k")
    client = LLMClient(config)
    respx.post(f"{API_BASE}/chat/completions").mock(
        return_value=Response(200, json=_chat_response("A"))
    )
    mode, usage = await llm_route("benefits of remote work", client)
    assert mode == ThinkMode.sot_php
    assert usage.api_calls == 1
    await client.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_llm_route_returns_b():
    config = ThinkKitConfig(api_base=API_BASE, api_key="k")
    client = LLMClient(config)
    respx.post(f"{API_BASE}/chat/completions").mock(
        return_value=Response(200, json=_chat_response("B"))
    )
    mode, _ = await llm_route("solve x^2=4", client)
    assert mode == ThinkMode.php_only
    await client.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_llm_route_returns_c():
    config = ThinkKitConfig(api_base=API_BASE, api_key="k")
    client = LLMClient(config)
    respx.post(f"{API_BASE}/chat/completions").mock(
        return_value=Response(200, json=_chat_response("C"))
    )
    mode, _ = await llm_route("capital of France", client)
    assert mode == ThinkMode.direct
    await client.aclose()


# -- route (combined) -------------------------------------------------------


@pytest.mark.asyncio
async def test_route_auto_off():
    config = ThinkKitConfig(auto_route=False, default_mode=ThinkMode.direct)
    mode, usage = await route("anything", config)
    assert mode == ThinkMode.direct
    assert usage.api_calls == 0
