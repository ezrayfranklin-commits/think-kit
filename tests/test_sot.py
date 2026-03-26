"""Tests for sot.py."""

import pytest
import respx
from httpx import Response

from think_kit.client import LLMClient
from think_kit.models import SkeletonPoint, ThinkKitConfig
from think_kit.sot import SoT, parse_skeleton

API_BASE = "https://mock-api.test/v1"

SKELETON_TEXT = """\
1. Flexibility in schedule
2. Reduced commute time
3. Better work-life balance
4. Cost savings
5. Access to global talent"""


def _chat_response(content: str) -> dict:
    return {
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
    }


# -- parse_skeleton ---------------------------------------------------------


def test_parse_skeleton_basic():
    points = parse_skeleton(SKELETON_TEXT)
    assert len(points) == 5
    assert points[0].index == 1
    assert points[0].title == "Flexibility in schedule"
    assert points[4].index == 5


def test_parse_skeleton_with_paren():
    text = "1) Point A\n2) Point B"
    points = parse_skeleton(text)
    assert len(points) == 2
    assert points[0].title == "Point A"


def test_parse_skeleton_with_colon():
    text = "1: First thing\n2: Second thing"
    points = parse_skeleton(text)
    assert len(points) == 2


def test_parse_skeleton_max_points():
    text = "\n".join(f"{i}. Point {i}" for i in range(1, 20))
    points = parse_skeleton(text, max_points=5)
    assert len(points) == 5


def test_parse_skeleton_empty():
    points = parse_skeleton("no numbered items here")
    assert len(points) == 0


# -- SoT pipeline ----------------------------------------------------------


@pytest.fixture
def config():
    return ThinkKitConfig(api_base=API_BASE, api_key="k", max_skeleton_points=5)


@pytest.fixture
def sot(config):
    return SoT(LLMClient(config), config)


@pytest.mark.asyncio
@respx.mock
async def test_sot_generate_skeleton(sot):
    respx.post(f"{API_BASE}/chat/completions").mock(
        return_value=Response(200, json=_chat_response(SKELETON_TEXT))
    )
    points, usage = await sot.generate_skeleton("benefits of remote work")
    assert len(points) == 5
    assert usage.api_calls == 1
    await sot.client.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_sot_expand_skeleton(sot):
    points = [
        SkeletonPoint(index=1, title="Flexibility"),
        SkeletonPoint(index=2, title="Cost savings"),
    ]
    respx.post(f"{API_BASE}/chat/completions").mock(
        return_value=Response(200, json=_chat_response("Elaboration text here."))
    )
    expanded, usage = await sot.expand_skeleton("benefits of remote work", points)
    assert len(expanded) == 2
    assert expanded[0].expanded_text == "Elaboration text here."
    assert usage.api_calls == 2
    await sot.client.aclose()


def test_sot_merge():
    points = [
        SkeletonPoint(index=1, title="Flexibility", expanded_text="You can set your own hours."),
        SkeletonPoint(index=2, title="Savings", expanded_text="No commute costs."),
    ]
    merged = SoT.merge(points)
    assert "1. Flexibility: You can set your own hours." in merged
    assert "2. Savings: No commute costs." in merged


@pytest.mark.asyncio
@respx.mock
async def test_sot_full_run(sot):
    route = respx.post(f"{API_BASE}/chat/completions")
    # First call: skeleton; subsequent calls: expansions
    route.side_effect = [
        Response(200, json=_chat_response("1. Point A\n2. Point B")),
        Response(200, json=_chat_response("Expanded A.")),
        Response(200, json=_chat_response("Expanded B.")),
    ]
    answer, points, usage = await sot.run("test question")
    assert len(points) == 2
    assert "Point A" in answer
    assert "Expanded A." in answer
    assert usage.api_calls == 3
    await sot.client.aclose()
