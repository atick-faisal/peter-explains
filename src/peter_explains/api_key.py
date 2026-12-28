import json
import os
import sys

from . import __app_name__
from .utils import (
    get_app_data_dir,
    show_api_key_success_message,
    show_crappy_api_key_error,
    show_no_api_key_error,
)

# https://openrouter.ai/docs/api/reference/authentication
API_KEY_PREFIX = "sk-or-v1-"

# OpenRouter documents no key length, so this is only a sanity check against typos.
MIN_API_KEY_LENGTH = 30
MAX_API_KEY_LENGTH = 200


class OpenRouterApiKey:
    """
    This class provides methods to get and set the OpenRouter API key.
    """

    def __init__(self) -> None:
        self.api_key_path = OpenRouterApiKey.get_api_key_file_path()

    @staticmethod
    def get_api_key_file_path() -> str:
        return os.path.join(get_app_data_dir(__app_name__), f"{__app_name__}_api.json")

    def get(self) -> str:
        """
        Retrieves the API key from the specified file.

        Returns:
            str: The API key.

        Raises:
            SystemExit: With code 1 if no OpenRouter key is stored.
        """
        if not os.path.exists(self.api_key_path):
            show_no_api_key_error()
            sys.exit(1)

        with open(self.api_key_path, "r", encoding="utf-8") as file:
            api_key = json.load(file)["api_key"]

        # Versions before the OpenRouter migration stored a Google key in this same
        # file. Treat it as no key, so it is never sent to OpenRouter.
        if not api_key.startswith(API_KEY_PREFIX):
            show_no_api_key_error()
            sys.exit(1)

        return api_key

    def set(self, api_key: str):
        """
        Sets the API key for the application.

        Args:
            api_key (str): The API key to be set.

        Raises:
            SystemExit: With code 1 if this is not a plausible OpenRouter key, 0 once saved.

        Returns:
            None
        """
        if (
            not api_key.startswith(API_KEY_PREFIX)
            or not MIN_API_KEY_LENGTH <= len(api_key) <= MAX_API_KEY_LENGTH
        ):
            show_crappy_api_key_error()
            sys.exit(1)

        # Create with 0600 up front rather than chmod-ing after: an open() would
        # briefly leave the key world-readable.
        fd = os.open(self.api_key_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump({"api_key": api_key}, file)
        show_api_key_success_message()
        sys.exit(0)

    def clear(self):
        """
        This function clears the stored API key.

        Returns:
            None
        """
        try:
            os.remove(self.api_key_path)
        except FileNotFoundError:
            pass
        print("Retep just deleted your API key. Loser!")
