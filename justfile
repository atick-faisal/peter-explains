default:
    @just --list --unsorted

# Run every check CI runs. THE entrypoint after implementing a feature.
verify:
    #!/usr/bin/env bash
    # Not `verify: lint test docs build`: dependencies stop at the first
    # failure, and one run should report every broken check.
    failed=()
    for check in lint test docs build; do
        echo "==> $check"
        just "$check" || failed+=("$check")
    done
    if [ ${#failed[@]} -gt 0 ]; then
        echo "FAILED: ${failed[*]}"
        exit 1
    fi
    echo "All checks passed."

# Ruff lint
lint:
    uv tool run ruff check

# Test suite on Python 3.10, 3.11 and 3.12 (OpenRouter is faked, no API key needed)
test:
    uv tool run hatch test --parallel --all

# Build the docs site (never deploys)
docs:
    uv run mkdocs build

# Build the wheel and sdist (never publishes)
build:
    uv tool run hatch build
