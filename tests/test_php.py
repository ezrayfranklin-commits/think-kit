"""Tests for php.py."""

import pytest
import respx
from httpx import Response

from think_kit.client import LLMClient
from think_kit.models import ThinkKitConfig
from think_kit.php import PHP

API_BASE = "https://mock-api.test/v1"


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
        max_php_rounds=3,
        php_similarity_threshold=0.85,
    )


@pytest.fixture
def php(config):
    return PHP(LLMClient(config), config)


@pytest.mark.asyncio
@respx.mock
async def test_php_converges_immediately(php):
    """When v2 is nearly identical to v1, stop after 1 refinement."""
    route = respx.post(f"{API_BASE}/chat/completions")
    # initial_answer provided, so first API call is refinement
    # Return something very similar to trigger convergence
    route.mock(
        return_value=Response(
            200, json=_chat_response("Remote work has many benefits and advantages.")
        )
    )
    final, intermediates, iters, converged, usage = await php.refine(
        "benefits of remote work",
        initial_answer="Remote work has many benefits and advantages.",
    )
    assert converged is True
    assert iters == 2  # v1 (initial) + v2
    assert len(intermediates) == 2
    await php.client.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_php_without_initial_answer(php):
    """When no initial answer, PHP generates v1 itself."""
    route = respx.post(f"{API_BASE}/chat/completions")
    # v1, then v2 (converges)
    route.side_effect = [
        Response(200, json=_chat_response("Answer version 1.")),
        Response(200, json=_chat_response("Answer version 1.")),
    ]
    final, intermediates, iters, converged, usage = await php.refine(
        "a question",
    )
    assert converged is True
    assert len(intermediates) == 2
    # 1 call for v1 + 1 call for v2
    assert usage.api_calls == 2
    await php.client.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_php_max_rounds(php):
    """When answers never converge, stop at max_php_rounds."""
    route = respx.post(f"{API_BASE}/chat/completions")
    # Each response is completely different
    route.side_effect = [
        Response(200, json=_chat_response("Alpha bravo charlie.")),
        Response(200, json=_chat_response("Delta echo foxtrot.")),
        Response(200, json=_chat_response("Golf hotel india.")),
        Response(200, json=_chat_response("Juliet kilo lima.")),
    ]
    final, intermediates, iters, converged, usage = await php.refine("q")
    assert converged is False
    # v1 + 3 rounds (max_php_rounds=3) = 4 intermediates
    assert len(intermediates) == 4
    assert iters == 4
    await php.client.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_php_hint_prompt_format(php):
    """Verify that the hint prompt includes the previous answer."""
    calls = []

    def capture_request(request):
        import json

        body = json.loads(request.content)
        calls.append(body)
        return Response(200, json=_chat_response("same answer"))

    respx.post(f"{API_BASE}/chat/completions").mock(side_effect=capture_request)
    await php.refine("test q", initial_answer="initial hint")

    # The first API call should contain the hint
    assert len(calls) >= 1
    user_msg = calls[0]["messages"][-1]["content"]
    assert "initial hint" in user_msg
    await php.client.aclose()
