"""Question router — decides which pipeline to use."""

from __future__ import annotations

import re

from think_kit.client import LLMClient
from think_kit.models import ThinkKitConfig, ThinkMode, TokenUsage
from think_kit.prompts import ROUTER_PROMPT

# Keywords that suggest math / code / logic → skip SoT
_PHP_ONLY_PATTERN = re.compile(
    r"\b(solve|calculate|compute|proof|prove|derive|equation|integral|derivative|"
    r"code|program|function|algorithm|implement|debug|fix\s+the\s+bug|"
    r"step[\s-]*by[\s-]*step|chain[\s-]*of[\s-]*thought)\b",
    re.IGNORECASE,
)

# Keywords that suggest a trivial factual lookup → direct
_DIRECT_PATTERN = re.compile(
    r"^(what\s+is\s+the\s+(capital|population|currency|president|CEO)\s+of|"
    r"who\s+(is|was)\s+the\s+(president|CEO|founder)|"
    r"when\s+(was|did|is)\b|"
    r"how\s+many\s+\w+\s+(are|is)\s+in)\b",
    re.IGNORECASE,
)


def regex_route(question: str) -> ThinkMode:
    """Fast regex-based routing (default)."""
    if _PHP_ONLY_PATTERN.search(question):
        return ThinkMode.php_only
    if _DIRECT_PATTERN.match(question):
        return ThinkMode.direct
    return ThinkMode.sot_php


async def llm_route(question: str, client: LLMClient) -> tuple[ThinkMode, TokenUsage]:
    """LLM-based routing using the router prompt."""
    prompt = ROUTER_PROMPT.format(question=question)
    resp = await client.chat([{"role": "user", "content": prompt}])
    letter = resp.content.strip().upper()

    if letter.startswith("A"):
        mode = ThinkMode.sot_php
    elif letter.startswith("B"):
        mode = ThinkMode.php_only
    else:
        mode = ThinkMode.direct

    return mode, resp.usage


async def route(
    question: str,
    config: ThinkKitConfig,
    client: LLMClient | None = None,
) -> tuple[ThinkMode, TokenUsage]:
    """Route a question to the appropriate pipeline.

    If ``config.auto_route`` is False, returns ``config.default_mode`` immediately.
    """
    empty_usage = TokenUsage()

    if not config.auto_route:
        return config.default_mode, empty_usage

    # Try regex first
    mode = regex_route(question)
    # If regex is confident (php_only or direct), use it
    if mode != ThinkMode.sot_php:
        return mode, empty_usage

    # For sot_php from regex, optionally confirm with LLM
    if client is not None:
        return await llm_route(question, client)

    return mode, empty_usage
