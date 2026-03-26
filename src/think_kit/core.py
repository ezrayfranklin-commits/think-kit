"""ThinkKit — main orchestrator."""

from __future__ import annotations

import asyncio
import time
from typing import Self

from think_kit.client import LLMClient
from think_kit.models import ThinkKitConfig, ThinkMode, ThinkResult, TokenUsage
from think_kit.php import PHP
from think_kit.router import route
from think_kit.sot import SoT


class ThinkKit:
    """High-level SDK entry point.

    Usage::

        tk = ThinkKit(api_key="sk-...", model="gpt-4.1-mini")
        result = tk.generate("远程办公的优势有哪些？")
        print(result.final_answer)

    Or async::

        async with ThinkKit(api_key="sk-...") as tk:
            result = await tk.agenerate("远程办公的优势有哪些？")
    """

    def __init__(
        self,
        api_base: str = "https://api.openai.com/v1",
        api_key: str = "",
        model: str = "gpt-4.1-mini",
        *,
        config: ThinkKitConfig | None = None,
        **kwargs,
    ) -> None:
        if config is not None:
            self.config = config
        else:
            self.config = ThinkKitConfig(
                api_base=api_base, api_key=api_key, model=model, **kwargs
            )
        self._client = LLMClient(self.config)

    # -- context manager ----------------------------------------------------

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc) -> None:
        await self._client.aclose()

    # -- public API ---------------------------------------------------------

    def generate(self, question: str, mode: ThinkMode | None = None) -> ThinkResult:
        """Synchronous entry point."""
        return asyncio.run(self.agenerate(question, mode=mode))

    async def agenerate(
        self, question: str, mode: ThinkMode | None = None
    ) -> ThinkResult:
        """Async entry point — runs the full pipeline."""
        t0 = time.perf_counter()
        total_usage = TokenUsage()

        # Determine mode
        if mode is None:
            mode, route_usage = await route(question, self.config, self._client)
            total_usage += route_usage

        # Dispatch
        if mode == ThinkMode.sot_php:
            result = await self._sot_php(question)
        elif mode == ThinkMode.php_only:
            result = await self._php_only(question)
        else:
            result = await self._direct(question)

        result.mode_used = mode
        result.token_usage += total_usage
        result.latency_ms = (time.perf_counter() - t0) * 1000
        return result

    # -- private pipelines --------------------------------------------------

    async def _sot_php(self, question: str) -> ThinkResult:
        sot = SoT(self._client, self.config)
        answer_v1, points, sot_usage = await sot.run(question)

        if not answer_v1:
            # SoT parsing failed — fall back to direct
            return await self._direct(question)

        php = PHP(self._client, self.config)
        final, _intermediates, iters, converged, php_usage = await php.refine(
            question, initial_answer=answer_v1
        )

        usage = TokenUsage()
        usage += sot_usage
        usage += php_usage
        return ThinkResult(
            final_answer=final,
            mode_used=ThinkMode.sot_php,
            skeleton_points=points,
            iterations_count=iters,
            converged=converged,
            token_usage=usage,
        )

    async def _php_only(self, question: str) -> ThinkResult:
        php = PHP(self._client, self.config)
        final, _intermediates, iters, converged, usage = await php.refine(question)
        return ThinkResult(
            final_answer=final,
            mode_used=ThinkMode.php_only,
            iterations_count=iters,
            converged=converged,
            token_usage=usage,
        )

    async def _direct(self, question: str) -> ThinkResult:
        resp = await self._client.chat([{"role": "user", "content": question}])
        return ThinkResult(
            final_answer=resp.content,
            mode_used=ThinkMode.direct,
            token_usage=resp.usage,
        )
