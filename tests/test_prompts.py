"""Tests for prompts.py."""

from think_kit.prompts import (
    EXPANSION_SYSTEM,
    EXPANSION_USER,
    PHP_SYSTEM,
    PHP_USER_FIRST,
    PHP_USER_WITH_HINT,
    ROUTER_PROMPT,
    SKELETON_SYSTEM,
    SKELETON_USER,
)


def test_skeleton_system_mentions_skeleton():
    assert "skeleton" in SKELETON_SYSTEM.lower()
    assert "3" in SKELETON_SYSTEM
    assert "10" in SKELETON_SYSTEM


def test_skeleton_user_has_placeholder():
    assert "{question}" in SKELETON_USER
    rendered = SKELETON_USER.format(question="test q")
    assert "test q" in rendered


def test_expansion_user_has_placeholders():
    assert "{question}" in EXPANSION_USER
    assert "{skeleton}" in EXPANSION_USER
    assert "{index}" in EXPANSION_USER
    assert "{title}" in EXPANSION_USER


def test_expansion_system_mentions_one_point():
    assert "one and only one point" in EXPANSION_SYSTEM.lower()


def test_php_user_with_hint_has_placeholders():
    assert "{question}" in PHP_USER_WITH_HINT
    assert "{previous_answer}" in PHP_USER_WITH_HINT


def test_php_user_first():
    rendered = PHP_USER_FIRST.format(question="hello")
    assert rendered == "hello"


def test_php_system_mentions_hint():
    assert "hint" in PHP_SYSTEM.lower()


def test_router_prompt_has_abc():
    assert "{question}" in ROUTER_PROMPT
    assert "A" in ROUTER_PROMPT
    assert "B" in ROUTER_PROMPT
    assert "C" in ROUTER_PROMPT
