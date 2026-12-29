import os

from openai import AsyncOpenAI
from openai.types.chat import ChatCompletion

from . import __models__
from .api_key import OpenRouterApiKey
from .prompts import PromptType
from .schema import CommandExplanation, CommandExplanationWithArguments

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class OpenRouterError(Exception):
    """
    OpenRouter answered with HTTP 200, but the reply holds no usable explanation.

    Attributes:
        status_code (int | None): The status OpenRouter reported in the reply's body, if
            any. Named as on the SDK's `APIStatusError`, so callers can treat both alike.
    """

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def _get_reply_text(completion: ChatCompletion) -> str:
    """
    Get the model's reply, raising if the request failed after it was accepted.

    OpenRouter sends the 200 status before the model answers, so a later failure is
    reported in the body: at the top level without `choices`, or on the choice next
    to partial content. The SDK raises for neither.
    https://openrouter.ai/docs/api/reference/errors-and-debugging

    Args:
        completion (ChatCompletion): The reply to check.

    Returns:
        str: The text of the reply.

    Raises:
        OpenRouterError: If the reply holds an error or no text.
    """
    choice = completion.choices[0] if completion.choices else None
    # `error` is an OpenRouter extension, so the SDK types do not declare it.
    error = getattr(completion, "error", None) or getattr(choice, "error", None)
    if error:
        raise OpenRouterError(f"OpenRouter error: {error}", error.get("code"))
    if choice is None or not choice.message.content:
        raise OpenRouterError("OpenRouter sent back an empty reply")
    return choice.message.content


class PeterAi:
    """
    This class provides methods to explain Linux commands using models served by OpenRouter.
    """

    def __init__(self):
        """
        Initialize the OpenRouter client with the stored API key.

        Returns:
        - None
        """
        self.client = AsyncOpenAI(
            base_url=OPENROUTER_BASE_URL,
            api_key=OpenRouterApiKey().get(),
            # OpenRouter already falls back between models within one request, and
            # each failed attempt counts towards the free tier's daily limit.
            max_retries=0,
        )

    async def explain_command(
        self, command: str
    ) -> CommandExplanation | CommandExplanationWithArguments:
        """
        Explain a Linux command in Peter Griffin's voice.

        Args:
            command (str): The Linux command to explain.

        Returns:
            CommandExplanation | CommandExplanationWithArguments: A breakdown of each part if
                the command has arguments, otherwise its syntax, common options and examples.

        Raises:
            OpenRouterError: If OpenRouter reports an error inside a successful reply.
        """
        if " " in command:  # Check if command includes arguments
            prompt_type = PromptType.WITH_ARGUMENTS
            explanation_type = CommandExplanationWithArguments
        else:
            prompt_type = PromptType.WITHOUT_ARGUMENTS
            explanation_type = CommandExplanation

        # A chosen model gets no fallbacks: the user should get that model or an error.
        chosen_model = os.getenv("PETER_MODEL", "").strip()
        models = (chosen_model,) if chosen_model else __models__
        first_model, *fallback_models = models
        # https://openrouter.ai/docs/guides/routing/model-fallbacks
        extra_body = {
            "models": fallback_models,
            # Reasoning took the free models past the 30-second cutoff. A chosen model
            # keeps its own setting, as some models refuse to turn reasoning off.
            "reasoning": {"enabled": False},
        }
        try:
            completion = await self.client.chat.completions.create(
                model=first_model,
                messages=[
                    {"role": "user", "content": prompt_type.format(command=command)}
                ],
                response_format=explanation_type.RESPONSE_FORMAT,
                extra_body=None if chosen_model else extra_body,
            )
            return explanation_type.from_response(_get_reply_text(completion))
        finally:
            # Properly close the client to prevent event loop errors on Python 3.10
            await self.client.close()
