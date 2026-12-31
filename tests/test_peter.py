import json
import os
import stat
from typing import TYPE_CHECKING

import pytest
from click.testing import CliRunner

from peter_explains import __models__, __version__
from peter_explains.api_key import OpenRouterApiKey
from peter_explains.main import peter
from peter_explains.schema import CommandExplanation, CommandExplanationWithArguments
from peter_explains.utils import redact_secrets

from .conftest import (
    FAKE_API_KEY,
    FAKE_GOOGLE_AUTH_KEY,
    FAKE_GOOGLE_KEY,
    WITHOUT_ARGUMENTS_RESPONSE,
    completion_body,
)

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
    assert "PETER_MODEL" in ret.output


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


def test_peter_command(set_api_key, fake_openrouter):
    """Test running 'peter' with a simple command."""
    ret = runner.invoke(peter, ["ls"])
    assert ret.exit_code == 0
    assert all(
        keyword in ret.output.lower()
        for keyword in ["command", "purpose", "syntax", "options", "examples"]
    )
    assert len(fake_openrouter.calls) == 1


def test_peter_command_with_option(set_api_key, fake_openrouter):
    """Test running 'peter' with an argument that includes options."""
    ret = runner.invoke(peter, ["ls -la"])
    assert ret.exit_code == 0
    assert all(
        keyword in ret.output.lower() for keyword in ["command", "purpose", "breakdown"]
    )
    assert len(fake_openrouter.calls) == 1


def test_command_without_api_key_is_rejected(fake_openrouter):
    """Explaining a command with no stored key must not reach the API."""
    ret = runner.invoke(peter, ["ls"])
    assert ret.exit_code == 1
    assert "openrouter.ai/keys" in ret.output.lower()
    assert fake_openrouter.calls == []


@pytest.mark.parametrize("google_key", [FAKE_GOOGLE_KEY, FAKE_GOOGLE_AUTH_KEY])
def test_stored_google_key_is_treated_as_no_key(google_key, fake_openrouter):
    """A key left over from the Gemini versions is never used, only replaced."""
    with open(OpenRouterApiKey.get_api_key_file_path(), "w", encoding="utf-8") as file:
        json.dump({"api_key": google_key}, file)

    ret = runner.invoke(peter, ["ls"])
    assert ret.exit_code == 1
    assert "openrouter.ai/keys" in ret.output.lower()
    assert google_key not in ret.output
    assert fake_openrouter.calls == []

    runner.invoke(peter, ["--api", FAKE_API_KEY])
    assert OpenRouterApiKey().get() == FAKE_API_KEY


def test_result_caching(set_api_key, fake_openrouter):
    """A repeated command is served from cache instead of the API."""
    ret = runner.invoke(peter, ["--delete-cache"])
    assert ret.exit_code == 0
    assert "a fresh new start" in ret.output.lower()

    first = runner.invoke(peter, ["grep"])
    assert first.exit_code == 0
    assert len(fake_openrouter.calls) == 1

    second = runner.invoke(peter, ["grep"])
    assert second.exit_code == 0
    assert len(fake_openrouter.calls) == 1  # served from cache, no second API call
    assert second.output == first.output


@pytest.mark.parametrize(
    ("command", "explanation_type"),
    [("ls", CommandExplanation), ("ls -la", CommandExplanationWithArguments)],
)
def test_openrouter_request(set_api_key, fake_openrouter, command, explanation_type):
    """One request carries the key, the fallback models and the reply schema."""
    runner.invoke(peter, [command])

    assert fake_openrouter.options == {
        "base_url": "https://openrouter.ai/api/v1",
        "api_key": FAKE_API_KEY,
        "max_retries": 0,
    }
    [call] = fake_openrouter.calls
    assert call["model"] == "particle-ai/particle-1:free"
    assert call["extra_body"] == {
        "models": ["nvidia/nemotron-3.5-super-vl:free", "openrouter/free"],
        "reasoning": {"enabled": False},
    }
    assert call["response_format"] == explanation_type.RESPONSE_FORMAT
    # The prompt must describe every key that the parser requires.
    prompt_schema = call["messages"][0]["content"].split("**Schema of the Output:**")[1]
    prompt_schema = prompt_schema.split("**Example Output")[0]
    schema = explanation_type.RESPONSE_FORMAT["json_schema"]["schema"]
    assert all(f'"{key}"' in prompt_schema for key in schema["required"])
    assert fake_openrouter.closed == 1


def test_chosen_model_replaces_the_default_list(
    set_api_key, fake_openrouter, monkeypatch
):
    """PETER_MODEL is the only model asked, with no fallback and its own reasoning."""
    monkeypatch.setenv("PETER_MODEL", " some-lab/paid-model ")
    runner.invoke(peter, ["ls"])

    [call] = fake_openrouter.calls
    assert call["model"] == "some-lab/paid-model"
    assert call["extra_body"] is None


def test_blank_chosen_model_keeps_the_default_list(
    set_api_key, fake_openrouter, monkeypatch
):
    """An empty PETER_MODEL counts as unset, not as a model with no name."""
    monkeypatch.setenv("PETER_MODEL", " ")
    runner.invoke(peter, ["ls"])

    [call] = fake_openrouter.calls
    assert (call["model"], *call["extra_body"]["models"]) == __models__


UPSTREAM_ERROR = {"code": 502, "message": "Provider disconnected"}


@pytest.mark.parametrize(
    ("reply_body", "expected"),
    [
        ({"id": "gen-1", "error": UPSTREAM_ERROR}, "Provider disconnected"),
        (
            # A complete explanation, so only the error can cause the failure.
            {
                "choices": [
                    {
                        **completion_body(WITHOUT_ARGUMENTS_RESPONSE)["choices"][0],
                        "finish_reason": "error",
                        "error": UPSTREAM_ERROR,
                    }
                ]
            },
            "Provider disconnected",
        ),
        (completion_body(None), "empty reply"),
        ({"choices": []}, "empty reply"),
    ],
    ids=["top-level error", "error on the choice", "no content", "no choices"],
)
def test_failed_reply_is_shown_and_not_cached(
    set_api_key, fake_openrouter, reply_body, expected
):
    """A failure inside a 200 reply is reported, and the next run asks again."""
    fake_openrouter.reply_body = reply_body
    failed = runner.invoke(peter, ["ls"])
    assert expected in failed.output
    assert "purpose" not in failed.output.lower()
    assert fake_openrouter.closed == 1

    fake_openrouter.reply_body = None
    retried = runner.invoke(peter, ["ls"])
    assert "purpose" in retried.output.lower()
    assert len(fake_openrouter.calls) == 2


@pytest.mark.parametrize("arrives_as", ["http status", "top-level", "on the choice"])
@pytest.mark.parametrize(
    ("code", "hint"),
    [
        (401, "https://openrouter.ai/keys"),
        (402, "https://openrouter.ai/credits"),
        (429, "midnight UTC"),
    ],
)
def test_fixable_error_shows_a_hint(
    set_api_key, fake_openrouter, code, hint, arrives_as
):
    """The user is told how to fix a key, credit or limit problem, however it arrives."""
    error = {"code": code, "message": "Upstream says no"}
    if arrives_as == "on the choice":
        fake_openrouter.reply_body = {"choices": [{"index": 0, "error": error}]}
    else:
        fake_openrouter.reply_body = {"error": error}
    if arrives_as == "http status":
        fake_openrouter.http_status = code

    ret = runner.invoke(peter, ["ls"])
    assert hint in ret.output
    assert "Upstream says no" in ret.output  # the details are still shown
