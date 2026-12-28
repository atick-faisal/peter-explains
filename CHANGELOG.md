### Bug Fixes
- Accept Google's newer, longer `AQ.` API keys. `peter --api` refused any key over 50
  characters, so keys recently created in AI Studio could not be saved.

### Security
- Redact `AQ.` API keys from error output, as already done for `AIza` keys.

### Changes
- Switch the Gemini model from `gemini-3.1-flash-lite-preview`, which Google has shut
  down, to `gemini-helium`.

### Documentation
- Replace the outdated `pip`, `requirements.txt` and `pylint` contributor steps with the
  `uv` and `ruff` commands the project uses.
- Clarify that the default test suite needs no API key, and that the CLI reads its key
  from `peter --api` rather than an environment variable.

### Internal
- Refresh locked dependencies and pinned GitHub Actions.
