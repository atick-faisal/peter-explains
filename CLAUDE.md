# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

`peter-explains` is a CLI tool that translates Linux commands into humorous explanations using AI models served by OpenRouter, styled after Peter Griffin from Family Guy. The tool accepts commands, queries the OpenRouter API, and returns entertaining yet educational explanations with caching for performance.

## Build System & Development Commands

This project uses **uv** as the package manager. Always use `uv` commands instead of `pip`.

### Setup
```bash
uv sync --all-extras --dev  # Install all dependencies including dev dependencies
```

### Testing
```bash
# Run all tests across all Python versions (3.10, 3.11, 3.12)
uv tool run hatch test --parallel --all --retries 2

# Run tests with pytest directly
uv tool run pytest

# The default suite stubs OpenRouter and needs no API key. Live tests do:
OPENROUTER_API_KEY=<YOUR_API_KEY> uv run pytest -m live
```

### Linting
```bash
uv tool run ruff check
```

### Building
```bash
# Version the package
uv tool run hatch version rc

# Build distribution
uv tool run hatch build
```

### Running Locally
```bash
# After installing with: pip install -e .
peter <command>                    # Explain a command
peter --api <API_KEY>              # Set API key
peter --delete-api                 # Delete stored API key
peter --delete-cache               # Clear explanation cache
```

## Architecture

### Core Components

**Entry Point (`main.py:peter()`)**
- CLI entry point using Click
- Handles API key management, cache operations, and help display
- Dispatches to async `main()` for command explanations

**AI Integration (`peter_ai.py:PeterAi`)**
- Calls OpenRouter through the `openai` SDK
- Tries the free models in `__models__` (defined in `__init__.py`) in order; OpenRouter does the
  fallback within one request
- `PETER_MODEL` replaces that list with one chosen model and no fallback
- An error inside an HTTP 200 reply raises `OpenRouterError`, so it is never cached
- Two explanation modes:
  - Simple commands (no arguments): returns `CommandExplanation` with syntax, options, examples
  - Commands with arguments: returns `CommandExplanationWithArguments` with breakdown
- Requests structured output using each dataclass's `RESPONSE_FORMAT`

**Caching System (`cache.py:PeterCache`)**
- Uses `diskcache` library for persistent local caching
- Cache location varies by OS:
  - macOS: `~/Library/Application Support/peter-explains/cache`
  - Linux: `~/.config/peter-explains/cache`
  - Windows: `%LOCALAPPDATA%/peter-explains/cache`
- Significantly speeds up repeated command lookups

**API Key Management (`api_key.py:OpenRouterApiKey`)**
- Stores API key in JSON file (not keyring despite docstrings)
- File location varies by OS (similar structure to cache)
- Accepts only keys that start with `sk-or-v1-` and are 30-200 characters long
- Treats a stored Google key, left by older versions, as no key

**Data Models (`schema.py`)**
- `CommandExplanation`: For simple commands (command, purpose, syntax, options, examples)
- `CommandExplanationWithArguments`: For complex commands (command, purpose, breakdown)
- Both use `json_repair` library to handle potentially malformed JSON from LLM

**Prompts (`prompts.py`)**
- Contains `PromptType` enum with two prompt templates
- `WITHOUT_ARGUMENTS`: Requests JSON with command structure and examples
- `WITH_ARGUMENTS`: Requests JSON with detailed breakdown of each part

### Flow

1. User invokes `peter <command>`
2. Click parses arguments, checks for flags (--api, --delete-cache, etc.)
3. If explaining command: async `main()` is called
4. Check cache first; if miss, query OpenRouter with loading animation
5. Parse JSON response into appropriate schema object
6. Pretty-print result with formatting from `format.py`
7. Save result to cache for future use

## Testing Strategy

Tests in `tests/test_peter.py` cover:
- Version and help options
- API key set/delete operations
- Command explanation (both with and without arguments)
- Cache functionality (timing-based validation)

All tests use Click's `CliRunner` for isolated CLI invocations.

## CI/CD Pipeline

**CI Pipeline (`.github/workflows/ci.yml`)**
- Lint: Runs Ruff on Ubuntu with Python 3.12
- Test: Runs full test suite on Windows across Python 3.10-3.12
- Test Release: Builds and publishes to TestPyPI

**CD Pipeline (`.github/workflows/cd.yml`)**
- Triggers on version tags (e.g., `v0.0.15`)
- Publishes to PyPI

## Version Management

Version is defined in `src/peter_explains/__init__.py` as `__version__`
The default models are also defined there as `__models__`

## Important Notes

- The project uses async/await for API calls and loading animations
- All LLM responses are parsed with `json_repair` to handle malformed JSON
- Commands are normalized with `.strip().lower()` before processing
- API key is required; tool provides helpful error messages if missing
- Cache dramatically improves performance for repeated queries

## Planning

Work here is planned before it is built.

- `docs/goal.md` is the north star: Problem, Success Criteria, Non-Goals,
  Constraints. Read it first. It is immutable — changing it is a conversation,
  not a routine edit.
- `docs/features/` holds one directory per feature, named for its slug:
  `plan.md` (whose `## Resolved` section is settled law), `tasks.md` (the
  checklist and its task IDs), `decisions.md` (ADRs), and `pitfalls.md`
  (footguns hit along the way). These are agent state, not published docs.
- `/feature-plan` starts a new feature. `/implement` builds one task from an
  existing one. `/task-plan`, `/write-adr`, `/log-pitfall` and
  `/resolve-pitfall` are on-demand. None of them run on their own — a human
  types them.
- Every commit names its task in the subject, e.g.
  `✨ feat(api): add refresh endpoint (AUTH-ROTATION-04)`. A commit that
  genuinely belongs to no task says `[no-task]` instead.
