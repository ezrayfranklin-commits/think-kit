"""Tests for similarity.py."""

from think_kit.similarity import answer_similarity, answers_converged


def test_identical_texts():
    assert answer_similarity("hello world", "hello world") == 1.0


def test_identical_after_normalize():
    assert answer_similarity("Hello, World!", "hello world") == 1.0


def test_completely_different():
    sim = answer_similarity("the cat sat on the mat", "quantum physics is complex")
    assert sim < 0.3


def test_similar_texts():
    a = "Remote work increases flexibility and reduces commute time."
    b = "Remote work boosts flexibility and cuts commute time."
    sim = answer_similarity(a, b)
    assert sim > 0.5


def test_converged_identical():
    assert answers_converged("same text", "same text", threshold=0.85) is True


def test_converged_different():
    assert answers_converged("apples", "quantum mechanics", threshold=0.85) is False


def test_empty_strings():
    assert answer_similarity("", "") == 1.0


def test_custom_threshold():
    a = "Remote work increases flexibility."
    b = "Remote work boosts flexibility."
    # These share many words, should have decent overlap
    assert answers_converged(a, b, threshold=0.3) is True
