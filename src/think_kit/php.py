"""Progressive-Hint Prompting: iterative self-refinement loop."""

from __future__ import annotations

from think_kit.client import LLMClient
from think_kit.models import ThinkKitConfig, TokenUsage
from think_kit.prompts import PHP_SYSTEM, PHP_USER_FIRST, PHP_USER_WITH_HINT
from think_kit.similarity import answers_converged


class PHP:
    """Progressive-Hint Prompting pipeline."""

    def __init__(self, client: LLMClient, config: ThinkKitConfig) -> None:
        self.client = client
        self.config = config

    async def refine(
        self,
        question: str,
        initial_answer: str | None = None,
    ) -> tuple[str, list[str], int, bool, TokenUsage]:
        """Run the PHP refinement loop.

        Args:
            question: The user's question.
            initial_answer: Optional seed answer (e.g. from SoT). If provided,
                it is used as v1 and the first PHP call produces v2.

        Returns:
            (final_answer, intermediates, iterations, converged, total_usage)
        """
        total = TokenUsage()
        intermediates: list[str] = []

        if initial_answer is not None:
            previous = initial_answer
            intermediates.append(previous)
        else:
            # Generate v1 from scratch
            resp = await self.client.chat([
                {"role": "system", "content": PHP_SYSTEM},
                {"role": "user", "content": PHP_USER_FIRST.format(question=question)},
            ])
            total += resp.usage
            previous = resp.content.strip()
            intermediates.append(previous)

        converged = False
        iterations = 1

        for _ in range(self.config.max_php_rounds):
            user_content = PHP_USER_WITH_HINT.format(
                question=question,
                previous_answer=previous,
            )
            resp = await self.client.chat([
                {"role": "system", "content": PHP_SYSTEM},
                {"role": "user", "content": user_content},
            ])
            total += resp.usage
            current = resp.content.strip()
            intermediates.append(current)
            iterations += 1

            if answers_converged(previous, current, self.config.php_similarity_threshold):
                converged = True
                previous = current
                break

            previous = current

        return previous, intermediates, iterations, converged, total
