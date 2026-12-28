__version__ = "0.0.15"
__app_name__ = "peter-explains"
# Tried in order: OpenRouter moves to the next model when one fails.
__models__ = (
    "~z-ai/glm-latest:free",
    "nvidia/nemotron-3.5-super-vl:free",
    "openrouter/free",
)
