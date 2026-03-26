"""Tests for models.py."""

from think_kit.models import (
    SkeletonPoint,
    ThinkKitConfig,
    ThinkMode,
    ThinkResult,
    TokenUsage,
)


def test_think_mode_values():
    assert ThinkMode.sot_php == "sot_php"
    assert ThinkMode.php_only == "php_only"
    assert ThinkMode.direct == "direct"


def test_config_defaults():
    cfg = ThinkKitConfig()
    assert cfg.api_base == "https://api.openai.com/v1"
    assert cfg.max_skeleton_points == 10
    assert cfg.max_php_rounds == 3
    assert cfg.php_similarity_threshold == 0.85
    assert cfg.parallel_max_concurrency == 8
    assert cfg.auto_route is True
    assert cfg.default_mode == ThinkMode.sot_php


def test_config_custom():
    cfg = ThinkKitConfig(
        api_base="http://localhost:8000/v1",
        model="my-model",
        max_php_rounds=5,
    )
    assert cfg.api_base == "http://localhost:8000/v1"
    assert cfg.model == "my-model"
    assert cfg.max_php_rounds == 5


def test_token_usage_iadd():
    a = TokenUsage(prompt_tokens=10, completion_tokens=5, total_tokens=15, api_calls=1)
    b = TokenUsage(prompt_tokens=20, completion_tokens=10, total_tokens=30, api_calls=2)
    a += b
    assert a.prompt_tokens == 30
    assert a.completion_tokens == 15
    assert a.total_tokens == 45
    assert a.api_calls == 3


def test_skeleton_point():
    p = SkeletonPoint(index=1, title="Hello")
    assert p.expanded_text == ""
    p.expanded_text = "World"
    assert p.expanded_text == "World"


def test_think_result_defaults():
    r = ThinkResult(final_answer="ok", mode_used=ThinkMode.direct)
    assert r.skeleton_points == []
    assert r.iterations_count == 1
    assert r.converged is True
    assert r.latency_ms == 0.0
    assert r.token_usage.api_calls == 0
