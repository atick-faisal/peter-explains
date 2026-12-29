"""
Smoke tests against the real OpenRouter API.

Deselected by default (see `addopts` in pyproject.toml). Run with:

    OPENROUTER_API_KEY=<key> uv run pytest -m live

These exist to catch changes in OpenRouter's API, its free models and their
replies, which the mocked suite cannot see. They consume API quota, so CI runs
them only on a schedule or manual dispatch — never on pull requests.
"""

import os

import pytest
from click.testing import CliRunner

from peter_explains.main import peter

pytestmark = pytest.mark.live

runner = CliRunner()


@pytest.fixture
def live_api_key():
    """
    Store the real API key in the isolated config dir.

    The `live` marker keeps conftest's autouse stub out of the way, so these
    calls reach OpenRouter for real; `isolated_app_dir` still redirects the key
    file and cache into tmp_path.
    """
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        # Not a skip: the scheduled workflow would then pass without testing anything.
        pytest.fail("OPENROUTER_API_KEY is not set")

    runner.invoke(peter, ["--api", api_key])
    return api_key


def test_live_simple_command(live_api_key):
    ret = runner.invoke(peter, ["ls"])
    assert ret.exit_code == 0
    assert all(
        keyword in ret.output.lower()
        for keyword in ["command", "purpose", "syntax", "options", "examples"]
    )


def test_live_command_with_arguments(live_api_key):
    ret = runner.invoke(peter, ["ls -la"])
    assert ret.exit_code == 0
    assert all(
        keyword in ret.output.lower() for keyword in ["command", "purpose", "breakdown"]
    )
