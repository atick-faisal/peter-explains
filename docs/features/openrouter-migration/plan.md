---
slug: openrouter-migration
title: OpenRouter migration
status: shipped
created: 2026-12-28
---

# OpenRouter migration

## Summary

Peter gets his explanations from Google's Gemini API. On the free tier this fails often, with
quota errors (429), overload errors (503) and replies slower than the app's 30-second cutoff. The
app makes one attempt with one model, so any of these ends the run.

This feature replaces Gemini with OpenRouter, which offers many models through one API and can move
to another model on its own when one fails. The default stays free: a user needs an OpenRouter key
but no credits. Users who want steadier results can choose a paid model.

OpenRouter's free tier has limits too: 20 requests a minute and 50 a day, or 1,000 a day once an
account has bought $10 of credits in total. Failed attempts count towards the daily limit. The local
cache means a repeated command costs nothing, so 50 new commands a day should suit normal use.

Limits checked on 2026-12-28 at https://openrouter.ai/docs/api/reference/limits.md and
https://openrouter.ai/pricing.

## Tech Stack / Approach

**Keep the boundary, swap the inside.** `PeterAi.explain_command()` in
`src/peter_explains/peter_ai.py` still returns the dataclasses in `schema.py`, so the cache, the
output formatting and the overall flow in `main.py` do not change.

- **API call** (`peter_ai.py`): one chat completion request with an ordered list of models.
  OpenRouter does the fallback on its side, within a single request. Client retries stay at one or
  none, because failed attempts use up the daily limit. The Gemini safety settings are removed. The
  client is still closed after each call, as today, to avoid the Python 3.10 event-loop error.
- **Errors inside a 200 reply:** OpenRouter can return HTTP 200 with an `error` object and no
  `choices`. This must be detected and shown as an error, never parsed or cached.
- **JSON output** (`schema.py`, `prompts.py`): request structured output with a JSON schema for each
  of the two reply shapes. `json_repair` stays as a safety net. The prompt's schema block is missing
  `syntax`, which the parser requires, so that is fixed here.
- **API key** (`api_key.py`): keep the same key file. OpenRouter documents that its keys start with
  `sk-or-v1-`, so check that prefix when saving and when loading. A stored Google key is then never
  sent to OpenRouter. Its owner sees the "get a key" instructions instead, and `peter --api`
  overwrites the old key. `GoogleApiKey` is renamed.
- **Messages** (`utils.py`, `main.py`): point to OpenRouter's key page, redact `sk-or-` keys while
  keeping the Google patterns, and give a clear hint for a bad key (401), no credits (402) and a
  used-up limit (429).
- **Cache** (`cache.py`): unchanged. Old Gemini answers stay valid and keep being served. Entries
  are not keyed by model, so after changing model a user runs `peter --delete-cache` to refresh.
- **30-second cutoff** (`utils.py`): unchanged at first. The live tests will show whether the free
  models fit inside it, and it is raised only if they do not.
- **Tests:** replace the fake Gemini client in `tests/conftest.py`, keeping its record-the-calls
  pattern. Add cases for an old Google key, `sk-or-` redaction, an error inside a 200 reply, and the
  model list that is sent. `tests/test_live.py` moves to `OPENROUTER_API_KEY`.
- **CI:** `.github/workflows/live-smoke.yml` uses a new `OPENROUTER_API_KEY` secret, which the
  maintainer must add in GitHub before that workflow can pass.
- **Docs:** `README.md`, `docs/index.md`, `docs/installation.md`, `docs/contributing.md`,
  `CLAUDE.md` and the changelog. The changelog must say clearly that existing users need a new key.

**To confirm with a real key before relying on it**

- Whether `openrouter/free` is accepted inside a fallback list. The docs allow `:free` models there
  but do not mention the router.
- Whether the chosen free models keep Peter's voice without refusing, stay technically accurate, and
  answer within 30 seconds.

**Confirmed with a real key on 2026-12-30, with reasoning off**

- `openrouter/free` works alone (6 of 6 calls, five different models, 2 to 6 seconds) and is
  accepted at the end of the fallback list.
- `~z-ai/glm-latest:free`, first in Q2's list, answered none of 10 calls. It was rate-limited
  upstream, and OpenRouter lists its reasoning as mandatory. With another such model listed first,
  OpenRouter refused the whole request and did not try the next model.
- The maintainer therefore approved a new default list: `nvidia/nemotron-3.5-super-vl:free`, then
  `particle-ai/particle-1:free`, then `openrouter/free`. This replaces the model names in Q2. A
  forced fallback to Particle answered in 9.5 seconds.
- Nemotron gave seven answers in 3 to 6 seconds, all in Peter's voice and with no refusals. One
  example was misleading: `chmod -R 600` on a folder, which also stops its owner opening it.

**Model order changed on 2026-12-31**

- The live test on `main` hit the 30-second cutoff on one of its two calls. OpenRouter listed
  Nemotron at 83% uptime over the last day and Particle at 100%. The log does not show which model
  handled the call. OpenRouter falls back when a model fails, not when it is slow.
- Particle alone, with reasoning off, answered 5 of 6 calls in 7 to 17 seconds, in Peter's voice.
  The sixth was rate-limited within half a second, which the fallback list covers.
- The maintainer therefore approved putting Particle first, then Nemotron, then `openrouter/free`.

## Open Questions

## Resolved

### Q1: Which client library should call OpenRouter?

- [x] `openai` SDK (recommended) — OpenRouter's docs show it with fallback lists; it handles
  timeouts, retries and typed errors, and supports Python 3.10. Replaces `google-genai`, so the
  number of direct dependencies stays the same.
- [ ] `httpx` directly — the lightest install and enough for one endpoint, but we would write and
  test the error and retry handling ourselves.
- [ ] `openrouter` SDK — the official client and supports Python 3.10, but less widely used and
  releases very often (1.3.356 today), which means more dependency updates.

### Q2: Which free models should Peter use by default?

- [x] Named models, then the free router (recommended) — try `~z-ai/glm-latest:free`, then
  `nvidia/nemotron-3.5-super-vl:free`, then `openrouter/free`. Gives a steadier voice while still
  surviving a model being withdrawn. Depends on the router being accepted in the list; if it is not,
  the list ends with a third named free model.
- [ ] `openrouter/free` only — the simplest, with no model names to maintain. It picks a model at
  random, and the pool includes very small ones, so accuracy and voice will vary.
- [ ] One named free model — the most consistent voice, but it repeats today's weakness: when that
  model is busy or withdrawn, Peter stops working.

### Q3: How should a user choose a different model, such as a paid one?

- [x] `PETER_MODEL` environment variable (recommended) — set once and applies to every run, with no
  new stored file or command-line option.
- [ ] `--model` option on each run — easy to discover in the help text, but has to be typed every
  time.
- [ ] `--model` option that is saved, like `--api` — the friendliest to use, but adds stored
  settings, a way to reset them, and more tests.

### Q4: How should the two Gemini lines in `docs/goal.md` change?

The goal file is immutable without the maintainer's approval. Line 30 says explanations come from
Google's Gemini API, and line 33 says the default tests need no network access to Gemini. Both
become untrue.

- [x] Name OpenRouter (recommended) — "Explanations come from models served by OpenRouter, using a
  key the user supplies", and "no network access to OpenRouter". Precise, and keeps the provider a
  deliberate constraint.
- [ ] Make it provider-neutral — "Explanations come from a hosted LLM API, using a key the user
  supplies", and "no network access". No edit needed if the provider changes again, but it no longer
  records which provider was chosen.

## Out of Scope

- Supporting Gemini and OpenRouter side by side. This is a replacement.
- Running models locally.
- Changing Peter's persona or adding others, which `docs/goal.md` rules out.
- Serving cached answers to users who have no key. The client is created before the cache is
  checked, and that order stays as it is.
- The lowercasing bug in `main.py`, where `ls -R` and `ls -r` are treated as the same command. It
  is a real accuracy bug but unrelated, and deserves its own fix.
- Releasing 0.0.15. PyPI still serves 0.0.14, whose Gemini model has been shut down, and that
  release does not need to wait for this feature.
