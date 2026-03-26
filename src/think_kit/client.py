"""Async HTTP client for OpenAI-compatible chat/completions APIs."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from think_kit.models import ThinkKitConfig, TokenUsage

# Type alias for a chat message
Message = dict[str, str]


class ChatResponse:
    """Thin wrapper around an API response."""

    __slots__ = ("content", "usage")

    def __init__(self, content: str, usage: TokenUsage) -> None:
        self.content = content
        self.usage = usage


class LLMClient:
    """Async (and sync) client for /chat/completions endpoints."""

    def __init__(self, config: ThinkKitConfig) -> None:
        self.config = config
        self._async_client: httpx.AsyncClient | None = None
        self._total_usage = TokenUsage()

    @property
    def total_usage(self) -> TokenUsage:
        return self._total_usage

    # -- lifecycle ----------------------------------------------------------

    async def _ensure_async(self) -> httpx.AsyncClient:
        if self._async_client is None or self._async_client.is_closed:
            self._async_client = httpx.AsyncClient(
                base_url=self.config.api_base,
                headers=self._headers(),
                timeout=120.0,
            )
        return self._async_client

    async def aclose(self) -> None:
        if self._async_client and not self._async_client.is_closed:
            await self._async_client.aclose()

    def _headers(self) -> dict[str, str]:
        h: dict[str, str] = {"Content-Type": "application/json"}
        if self.config.api_key:
            h["Authorization"] = f"Bearer {self.config.api_key}"
        return h

    # -- core ---------------------------------------------------------------

    async def chat(self, messages: list[Message]) -> ChatResponse:
        """Single chat completion call with one retry on 429/5xx."""
        client = await self._ensure_async()
        payload = self._build_payload(messages)

        for attempt in range(2):
            resp = await client.post("/chat/completions", json=payload)
            if resp.status_code in (429, 500, 502, 503) and attempt == 0:
                wait = 2 ** attempt
                await asyncio.sleep(wait)
                continue
            resp.raise_for_status()
            return self._parse_response(resp.json())

        # Should not reach here, but just in case
        resp.raise_for_status()
        return self._parse_response(resp.json())  # type: ignore[possibly-undefined]

    async def chat_batch(
        self,
        message_sets: list[list[Message]],
        concurrency: int | None = None,
    ) -> list[ChatResponse]:
        """Concurrent batch of chat calls controlled by a semaphore."""
        sem = asyncio.Semaphore(concurrency or self.config.parallel_max_concurrency)

        async def _guarded(msgs: list[Message]) -> ChatResponse:
            async with sem:
                return await self.chat(msgs)

        return await asyncio.gather(*[_guarded(ms) for ms in message_sets])

    def chat_sync(self, messages: list[Message]) -> ChatResponse:
        """Blocking convenience wrapper (creates a fresh httpx.Client)."""
        payload = self._build_payload(messages)
        with httpx.Client(
            base_url=self.config.api_base,
            headers=self._headers(),
            timeout=120.0,
        ) as client:
            resp = client.post("/chat/completions", json=payload)
            resp.raise_for_status()
            return self._parse_response(resp.json())

    # -- helpers ------------------------------------------------------------

    def _build_payload(self, messages: list[Message]) -> dict[str, Any]:
        return {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
        }

    def _parse_response(self, data: dict[str, Any]) -> ChatResponse:
        content = data["choices"][0]["message"]["content"]
        raw_usage = data.get("usage", {})
        usage = TokenUsage(
            prompt_tokens=raw_usage.get("prompt_tokens", 0),
            completion_tokens=raw_usage.get("completion_tokens", 0),
            total_tokens=raw_usage.get("total_tokens", 0),
            api_calls=1,
        )
        self._total_usage += usage
        return ChatResponse(content=content, usage=usage)
