"""Skeleton-of-Thought: generate skeleton, expand in parallel, merge."""

from __future__ import annotations

import re

from think_kit.client import LLMClient
from think_kit.models import SkeletonPoint, ThinkKitConfig, TokenUsage
from think_kit.prompts import (
    EXPANSION_SYSTEM,
    EXPANSION_USER,
    SKELETON_SYSTEM,
    SKELETON_USER,
)

_POINT_RE = re.compile(r"^(\d+)[.):\s]+(.+)$")


def parse_skeleton(text: str, max_points: int = 10) -> list[SkeletonPoint]:
    """Parse numbered skeleton lines from LLM output."""
    points: list[SkeletonPoint] = []
    for line in text.splitlines():
        line = line.strip()
        m = _POINT_RE.match(line)
        if m:
            idx = int(m.group(1))
            title = m.group(2).strip()
            points.append(SkeletonPoint(index=idx, title=title))
            if len(points) >= max_points:
                break
    return points


def _skeleton_text(points: list[SkeletonPoint]) -> str:
    """Format skeleton points as a numbered list string."""
    return "\n".join(f"{p.index}. {p.title}" for p in points)


class SoT:
    """Skeleton-of-Thought pipeline."""

    def __init__(self, client: LLMClient, config: ThinkKitConfig) -> None:
        self.client = client
        self.config = config

    async def generate_skeleton(
        self, question: str
    ) -> tuple[list[SkeletonPoint], TokenUsage]:
        """Stage 1: ask LLM for a skeleton outline."""
        messages = [
            {"role": "system", "content": SKELETON_SYSTEM},
            {"role": "user", "content": SKELETON_USER.format(question=question)},
        ]
        resp = await self.client.chat(messages)
        points = parse_skeleton(resp.content, self.config.max_skeleton_points)
        return points, resp.usage

    async def expand_skeleton(
        self, question: str, points: list[SkeletonPoint]
    ) -> tuple[list[SkeletonPoint], TokenUsage]:
        """Stage 2: expand every point in parallel."""
        skeleton = _skeleton_text(points)
        message_sets = []
        for p in points:
            user_content = EXPANSION_USER.format(
                question=question,
                skeleton=skeleton,
                index=p.index,
                title=p.title,
            )
            message_sets.append([
                {"role": "system", "content": EXPANSION_SYSTEM},
                {"role": "user", "content": user_content},
            ])

        responses = await self.client.chat_batch(message_sets)

        total_usage = TokenUsage()
        expanded: list[SkeletonPoint] = []
        for point, resp in zip(points, responses):
            total_usage += resp.usage
            expanded.append(
                SkeletonPoint(
                    index=point.index,
                    title=point.title,
                    expanded_text=resp.content.strip(),
                )
            )
        return expanded, total_usage

    @staticmethod
    def merge(points: list[SkeletonPoint]) -> str:
        """Stage 3: combine expanded points into a full answer."""
        parts = []
        for p in points:
            text = p.expanded_text or p.title
            parts.append(f"{p.index}. {p.title}: {text}")
        return "\n\n".join(parts)

    async def run(
        self, question: str
    ) -> tuple[str, list[SkeletonPoint], TokenUsage]:
        """Full SoT pipeline: skeleton → expand → merge."""
        total = TokenUsage()

        points, usage = await self.generate_skeleton(question)
        total += usage

        if not points:
            # Fallback: if parsing failed, return raw skeleton response
            return "", [], total

        expanded, usage = await self.expand_skeleton(question, points)
        total += usage

        answer = self.merge(expanded)
        return answer, expanded, total
