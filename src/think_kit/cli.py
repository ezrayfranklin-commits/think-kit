"""CLI entry point: think-kit ask 'question'."""

from __future__ import annotations

import os
import sys


def main() -> None:
    try:
        import click
    except ImportError:
        print("CLI requires click. Install with: pip install think-kit[cli]", file=sys.stderr)
        sys.exit(1)

    @click.command()
    @click.argument("question")
    @click.option("--api-base", default=None, help="API base URL")
    @click.option("--api-key", default=None, help="API key (or set THINK_KIT_API_KEY)")
    @click.option("--model", default=None, help="Model name")
    @click.option(
        "--mode",
        type=click.Choice(["sot_php", "php_only", "direct"]),
        default=None,
        help="Force a specific mode",
    )
    @click.option("--json-output", is_flag=True, help="Output raw JSON")
    def cli(
        question: str,
        api_base: str | None,
        api_key: str | None,
        model: str | None,
        mode: str | None,
        json_output: bool,
    ) -> None:
        """Ask a question using SoT + PHP enhanced generation."""
        from think_kit.core import ThinkKit
        from think_kit.models import ThinkMode

        kwargs: dict = {}
        kwargs["api_base"] = api_base or os.getenv(
            "THINK_KIT_API_BASE", "https://api.openai.com/v1"
        )
        kwargs["api_key"] = api_key or os.getenv("THINK_KIT_API_KEY", "")
        kwargs["model"] = model or os.getenv("THINK_KIT_MODEL", "gpt-4.1-mini")

        tk = ThinkKit(**kwargs)

        think_mode = ThinkMode(mode) if mode else None
        result = tk.generate(question, mode=think_mode)

        if json_output:
            click.echo(result.model_dump_json(indent=2))
        else:
            click.echo(result.final_answer)
            click.echo()
            click.echo(
                f"[mode={result.mode_used.value}  "
                f"iters={result.iterations_count}  "
                f"converged={result.converged}  "
                f"{result.latency_ms:.0f}ms  "
                f"tokens={result.token_usage.total_tokens}]"
            )

    cli()


if __name__ == "__main__":
    main()
