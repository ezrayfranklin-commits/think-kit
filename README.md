<p align="center">
  <h1 align="center">think-kit</h1>
  <p align="center">
    <strong>Skeleton-of-Thought + Progressive-Hint Prompting SDK</strong><br>
    Parallel skeleton expansion meets iterative self-refinement — for any OpenAI-compatible LLM.
  </p>
  <p align="center">
    <a href="#installation">Installation</a> &bull;
    <a href="#quickstart">Quickstart</a> &bull;
    <a href="#how-it-works">How It Works</a> &bull;
    <a href="#cli">CLI</a> &bull;
    <a href="#api-reference">API Reference</a> &bull;
    <a href="#configuration">Configuration</a> &bull;
    <a href="#contributing">Contributing</a>
  </p>
</p>

---

## What is think-kit?

**think-kit** is a lightweight Python SDK that combines two powerful prompting techniques to produce higher-quality, well-structured LLM responses:

| Technique | Paper | What it does |
|-----------|-------|-------------|
| **Skeleton-of-Thought (SoT)** | [Ning et al., 2023](https://arxiv.org/abs/2307.15337) | Generates a skeleton outline, then expands each point **in parallel** — reducing latency while maintaining structure. |
| **Progressive-Hint Prompting (PHP)** | [Zheng et al., 2023](https://arxiv.org/abs/2304.09797) | Iteratively refines an answer using the previous attempt as a hint, converging toward a more accurate result. |

The two techniques are combined into a **SoT → PHP pipeline**: first generate a structured draft via parallel skeleton expansion, then polish it through self-refinement until convergence.

### Key Features

- **Three generation modes** — `sot_php`, `php_only`, `direct` — automatically selected by a built-in router
- **Parallel skeleton expansion** — all outline points are expanded concurrently via async HTTP
- **Convergence detection** — PHP stops early when consecutive answers are similar enough (no embedding model needed)
- **Provider agnostic** — works with any OpenAI-compatible API (OpenAI, Anthropic via proxy, Ollama, vLLM, etc.)
- **Zero dependencies beyond httpx + pydantic** — no heavy ML frameworks required
- **Fully async with sync wrapper** — use `await tk.agenerate()` or `tk.generate()`
- **58 tests, 100% offline** — all tests use mocked HTTP via [respx](https://github.com/lundberg/respx)

## Installation

```bash
pip install think-kit
```

With CLI support:

```bash
pip install think-kit[cli]
```

For development:

```bash
git clone https://github.com/anthropics/think-kit.git
cd think-kit
pip install -e ".[cli,dev]"
```

> Requires **Python 3.11+**.

## Quickstart

### Python SDK

```python
from think_kit import ThinkKit

tk = ThinkKit(
    api_base="https://api.openai.com/v1",
    api_key="sk-...",
    model="gpt-4.1-mini",
)

result = tk.generate("What are the benefits of remote work?")

print(result.final_answer)
print(f"Mode: {result.mode_used.value}")
print(f"Iterations: {result.iterations_count}")
print(f"Converged: {result.converged}")
print(f"Tokens: {result.token_usage.total_tokens}")
```

### Async usage

```python
import asyncio
from think_kit import ThinkKit

async def main():
    async with ThinkKit(api_key="sk-...", model="gpt-4.1-mini") as tk:
        result = await tk.agenerate("Explain quantum computing")
        print(result.final_answer)

asyncio.run(main())
```

### Force a specific mode

```python
from think_kit import ThinkKit, ThinkMode

tk = ThinkKit(api_key="sk-...")

# Skip SoT, only use progressive refinement
result = tk.generate("Solve x^2 - 5x + 6 = 0", mode=ThinkMode.php_only)

# Skip everything, single LLM call
result = tk.generate("What is the capital of France?", mode=ThinkMode.direct)
```

## How It Works

```
                          ┌─────────────┐
                 Question │   Router    │
                ─────────►│ (regex+LLM) │
                          └──────┬──────┘
                                 │
              ┌──────────────────┼──────────────────┐
              ▼                  ▼                   ▼
        ┌──────────┐      ┌──────────┐        ┌──────────┐
        │ sot_php  │      │ php_only │        │  direct  │
        └────┬─────┘      └────┬─────┘        └────┬─────┘
             │                  │                    │
     ┌───────▼────────┐        │                    │
     │  SoT: Skeleton │        │              Single LLM call
     │  Generation    │        │                    │
     └───────┬────────┘        │                    │
             │                  │                    │
     ┌───────▼────────┐        │                    │
     │  SoT: Parallel │        │                    │
     │  Expansion     │        │                    │
     └───────┬────────┘        │                    │
             │                  │                    │
     ┌───────▼────────┐  ┌─────▼──────┐             │
     │  SoT: Merge    │  │            │             │
     └───────┬────────┘  │    PHP     │             │
             │           │  Iterative │             │
     ┌───────▼────────┐  │ Refinement │             │
     │   PHP Refine   │  │    Loop    │             │
     │   (on draft)   │  │            │             │
     └───────┬────────┘  └─────┬──────┘             │
             │                  │                    │
             └──────────────────┴────────────────────┘
                                │
                          ┌─────▼─────┐
                          │ThinkResult│
                          └───────────┘
```

### Router

The router determines which pipeline to use:

1. **Regex pass** — fast pattern matching for math/code keywords (`php_only`) or simple factual questions (`direct`)
2. **LLM pass** — if regex is uncertain, a lightweight LLM call classifies the question into A/B/C categories

### Skeleton-of-Thought (SoT)

1. **Generate skeleton** — ask the LLM for a numbered outline (3–10 points)
2. **Parallel expansion** — expand each point concurrently (controlled by a semaphore)
3. **Merge** — combine expanded points into a coherent draft

### Progressive-Hint Prompting (PHP)

1. Take the current answer (from SoT or from scratch)
2. Feed it back as a "hint" and ask the LLM to improve
3. Repeat until answers **converge** (measured by word-overlap + sentence-Jaccard similarity) or max rounds reached

## CLI

```bash
# Basic usage (auto-routes the question)
think-kit "What are the pros and cons of microservices?"

# Force a mode
think-kit --mode direct "What is 2+2?"
think-kit --mode php_only "Solve the traveling salesman problem for 5 cities"

# JSON output with full metadata
think-kit --json-output "Explain neural networks"

# Custom API endpoint
think-kit --api-base https://your-proxy.com/v1 --api-key sk-... --model claude-sonnet-4-6 "Your question"
```

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `THINK_KIT_API_BASE` | `https://api.openai.com/v1` | Base URL for the chat completions API |
| `THINK_KIT_API_KEY` | (empty) | API key |
| `THINK_KIT_MODEL` | `gpt-4.1-mini` | Model name |

## API Reference

### `ThinkKit`

The main entry point.

```python
ThinkKit(
    api_base="https://api.openai.com/v1",
    api_key="sk-...",
    model="gpt-4.1-mini",
    # or pass a ThinkKitConfig object:
    config=ThinkKitConfig(...)
)
```

| Method | Description |
|--------|-------------|
| `generate(question, mode=None)` | Synchronous generation. Returns `ThinkResult`. |
| `agenerate(question, mode=None)` | Async generation. Returns `ThinkResult`. |

### `ThinkResult`

| Field | Type | Description |
|-------|------|-------------|
| `final_answer` | `str` | The final generated answer |
| `mode_used` | `ThinkMode` | Which pipeline was used |
| `skeleton_points` | `list[SkeletonPoint]` | Skeleton outline (SoT modes only) |
| `iterations_count` | `int` | Number of PHP iterations |
| `converged` | `bool` | Whether PHP converged before max rounds |
| `latency_ms` | `float` | End-to-end latency in milliseconds |
| `token_usage` | `TokenUsage` | Aggregated token counts and API calls |

### `ThinkMode`

| Value | Pipeline | Best for |
|-------|----------|----------|
| `sot_php` | Skeleton-of-Thought + PHP | Open-ended, structured questions |
| `php_only` | PHP only | Math, code, step-by-step reasoning |
| `direct` | Single LLM call | Simple factual lookups |

## Configuration

All options can be set via `ThinkKitConfig`:

```python
from think_kit import ThinkKit, ThinkKitConfig, ThinkMode

config = ThinkKitConfig(
    api_base="https://api.openai.com/v1",
    api_key="sk-...",
    model="gpt-4.1-mini",
    temperature=0.7,                  # LLM temperature
    max_skeleton_points=10,           # Max outline points for SoT (1–20)
    max_php_rounds=3,                 # Max PHP refinement iterations (1–10)
    php_similarity_threshold=0.85,    # Convergence threshold (0.0–1.0)
    parallel_max_concurrency=8,       # Max concurrent expansion calls (1–32)
    auto_route=True,                  # Enable automatic question routing
    default_mode=ThinkMode.sot_php,   # Fallback mode when auto_route=False
)

tk = ThinkKit(config=config)
```

## Project Structure

```
think-kit/
├── src/think_kit/
│   ├── __init__.py       # Public API exports
│   ├── cli.py            # CLI entry point (click)
│   ├── client.py         # Async HTTP client for OpenAI-compatible APIs
│   ├── core.py           # ThinkKit orchestrator
│   ├── models.py         # Pydantic data models
│   ├── php.py            # Progressive-Hint Prompting engine
│   ├── prompts.py        # Prompt templates (SoT, PHP, Router)
│   ├── router.py         # Question routing (regex + LLM)
│   ├── similarity.py     # Text similarity for convergence detection
│   └── sot.py            # Skeleton-of-Thought engine
├── tests/
│   ├── test_client.py
│   ├── test_core.py
│   ├── test_models.py
│   ├── test_php.py
│   ├── test_prompts.py
│   ├── test_router.py
│   ├── test_similarity.py
│   └── test_sot.py
├── pyproject.toml
├── LICENSE
└── README.md
```

## Development

```bash
# Install dev dependencies
pip install -e ".[cli,dev]"

# Run tests
pytest tests/ -v

# Lint
ruff check src/ tests/
ruff format src/ tests/
```

## References

- **Skeleton-of-Thought** — Ning et al., "Skeleton-of-Thought: Large Language Models Can Do Parallel Decoding" (NeurIPS 2023). [arXiv:2307.15337](https://arxiv.org/abs/2307.15337)
- **Progressive-Hint Prompting** — Zheng et al., "Progressive-Hint Prompting Improves Reasoning in Large Language Models" (2023). [arXiv:2304.09797](https://arxiv.org/abs/2304.09797)

## License

[MIT](LICENSE)
