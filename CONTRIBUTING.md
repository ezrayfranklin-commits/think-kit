# Contributing to think-kit

Thank you for your interest in contributing!

## Getting Started

1. Fork and clone the repository
2. Install development dependencies:

```bash
pip install -e ".[cli,dev]"
```

3. Run the test suite to make sure everything works:

```bash
pytest tests/ -v
```

## Development Workflow

1. Create a branch for your change
2. Make your changes
3. Add or update tests as needed
4. Run linting and tests:

```bash
ruff check src/ tests/
ruff format src/ tests/
pytest tests/ -v
```

5. Submit a pull request

## Code Style

- This project uses [ruff](https://github.com/astral-sh/ruff) for linting and formatting
- Target Python version: 3.11+
- Line length: 99 characters
- All public functions should have docstrings

## Testing

- All tests are offline — HTTP calls are mocked using [respx](https://github.com/lundberg/respx)
- Tests use `pytest-asyncio` with `asyncio_mode = "auto"`
- Aim for full coverage of new code

## Reporting Issues

- Use GitHub Issues to report bugs or request features
- Include reproduction steps, expected behavior, and actual behavior
