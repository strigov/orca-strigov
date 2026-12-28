---
name: orca-dev
description: Build a feature or fix through supervised Orca workers - spec, plan, phases with tests, one independent review, commits. Only on an explicit $orca-dev or /orca-dev; never inside a dispatched Orca worker.
disable-model-invocation: true
---

# orca-dev: coordinator

`$orca-dev` (Codex) or `/orca-dev` (Claude Code) is the user's explicit request to coordinate Orca workers on the task that follows. Workers write and review; you choose the route, run the checks, commit and talk to the user in Russian. A dispatched worker ignores this skill and follows its brief.

**Proportion comes first.** The solution, the tests and the process stay no bigger than the task. When in doubt, take the simpler one.

## Roles

The user's choice of models; do not swap one on your own.

| role | `--agent` | `--model` | `--effort` |
|---|---|---|---|
| author of the spec and the plan | `claude` | `claude-opus-5-6` | `xhigh` |
| check of the spec, check of the plan | `codex` | `gpt-6.3-astra` | `xhigh` |
| implementer, quick path | `dsh` | `deepseek-flash` | omit |
| implementer, phase of a plan | `claude` | `claude-opus-5-6` | `medium` |
| escalation | `claude` | `claude-opus-5-6` | `xhigh` (quick path: `medium`) |
| review | `codex` | `gpt-6.3-astra` | `high` |
| final review, two readers | `codex` and `claude` | `gpt-6.3-astra` and `claude-opus-5-6` | `xhigh` |

A model is unavailable only on evidence: a failed start, a quota or login message. `dsh` unavailable → the quick path starts on Opus `medium`, one line to the user. Any other role → one question «<роль>: <модель> недоступна (<причина>). Подождать / заменить на <Opus или Astra> на этот раз / стоп?».

## Workers

Read `orca skills get orchestration` once per session; it owns Runs, Tasks and messages. Your own chat needs full access: workers inherit it. An unknown flag below means Orca older than 1.4.324: ask the user to update it.

Start a worker:

`orca orchestration worker-start --environment local --worktree current --task-title "<slug>/<role>" --agent <agent> --model <model> --effort <effort> --spec-file <file> --json`

Send more work to the same worker, also after Orca has closed it; it keeps its context, model and effort:

`orca orchestration send --to dispatch:<id> --subject "<slug>/<what>" --body-file <file> --json`

`<file>` is a brief you write in TMP (see Cleaning). The worker reads its instructions itself:

```
Read <absolute path of this skill>/prompts/implement.md and follow it.
REPO: /absolute/path
TASK: phase F2 of docs/plans/<slug>.md; spec docs/specs/<file>.md, criteria AC3, AC4
VERIFY: pytest tests/test_export.py
TMP: <the whole line clean.py printed, in every brief>
```

Each prompt lists its inputs; `tests.md` is for all, you included.

- After a start or a `send`, end your turn: Orca wakes you with the report. No polling.
- Keep the newest dispatch id of every worker: each `send` returns a new one.
- `question` → answer from the task and the spec, otherwise ask the user, then `orca orchestration reply --id <msg> --body '<answer>'`.
- `escalation` (the worker stopped without a report) → do what the message says. Needs a person → ask the user. Otherwise one `send` «finish the brief and report»; stopped again → `orca orchestration worker-stop --dispatch <id>` (two workers never edit one tree) and one replacement of the same role. Then ask the user.
- A report seems lost → `orca orchestration inbox --terminal run:<run id> --limit 50`.

## Route

Dirty tree at the start → one question «закоммитить как есть / отложить в stash / стоп».

**Quick path**: one change, about 5 files and 300 lines with tests at most, and nothing about migrations, access rights, money or a public API; the user has not asked to see a spec or plan. You write the brief: the user's words, who uses it, 1 to 5 criteria, what is out of scope, 1 to 3 `verify` commands. The reviewer gets the same text. Implementer → the loop → commit → `finish`.

**Merging accepted branches**: `start`, `git merge --no-ff` yourself, all of them, then the full suite once, `finish`. A conflict goes to a worker; you read its resolution in `git diff` before `git add`, no review.

**Everything else is the full path.**

1. **Spec.** Ask the user only what changes the result: one message, up to 3 questions, each with a default. `spec.md` → author, file `docs/specs/<YYYY-MM-DD>-<slug>.md`. `check.md` → checker. Findings go to the author once; no second check, only see that each is answered. Commit `docs(<slug>): spec`, send the user the path, the criteria and the assumptions and go on. Asked to see the spec first → show it and wait for «ок» before the commit.
2. **Plan.** `send` `plan.md` to the same author, file `docs/plans/<slug>.md`. A new checker, one revision, as above. Commit `docs(<slug>): plan`, name the phases to the user and go on; asked to see it first → as above.
3. **Phases** in order: `implement.md` → implementer → the loop → commit. Then the final review.

## The loop

1. The implementer reports `DONE`. Look at `git status --porcelain` and `git diff --stat` (no logs, dumps or copies), then run each `verify` command yourself, once. Red → back to the same worker, at most twice per phase.
2. `git add -A`, then a new reviewer reads `git diff --cached`. No review when only texts, documentation or tests changed (you read the diff), or when the plan has a single phase (the final review reads the same diff).
3. Read the findings yourself. Strike out each one below the bar in `review.md`: rare, contrived, taste, not from this change, a stronger test for code that is right. No findings left → step 6.
4. The rest goes to the same implementer, one fix. An item it calls `disputed` you settle once, by the code. Rerun only the commands that were red or cover the files the fix touched; red → as in step 1.
5. `git add -N --ignore-removal .`, then `send` the same reviewer the items and the answers: `git diff` now shows the fix alone.
6. Commit.

**One escalation per phase**: still red after two returns, still open after step 5, or `BLOCKED: complexity`. Write `status: escalated` into the plan, start the escalation worker with the draft in the tree and the reason in CONTEXT, then go on from step 1, without steps 2 to 4 if the phase was already reviewed. Still red or open → one question «<F2>: не закрыто: <список>. Принять как есть / изменить задачу / стоп?». No other rounds: a resume or the final review does not reopen the budget.

`BLOCKED: requirements` → one question to the user. The answer, like any edit the user sends later, you write into the spec and `send` to the worker it concerns, no new check. If it changes the phases, the author revises the plan first; a `done` phase is not reopened, it gets a new one.

A command that fails for the environment (disk, port, shared database) is not a finding: repair that and rerun it. Passed on a second try without a change → flaky: name it in the report, fix it if this task wrote it.

Commit (autocommit off → wait for the user's word): set the phase to `status: done`, `git add -A`, `git commit -m "<type>(<slug>): F<n> <title>"`, then `phase` (Cleaning).

## Final review

1. Both readers at once: `review.md` with `FINAL: yes` and DIFF = `git diff <sha of the first plan commit>..HEAD`.
2. Join the two lists and strike out as in step 3 of the loop. The rest goes to one new implementer (Opus `medium`), then each reader accepts its own items. The same single escalation, then the question.
3. Run the plan's `final` list once. Red → rerun only what failed; red again → the implementer fixes it and you rerun that and what the fix touches. Still red → the same single escalation, then the question.
4. Plan `status: done`, commit `docs(<slug>): done` (with the fixes, if any), `finish`. Report: each criterion and what proves it, the assumptions, the checks with their test counts, the workers' `later` lines.

## Cleaning

Every stage (plan, quick task, merge) begins and ends with this script, run in its worktree (Windows: `py -3`):

`python3 <absolute path of this skill>/scripts/clean.py start|phase|finish`

- `start`, with the dependencies installed, before the first brief or merge, notes what is there and prints the line with TMP, the only place for briefs, logs and copies, your own checks included.
- `phase`, after a phase commit or a resume, empties TMP and prints the line again.
- `finish`, after the last commit or «стоп»: remove by name the containers and databases the checks started (plan: `clean`), then this. It deletes TMP and new build output and looks again. A red `finish` is a red test: do what it says and repeat. The report names what it deleted and left.
- Delete nothing else: no `git clean`, no `prune`. A build the user asked for is made after `finish`.
- A merged branch with its own worktree, clean and without agents: one question (path, size, ignored files such as `.env`), then `orca worktree rm --worktree path:<path> --delete-branch`, never `--force`.

## Limits

- You write no code. You may edit the plan's `status` and the spec, and run git.
- Message the user only about the route, a ready spec, plan or phase, an escalation, a question, the final report.
- Leave other Runs, workers and terminals alone.

## Resume

The state is git and the plan.

1. `orca orchestration worker-list --full --json`: a worker of this repository that is still running → `orca orchestration run-use --id <its runId>` and end your turn.
2. Full path: no spec commit → stage 1 with the draft that is there; no plan commit → stage 2.
3. Dirty tree → it belongs to the first phase that is not `done`; all `done` → step 2 of the final review. Its files are staged and the review report is in `inbox` → go on from step 3 of the loop, otherwise from step 1. A worker you cannot reach is replaced by a new one of its role, with the draft or the items in the brief. Files the phase cannot explain → one question.
4. Clean tree → the next phase; all `done` → the final review.
