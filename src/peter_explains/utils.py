import asyncio
import os
import re
import sys

from colorama import Fore, Style

from .messages import ErrorMessage, LoadingMessage


def get_app_data_dir(app_name: str) -> str:
    """
    Resolve the per-user directory holding this app's API key and cache.

    The directory is created if missing, with owner-only permissions so the
    stored API key is not world-readable. `mode` is ignored on Windows.
    """
    if os.name == "nt":
        local_app_data = os.getenv("LOCALAPPDATA")
        if not local_app_data:
            raise RuntimeError("LOCALAPPDATA is not set; cannot locate app data")
        app_data_dir = os.path.join(local_app_data, app_name)
    elif os.name == "posix":
        home = os.path.expanduser("~")
        if sys.platform == "darwin":
            app_data_dir = os.path.join(
                home, "Library", "Application Support", app_name
            )
        else:
            app_data_dir = os.path.join(home, ".config", app_name)
    else:
        raise RuntimeError(f"Unsupported OS: {os.name}")

    os.makedirs(app_data_dir, mode=0o700, exist_ok=True)
    return app_data_dir

_REDACTIONS = (
    (re.compile(r"\bsk-or-[0-9A-Za-z_-]{20,}"), "<redacted>"),
    # Google key formats, from before the OpenRouter migration.
    (re.compile(r"AIza[0-9A-Za-z_-]{35}"), "<redacted>"),
    (re.compile(r"\bAQ\.[0-9A-Za-z_-]{20,}"), "<redacted>"),
    (re.compile(r"((?:key|api_key)=)[^&\s\"']+", re.IGNORECASE), r"\1<redacted>"),
)


def redact_secrets(text: str) -> str:
    for pattern, replacement in _REDACTIONS:
        text = pattern.sub(replacement, text)
    return text


def show_no_api_key_error():
    """
    Function to display a message when the API key is missing.
    """
    print(
        Fore.CYAN
        + "Aw, c'mon! Where's the freakin' API key? You think this thing works by magic?"
        + Style.RESET_ALL
    )
    print(Fore.YELLOW + "\nAlright, numbskull, listen up:" + Style.RESET_ALL)
    print(
        f"1. Go to this fancy website: {Fore.LIGHTBLUE_EX}{'https://openrouter.ai/keys'}{Style.RESET_ALL}"
    )
    print("2. Get yourself one of those OpenRouter API key thingies. Starts with 'sk-or-v1-'.")
    print(
        f"3. Then you gotta run {Fore.LIGHTBLUE_EX}peter --api <YOUR KEY>{Style.RESET_ALL}. Don't screw it up."
    )
    print("4. (Important) Tell Meg to Shut Up!")
    print(
        Fore.YELLOW + "Got all that? Now go do it right this time!\n" + Style.RESET_ALL
    )


def show_crappy_api_key_error():
    print(
        Fore.RED
        + "I saw whatcha tried to do there. Gimme a valid key from OpenRouter, starts with 'sk-or-v1-'. Giggity giggity goo!"
        + Style.RESET_ALL
    )


async def show_loading_message():
    """
    Show a loading message while the Peter Explains CLI is running.

    This function uses the asyncio library to show a loading message while the Peter Explains CLI is running.
    """
    for _ in range(10):
        await asyncio.sleep(3.0)
        print(LoadingMessage.get_random_message())

    print("Peter's takin' too long. He's probably watchin' TV or somethin'.")
    sys.exit(0)


def show_error_message(e: Exception):
    """
    Show an error message when the Peter Explains CLI encounters an error.

    An error the user can fix gets a hint on how, instead of a random joke.

    Args:
        e (Exception): The exception that was raised.
    """
    hint = ErrorMessage.HINTS.get(getattr(e, "status_code", None))
    print(Fore.RED + (hint or ErrorMessage.get_random_message()) + Style.RESET_ALL)
    print(Fore.CYAN + "\nFor yo nerds...\n" + "-" * 15 + Style.RESET_ALL)
    print(redact_secrets(str(e)))


def show_peter_help():
    """
    Display the help message for the Peter Explains CLI.

    This function displays the help message for the Peter Explains CLI.
    """
    print(Fore.CYAN + "\nPeter Explains Linux (kinda)" + Style.RESET_ALL)
    print(
        Fore.LIGHTBLACK_EX
        + "Hey numbnuts, looks like you need help figurin' out this thing. Here's the deal:\n"
        + Style.RESET_ALL
    )

    print(Fore.YELLOW + "How to Use This Pile of Junk:" + Style.RESET_ALL)
    print(
        "* Type 'peter' and then the name of that Linux thing you need explanation for.\nLike, 'peter ls' or whatever."
    )
    print(
        '* Saw a fancy Linux command and don\'t know what it does? \nType it inside " " like \'peter "grep hello world.txt"\' \n'
    )

    print(Fore.YELLOW + "Other Useless Crap:" + Style.RESET_ALL)
    print(
        Fore.GREEN
        + "* --api [API_KEY]: Your OpenRouter API key. Gotta do it before doin anythihg stupid."
        + Style.RESET_ALL
    )
    print(
        "* --delete-api: Screwd up API key? Go remove it it with this. You're welcome."
    )
    print("* --delete-cache: Wanna start fresh? Try this one.")
    print("* --help: Yeah, yeah, that's what you're lookin' at right now, genius.")
    print(
        "* --version: Who cares what version this is?  It ain't gonna work right anyway.\n"
    )

    print(Fore.YELLOW + "Pickin' My Brain:" + Style.RESET_ALL)
    print(
        "* PETER_MODEL: Set this environment variable to an OpenRouter model name and I'll use only that one."
        "\nSome of 'em cost money. Run 'peter --delete-cache' after, or you'll get the old answers again.\n"
    )


def show_api_key_success_message():
    """
    Displays a success message after the API key is successfully generated.
    """
    print(Fore.CYAN + "There ya go! I knew you're gonna make it." + Style.RESET_ALL)
