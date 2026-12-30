__version__ = "0.0.15"
__app_name__ = "peter-explains"
# Tried in order: OpenRouter moves to the next model when one fails.
# Each model must allow reasoning to be turned off (see peter_ai.py). OpenRouter can
# refuse the whole request, without trying the next model, when one does not.
__models__ = (
    "nvidia/nemotron-3.5-super-vl:free",
    "particle-ai/particle-1:free",
    "openrouter/free",
)
