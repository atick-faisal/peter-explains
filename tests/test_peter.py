import json
import os
import stat
from typing import TYPE_CHECKING

import pytest
from click.testing import CliRunner

from peter_explains import __version__
from peter_explains.api_key import OpenRouterApiKey
from peter_explains.main import peter
from peter_explains.utils import redact_secrets

from .conftest import FAKE_API_KEY, FAKE_GOOGLE_AUTH_KEY, FAKE_GOOGLE_KEY

if TYPE_CHECKING:
    from click import BaseCommand

    peter: BaseCommand

runner = CliRunner()


@pytest.fixture
def set_api_key():
    """Store an API key so the explanation path can run."""
    runner.invoke(peter, ["--api", FAKE_API_KEY])


def test_version_option():
    """Test the --version option."""
    ret = runner.invoke(peter, ["--version"])
    assert ret.exit_code == 0
    assert __version__ in ret.output


def test_peter_help_option():
    """Test the --help option."""
    ret = runner.invoke(peter, ["--help"])
    assert ret.exit_code == 0
    assert "how to use" in ret.output.lower()


def test_api_key_option():
    """An OpenRouter key can be stored and read back."""
    ret = runner.invoke(peter, ["--api", FAKE_API_KEY])
    assert ret.exit_code == 0
    assert "there ya go" in ret.output.lower()
    assert OpenRouterApiKey().get() == FAKE_API_KEY


@pytest.mark.parametrize(
    "api_key", [FAKE_API_KEY, FAKE_GOOGLE_KEY, FAKE_GOOGLE_AUTH_KEY]
)
def test_api_key_is_redacted(api_key):
    """No key format may leak through error output."""
    assert redact_secrets(f"bad key {api_key}!") == "bad key <redacted>!"


@pytest.mark.skipif(os.name != "posix", reason="POSIX permission bits only")
def test_api_key_file_is_not_world_readable(set_api_key):
    """The stored key must not be readable by group or other."""
    mode = os.stat(OpenRouterApiKey.get_api_key_file_path()).st_mode
    assert stat.S_IMODE(mode) & 0o077 == 0


@pytest.mark.parametrize(
    "api_key",
    [
        "sk-or-v1-short",
        "sk-or-v1-" + "x" * 200,
        FAKE_GOOGLE_KEY,
        FAKE_GOOGLE_AUTH_KEY,
    ],
)
def test_api_key_rejects_implausible_key(api_key):
    """Keys of an implausible length, or from another provider, are refused."""
    ret = runner.invoke(peter, ["--api", api_key])
    assert ret.exit_code == 1
    assert "valid key" in ret.output.lower()
    assert not os.path.exists(OpenRouterApiKey.get_api_key_file_path())


def test_delete_api_key_option(set_api_key):
    """Test deleting the API key."""
    ret = runner.invoke(peter, ["--delete-api"])
    assert ret.exit_code == 0
    assert "deleted" in ret.output.lower()
    assert not os.path.exists(OpenRouterApiKey.get_api_key_file_path())


def test_delete_api_key_without_stored_key():
    """Deleting a key that was never set must not blow up."""
    ret = runner.invoke(peter, ["--delete-api"])
    assert ret.exit_code == 0


def test_peter_command(set_api_key, fake_genai):
    """Test running 'peter' with a simple command."""
    ret = runner.invoke(peter, ["ls"])
    assert ret.exit_code == 0
    assert all(
        keyword in ret.output.lower()
        for keyword in ["command", "purpose", "syntax", "options", "examples"]
    )
    assert len(fake_genai.calls) == 1


def test_peter_command_with_option(set_api_key, fake_genai):
    """Test running 'peter' with an argument that includes options."""
    ret = runner.invoke(peter, ["ls -la"])
    assert ret.exit_code == 0
    assert all(
        keyword in ret.output.lower() for keyword in ["command", "purpose", "breakdown"]
    )
    assert len(fake_genai.calls) == 1


def test_command_without_api_key_is_rejected(fake_genai):
    """Explaining a command with no stored key must not reach the API."""
    ret = runner.invoke(peter, ["ls"])
    assert ret.exit_code == 1
    assert "openrouter.ai/keys" in ret.output.lower()
    assert fake_genai.calls == []


@pytest.mark.parametrize("google_key", [FAKE_GOOGLE_KEY, FAKE_GOOGLE_AUTH_KEY])
def test_stored_google_key_is_treated_as_no_key(google_key, fake_genai):
    """A key left over from the Gemini versions is never used, only replaced."""
    with open(OpenRouterApiKey.get_api_key_file_path(), "w", encoding="utf-8") as file:
        json.dump({"api_key": google_key}, file)

    ret = runner.invoke(peter, ["ls"])
    assert ret.exit_code == 1
    assert "openrouter.ai/keys" in ret.output.lower()
    assert google_key not in ret.output
    assert fake_genai.calls == []

    runner.invoke(peter, ["--api", FAKE_API_KEY])
    assert OpenRouterApiKey().get() == FAKE_API_KEY


def test_result_caching(set_api_key, fake_genai):
    """A repeated command is served from cache instead of the API."""
    ret = runner.invoke(peter, ["--delete-cache"])
    assert ret.exit_code == 0
    assert "a fresh new start" in ret.output.lower()

    first = runner.invoke(peter, ["grep"])
    assert first.exit_code == 0
    assert len(fake_genai.calls) == 1

    second = runner.invoke(peter, ["grep"])
    assert second.exit_code == 0
    assert len(fake_genai.calls) == 1  # served from cache, no second API call
    assert second.output == first.output
