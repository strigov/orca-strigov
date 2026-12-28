# orca-strigov: repository maintenance

This repository ships one skill, `skills/orca-dev`, for Codex and Claude Code. The folder is the package: there is no rendering and no generated copy. Why it looks like this: `docs/specs/2026-12-28-orca-dev-v3-design.md`.

A dispatched Orca worker follows its brief, not `orca-dev`. The coordinator skill runs only on an explicit `$orca-dev` or `/orca-dev`.

Where things live:

- Process, models and efforts, Orca commands: `skills/orca-dev/SKILL.md`.
- What a worker does: `skills/orca-dev/prompts/`. The bar for a review finding is defined only in `review.md`, the test rules only in `tests.md`; other files point there.
- Version: `VERSION` in `skills/orca-dev/scripts/install.py`.

Rules:

- The main goal is less: before adding a rule, a flag or a file, look for one to remove. A rule needs a case that really happened.
- Orca owns starting, messaging, waking and closing workers. No launcher, screen reading, polling, state files, hooks or helper scripts here. The one exception is `scripts/clean.py`: deleting needs tested code, and a line in a brief did not keep the disk clean (issue #2).
- `clean.py` deletes only what git ignores, what is new since `start` and what it knows as build output, plus its own temporary folder. Anything it is not sure about stays and is named. A change of what it deletes needs a test in `tests/test_clean.py`; run it by hand only on a scratch repository.
- `SKILL.md` stays under 10 KB, each prompt under 3.5 KB.
- Both scripts: Python standard library, run on Python 3.9 (macOS `/usr/bin/python3`) and on Windows.
- Tests cover the two scripts and the package structure, never the wording of the instructions. They run with a temporary home.
- A change of the process is checked by a live run on a small scratch project, not by a test of the text.

Tests: `python3 -m unittest discover tests` (Windows: `py -3 -m unittest discover tests`).

Release: `VERSION`, commit, tag `vX.Y.Z`, `git archive --format=zip --prefix=orca-dev/ -o orca-dev-vX.Y.Z.zip vX.Y.Z:skills/orca-dev`, GitHub release with this one ZIP.
