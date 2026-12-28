<p align="center">
  <strong>English</strong> · <a href="README.ru.md">Русский</a>
</p>

<p align="center">
  <img src="assets/readme/hero.svg" width="100%" alt="orca-strigov — from a clear spec to reviewed code. Specify, build, verify, review, commit.">
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> · <a href="#how-it-works">Workflow</a> · <a href="#the-team">Models</a> · <a href="#tests-and-builds">Tests and builds</a> · <a href="#cleanup">Cleanup</a>
</p>

# Your task. A coordinated team. Reviewed code.

**orca-dev** is a skill for Codex and Claude Code that runs development inside [Orca](https://orca.dev). A coordinator hands work to agents, runs the checks itself, sends the change to an independent reviewer and commits what was accepted. You describe the result and get reviewed commits with a report. The coordinator talks to you in Russian.

| What you get | How it works |
|---|---|
| **A shared definition of done** | A larger task starts with a spec: up to 12 criteria and a list of assumptions. The report says what proves each criterion. |
| **One review instead of a race** | One full reading, one fix, then only the fix is accepted. Rare and contrived cases do not hold the work up. |
| **Tests follow the change** | During the work only the tests of the changed parts run. The full suite and the build run once, at the end. |
| **No litter left** | A script deletes temporary files, copies of the application and build output, and checks the result. |
| **A visible end** | Fix budgets never reset. If a problem remains, you get one question with options. |

## Quick start

You need **Orca 1.4.324+**, Git, Python 3.9+ and signed-in `claude` and `codex` CLIs. `dsh` (DeepSeek) is recommended for the quick path; without it Opus takes the small tasks.

```sh
orca skills install --skill orchestration --skill orca-cli --agent codex,claude-code
git clone https://github.com/strigov/orca-strigov.git
python3 orca-strigov/skills/orca-dev/scripts/install.py
```

On Windows use `py -3` instead of `python3`. Without Git, take the ZIP from the [latest release](https://github.com/strigov/orca-strigov/releases/latest), unpack it and run `python3 orca-dev/scripts/install.py`.

The installer puts the same folder into `~/.claude/skills/orca-dev` and `~/.codex/skills/orca-dev` (or `$CODEX_HOME/skills`) when that agent is set up. Name another skills folder explicitly if you use one: `python3 …/install.py ~/.agents/skills`.

**To update**, run the same command from a fresh copy. The old copy is replaced as a whole and moves next to the `skills` folder as `orca-dev.previous`, with any edits of yours; only the last replaced copy is kept. Symlinks and foreign folders are left alone.

Then open a new chat with full access (workers inherit the coordinator's mode) and give it a task:

```text
/orca-dev add CSV export to the report page      (Claude Code)
$orca-dev fix the empty state of the task list   (Codex)
```

The skill starts only when you invoke it.

## How it works

**A small task** (roughly up to 5 files and 300 lines with tests; no migrations, access rights, money or public API):

```text
Code → checks → one review → commit → cleanup
```

**Everything else:**

```text
Spec → plan → phases → final review → full test suite and build → cleanup
              └ code → checks → review → commit
```

1. **Spec and plan.** Opus writes, Astra checks once, Opus revises once. There are no further rounds. The size is limited: up to 12 criteria, usually 1 to 5 phases. The coordinator sends you the criteria and the assumptions and goes on without waiting; you can send an edit at any time. To look first, say so in the task: "show me the spec before you start" (or the plan).
2. **Phase.** Opus writes the test and the code, the coordinator runs the checks of the phase, Astra reads the whole change once. The same implementer fixes the findings, and Astra looks only at the fix.
3. **If that fails.** One handover to a stronger setting of the implementer, then a question to you: accept as is, change the task, or stop.
4. **The end.** Astra and Opus read the whole branch independently. After their findings are settled, the full suite and the build run once, then comes the [cleanup](#cleanup).

**What counts as a finding.** A person will meet the error in ordinary work, through the real interface. Two people acting at once, long chains of steps, namesakes, extreme values, "the test could be stronger", style and wishes do not count. The exception is an action that destroys data already stored or shows it to outsiders. Older bugs noticed on the way go into a separate list in the report.

**To continue interrupted work**, invoke the skill and name the plan. The state is restored from Git and the plan. The only other record is a list for the cleanup, kept inside `.git`.

## The team

| Role | Model | Effort |
|---|---|---|
| Author of the spec and the plan | Claude Opus 5.6 | `xhigh` |
| Check of the spec and the plan | GPT-6.3 Astra | `xhigh` |
| Implementer, small task | DeepSeek Flash; if unavailable, Opus 5.6 `medium` | default |
| Implementer, phase of a plan | Claude Opus 5.6 | `medium` |
| Second attempt | Claude Opus 5.6 in a new chat | `xhigh` (small task: `medium`) |
| Review | GPT-6.3 Astra | `high` |
| Final review | GPT-6.3 Astra and Claude Opus 5.6 | `xhigh` |

The table the coordinator works from is in [SKILL.md](skills/orca-dev/SKILL.md#roles); a model is one line there. The coordinator never swaps a model by itself: if one is unavailable, it asks. On the quick path DeepSeek reads your code; if that does not suit your project, put Opus into that line.

## Tests and builds

The rules for all agents are in [tests.md](skills/orca-dev/prompts/tests.md). In short:

| When | What runs |
|---|---|
| Code is being written | the test in progress |
| A phase is ready | tests of the changed modules and the type check |
| After a fix | what was red and what the fix touches |
| The whole task is ready | the full suite and the build, once |
| A release, or you ask | the full suite and the build; for a release also packaging and slow suites |

One test for the main path of a criterion, one for each refusal it names, and a new entry point is tested at least once against the real database. No tests for the wording of documents, for unreachable states, or for races where nothing can be lost. The same file holds the rules for CI.

## Cleanup

The script [clean.py](skills/orca-dev/scripts/clean.py) is installed with the skill. The coordinator runs it; nothing has to be added to your project.

| When | What happens |
|---|---|
| A task or a merge begins | the script notes what is already in the working copy and creates one folder for temporary files. One left by an abandoned task is emptied |
| A phase is committed | that folder is emptied; caches stay, the next phase needs them |
| The task is ready, a branch is merged, or you said stop | the temporary folder and the new build output are deleted, then the script checks that they are gone |

The task does not count as finished until this check passes. If a process still runs from the temporary folder, the script names it and deletes nothing until it is stopped.

**What it does not delete:** files in Git and files Git does not know yet; everything that was there before (except an old `tsbuildinfo` beside a deleted `dist`: with it `tsc` would not build again); `node_modules`, `.env`, databases and any new file it does not recognise, which it only lists. Containers and test databases are removed by commands from the plan, by exact name. The worktree of a merged branch goes only after you agree. A build you asked for is made after the cleanup, so it stays.

## What is inside

```text
skills/orca-dev/
├── SKILL.md             process, roles, Orca commands
├── prompts/             spec, plan, check, implement, review, tests
├── agents/openai.yaml   keeps Codex from starting the skill on its own
└── scripts/             install.py: installer, clean.py: cleanup
```

Orca itself starts, messages, wakes and closes the agents. The reasons and the measurements behind this design are in the [note on version 3](docs/specs/2026-12-28-orca-dev-v3-design.md) (in Russian).

Repository tests: `python3 -m unittest discover tests`.

**License:** [MIT](LICENSE) · Copyright © 2026 strigov.
