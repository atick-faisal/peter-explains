### Breaking Changes
- **Existing users need a new API key.** Peter now uses OpenRouter instead of Google
  Gemini, and Google keys no longer work. Get a free key at https://openrouter.ai/keys,
  then run `peter --api <YOUR_API_KEY>`. This replaces your old key.
- Upgrade with `pip install --upgrade peter-explains`.

### Bug Fixes
- Make Peter work again. The Gemini model that 0.0.14 uses has been shut down.
- Ask the model for a command's syntax. The prompt left it out, although Peter needs it to
  show an explanation.

### Features
- Use free models by default, and move to another one when a model fails.
- Set the `PETER_MODEL` environment variable to use one model of your choice, including
  paid ones. Run `peter --delete-cache` afterwards to replace saved answers.
- Explain how to fix a rejected API key, missing credits or a used-up request limit.

### Changes
- Replace the `google-genai` dependency with `openai`, which Peter uses to call OpenRouter.
- Keep the explanations already in your cache. Run `peter --delete-cache` for fresh ones.

### Security
- Redact OpenRouter keys and Google's newer `AQ.` keys from error output.
- Never send a Google key saved by an older version to OpenRouter.

### Documentation
- Replace the outdated `pip`, `requirements.txt` and `pylint` contributor steps with the
  `uv` and `ruff` commands the project uses.
- Clarify that the default test suite needs no API key, and that the CLI reads its key
  from `peter --api` rather than an environment variable.

### Internal
- Refresh locked dependencies and pinned GitHub Actions.
