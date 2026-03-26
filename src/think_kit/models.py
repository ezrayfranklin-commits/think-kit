"""think-kit data models."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class ThinkMode(str, Enum):
    """Routing mode for a question."""

    sot_php = "sot_php"
    php_only = "php_only"
    direct = "direct"


class ThinkKitConfig(BaseModel):
    """SDK configuration."""

    api_base: str = "https://api.openai.com/v1"
    api_key: str = ""
    model: str = "gpt-4.1-mini"
    temperature: float = 0.7
    max_skeleton_points: int = Field(default=10, ge=1, le=20)
    max_php_rounds: int = Field(default=3, ge=1, le=10)
    php_similarity_threshold: float = Field(default=0.85, ge=0.0, le=1.0)
    parallel_max_concurrency: int = Field(default=8, ge=1, le=32)
    auto_route: bool = True
    default_mode: ThinkMode = ThinkMode.sot_php


class PromptOverrides(BaseModel):
    """Allow users to replace any built-in prompt template."""

    skeleton_system: str | None = None
    skeleton_user: str | None = None
    expansion_system: str | None = None
    expansion_user: str | None = None
    php_system: str | None = None
    php_user_with_hint: str | None = None
    router_prompt: str | None = None


class TokenUsage(BaseModel):
    """Accumulated API call statistics."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    api_calls: int = 0

    def __iadd__(self, other: TokenUsage) -> TokenUsage:
        self.prompt_tokens += other.prompt_tokens
        self.completion_tokens += other.completion_tokens
        self.total_tokens += other.total_tokens
        self.api_calls += other.api_calls
        return self


class SkeletonPoint(BaseModel):
    """A single skeleton point produced by SoT."""

    index: int
    title: str
    expanded_text: str = ""


class ThinkResult(BaseModel):
    """Final output returned to the caller."""

    final_answer: str
    mode_used: ThinkMode
    skeleton_points: list[SkeletonPoint] = Field(default_factory=list)
    iterations_count: int = 1
    converged: bool = True
    latency_ms: float = 0.0
    token_usage: TokenUsage = Field(default_factory=TokenUsage)
