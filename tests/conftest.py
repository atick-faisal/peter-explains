import json
from types import SimpleNamespace
from typing import ClassVar

import httpx2
import pytest
from openai import APIStatusError
from openai.types.chat import ChatCompletion

from peter_explains import peter_ai

FAKE_API_KEY = "sk-or-v1-" + "x" * 64
FAKE_GOOGLE_KEY = "AIza" + "x" * 35
FAKE_GOOGLE_AUTH_KEY = "AQ." + "x" * 50

WITHOUT_ARGUMENTS_RESPONSE = json.dumps(
    {
        "command_name": "ls",
        "purpose": "Shows ya what's in the freakin' folder.",
        "syntax": "ls [options] <directory>",
        "options": ["-l: the long boring one", "-a: shows the sneaky hidden stuff"],
        "examples": ["ls -l", "ls /home"],
    }
)

WITH_ARGUMENTS_RESPONSE = json.dumps(
    {
        "command_name": "ls -la",
        "purpose": "Lists everything, even the stuff tryin' to hide.",
        "breakdown": ["ls: the listin' thing", "-la: long format plus hidden files"],
    }
)


def completion_body(text: str | None) -> dict:
    """The JSON body of a successful OpenRouter reply."""
    return {
        "choices": [
            {
                "index": 0,
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": text},
            }
        ]
    }


class FakeCompletions:
    async def create(self, **request) -> ChatCompletion:
        FakeOpenRouterClient.calls.append(request)
        body = FakeOpenRouterClient.reply_body
        if body is None:
            # "breakdown" appears only in the WITH_ARGUMENTS template, so the
            # canned response matches whichever prompt explain_command picked.
            has_arguments = "breakdown" in request["messages"][0]["content"]
            body = completion_body(
                WITH_ARGUMENTS_RESPONSE if has_arguments else WITHOUT_ARGUMENTS_RESPONSE
            )
        if FakeOpenRouterClient.http_status != 200:
            raise APIStatusError(
                f"Error code: {FakeOpenRouterClient.http_status} - {body}",
                response=httpx2.Response(
                    FakeOpenRouterClient.http_status,
                    request=httpx2.Request("POST", peter_ai.OPENROUTER_BASE_URL),
                ),
                body=body,
            )
        # The SDK builds replies this way too: without validation, so a body with
        # no `choices` gives None instead of raising.
        return ChatCompletion.construct(**body)


class FakeOpenRouterClient:
    """Stand-in for AsyncOpenAI that records calls instead of hitting the network."""

    # Class-level so assertions can read them without threading the instance
    # out of the code under test.
    options: ClassVar[dict] = {}
    calls: ClassVar[list[dict]] = []
    closed: ClassVar[int] = 0
    # Set by a test to replace the canned reply.
    reply_body: ClassVar[dict | None] = None
    # Set by a test to fail the request itself, as the SDK does for a 4xx or 5xx.
    http_status: ClassVar[int] = 200

    def __init__(self, **options):
        FakeOpenRouterClient.options = options
        self.chat = SimpleNamespace(completions=FakeCompletions())

    async def close(self):
        FakeOpenRouterClient.closed += 1

    @classmethod
    def reset(cls):
        cls.options = {}
        cls.calls = []
        cls.closed = 0
        cls.reply_body = None
        cls.http_status = 200


@pytest.fixture(autouse=True)
def isolated_app_dir(tmp_path, monkeypatch):
    """
    Redirect the API key file and cache into tmp_path.

    get_app_data_dir resolves from HOME on POSIX and LOCALAPPDATA on Windows,
    so patching both keeps the developer's real key and cache untouched.
    """
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))


@pytest.fixture(autouse=True)
def fake_openrouter(request, monkeypatch):
    """
    Replace the OpenRouter client so the suite needs no API key and no network.

    Tests marked `live` deliberately talk to the real API and are left alone.
    """
    FakeOpenRouterClient.reset()
    if request.node.get_closest_marker("live") is None:
        monkeypatch.setattr(peter_ai, "AsyncOpenAI", FakeOpenRouterClient)
        # The developer's own choice of model must not change what the tests see.
        monkeypatch.delenv("PETER_MODEL", raising=False)
    return FakeOpenRouterClient
