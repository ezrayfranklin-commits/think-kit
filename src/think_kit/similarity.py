"""Text similarity utilities for PHP convergence detection.

Pure text-based — no embedding models needed.
"""

from __future__ import annotations

import re


def _normalize(text: str) -> str:
    """Lower-case, strip punctuation, collapse whitespace."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _sentence_split(text: str) -> list[str]:
    """Split on sentence-ending punctuation or newlines."""
    parts = re.split(r"[.!?。！？\n]+", text)
    return [s.strip() for s in parts if s.strip()]


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    if not union:
        return 1.0
    return len(a & b) / len(union)


def _word_overlap(a: str, b: str) -> float:
    """Word-level overlap ratio (harmonic mean of precision & recall)."""
    words_a = set(a.split())
    words_b = set(b.split())
    if not words_a or not words_b:
        return 1.0 if words_a == words_b else 0.0
    common = words_a & words_b
    precision = len(common) / len(words_a)
    recall = len(common) / len(words_b)
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def answer_similarity(a: str, b: str) -> float:
    """Compute similarity between two answers (0.0–1.0).

    Uses max of:
      - Sentence-set Jaccard similarity
      - Word-level overlap (F1)
    """
    na, nb = _normalize(a), _normalize(b)
    if na == nb:
        return 1.0

    # Sentence-level Jaccard
    sents_a = set(_sentence_split(na))
    sents_b = set(_sentence_split(nb))
    sent_sim = _jaccard(sents_a, sents_b)

    # Word-level overlap
    word_sim = _word_overlap(na, nb)

    return max(sent_sim, word_sim)


def answers_converged(a: str, b: str, threshold: float = 0.85) -> bool:
    """Return True if two answers are similar enough to stop PHP iteration."""
    return answer_similarity(a, b) >= threshold
