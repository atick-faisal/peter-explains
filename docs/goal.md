# peter-explains

## Problem

Unix commands are cryptic, and their documentation is dry. People copy commands
from the internet without understanding or remembering what they do.

## Success Criteria

- `peter ls` prints the command's purpose, syntax, common options and examples,
  in Peter Griffin's voice.
- `peter "tar -xvf file.xz"` prints the overall purpose and a breakdown of each
  part of the command.
- Repeating a command is served from the local cache, with no second API call.
- Running without an API key gives a clear error and makes no API call.
- Explanations are both accurate and funny: the joke never makes the
  explanation technically wrong.

## Non-Goals

- Running commands. Peter only explains a command; he never executes it.
- Replacing man pages. Peter covers the common options with humour, not a
  complete reference.
- Other personas. Peter Griffin's voice only, with no selectable characters.

## Constraints

- Python 3.10 or newer, tested on 3.10, 3.11 and 3.12.
- Runs on macOS, Linux and Windows.
- Explanations come from models served by OpenRouter, using a key the user
  supplies.
- Distributed on PyPI as `peter-explains`; the command is `peter`.
- The default test suite needs no API key and no network access to OpenRouter.
