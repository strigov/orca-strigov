# orca-dev — launching, waiting for and closing workers

Mechanics only; who runs where is in `roles.md`. `<skill>` is this skill's folder (the one with `SKILL.md` and `scripts/`). Helper: `python3 <skill>/scripts/orca_dev.py` (Windows: see "Windows").

## Path B — every fresh launch

One command per worker, after `orca_dev.py brief` printed the `task_id`:

`python3 <skill>/scripts/orca_dev.py spawn --agent <agy|codex|claude|kimi|zcode> --model <m> [--effort <e>] --title <slug>/<role>-<phase> --task <task_id> [--env KEY=VALUE ...]`

It runs `orca terminal create --worktree active --title <t> --command <argv> --json` → `orca terminal wait --terminal <h> --for tui-idle --timeout-ms 180000 --json` → `orca_dev.py ready <h> <agent> <timeout>` (required: `tui-idle` fires on the shell prompt before the agent draws its TUI) → up to 15 s for `agentIdentity` in `orca terminal show` (dispatch needs it) → screen reads for a late dialog (Codex: every 2 s until 12 s after the `Ask Codex` marker; others: one read; a dialog → dismiss, wait again) → `orca orchestration dispatch --task <task_id> --to <h> --inject --retry-request <uuid> --json` → Codex only: the prompt can stay unsent in the composer (no `Ask Codex`, no `esc to interrupt`); still so 6 s after dispatch → one Enter, `enter_resent: true`. Why Path B for everything: `worker-start` cannot pass Codex's bypass flags and `-c features.multi_agent=false`, and lost a fresh Claude prompt in 3 of 6 starts (2026-09-26); the native guide allows it (`references/low-level-topology.md`).

Argv built by `spawn` (source of truth; edit together with `AGENTS`/`build_argv` in `scripts/orca_dev.py`):

| agent | argv |
|---|---|
| Antigravity | `agy --model gemini-4-hydrogen-high --dangerously-skip-permissions` (no `--effort`: the level is in the id) |
| Codex | `codex --dangerously-bypass-approvals-and-sandbox --dangerously-bypass-hook-trust -m <model> -c model_reasoning_effort=<lvl> -c features.multi_agent=false -c check_for_update_on_startup=false` (0.174.0) |
| Claude | `claude --dangerously-skip-permissions --model <opus|sonnet> --effort <lvl>` |
| Kimi | `kimi --auto -m <model>` (no `--effort`: the level is in its `config.toml`; Kimi Code 2.7.2) |
| ZCode | `zcode --mode yolo` (no model flag, no `--effort`: both come from its provider config; ZCode CLI 0.17.1) |

`--command` is built for the host OS (`shlex.join` on POSIX, `subprocess.list2cmdline` on Windows); never type it yourself.

`--env KEY=VALUE` (repeatable; POSIX only, Windows → exit 2) prefixes the argv with `env KEY=VALUE …` for this worker only, e.g. `--env TMPDIR=<dir> --env CARGO_HOME=<dir>`. No secrets: the command stays visible in the terminal. No proxy variables: the network goes through the system VPN; a DNS or network error on a worker's screen → tell the user.

`spawn` prints one JSON line `{stage, handle, task_id, dispatch_id, request_id, dismissed, stale_reason, enter_resent, agent, screen, error}`:

| exit | meaning | coordinator action |
|---|---|---|
| 0 | dispatched (`stage: done`) | wait with `check --wait` |
| 1 | agent not ready in time (`handle` set) | close + one more `spawn` (SKILL.md "Failures") |
| 2 | usage error, or no Orca worktree matched (`selector_not_found`: run from inside the worktree) | fix the command |
| 3 | `terminal create` failed (no `handle`), or the agent exited at start (`handle`, `screen` set) | unavailable at once; close a set `handle` (SKILL.md "Failures") |
| 4 | `dispatch` failed or unknown (`handle`, `request_id` set) | not unavailability: keep the terminal and the model, see "Unknown dispatch" |
| 5 | unknown modal, or ZCode on another model than `--model` (`screen` set) | close, then SKILL.md failures (code 5/6 rule) |
| 6 | login screen (`agent` set) | close, then SKILL.md failures; not a fix round |

Path A (`orca orchestration worker-start --task <id> --worktree current --terminal <h> --json`, no `--model/--effort`) is only for reusing a live terminal Orca started. A follow-up into a live Path B terminal (fix round, revision): `orca orchestration dispatch --task <next> --to <h> --inject --json`. Author revisions run at `high` in the author's terminal: before the first revision send `orca terminal send --terminal <h> --text "/effort high" --enter --json` once (Claude Code `/effort`), then dispatch.

## Agent start

`ready` polls `orca terminal read --screen --limit 80 --json` every 2 s (stream read when the host cannot render; then only the last 25 lines count) and finishes with one `tui-idle` wait. The shell prompt back on the last line in two reads (POSIX: the text before the typed command; Windows: `PS <dir>>`) = the agent exited, e.g. a broken install → exit 3.

| agent | ready marker | busy (wait silently) | login screen (exit 6) | timeout | login command |
|---|---|---|---|---|---|
| agy | `Antigravity` | `not signed in` (keyring race in the first ~20 s) | `Select login method` after 20 s | 180 s | `agy`, then log in interactively |
| codex | `Ask Codex` | `Starting MCP servers` | `Sign in with ChatGPT` | 120 s | `codex login` |
| claude | `Claude Code` | — | `/login`, not on an `expires` line | 90 s | `claude`, then `/login` |
| kimi | `Welcome to Kimi Code` | — | `/login` (not observed) | 90 s | `kimi`, then `/login` |
| zcode | `Type a prompt` | — | none observed | 90 s | an API key in its provider config |

ZCode never reports `tui-idle`, so its two waits are 5 s and 2 s and the marker decides; a dispatch refused with `no recognized agent detected` is repeated once after 8 s (any agent). It starts on the model of its own provider config (`ZCODE_PERSONAL_PROVIDER_CONFIG_FILE`, an API-key provider: OAuth lasts under 1 h); `spawn` requires `--model` in the status line (`GLM-5.3-Flash zai-api | max`). Set that variable in the user's environment or the `zcode` launcher, never as a command prefix (Orca sees no agent). Give ZCode a file of its own: it rewrites it on a model change (2026-11-24).

Known modals (`spawn` dismisses them with `orca terminal send` and lists them in `dismissed`; keys pinned against real screens):

| id | agent | screen marker / `blockedReason` | keys |
|---|---|---|---|
| `codex-update-prompt` | codex | "Update available" / `codex-update-prompt`, `agent-update-prompt` | `2`, then Enter (skip) |
| `codex-hooks-review-prompt` | codex | "Hooks need review" / `codex-hooks-review-prompt`, `agent-hooks-review-prompt` | `2`, then Enter (trust all) |
| `codex-trust-folder` | codex | "trust this folder?" / `agent-trust-workspace`, `codex-trust-workspace` | Enter (Trust and continue; 0.163.0) |
| `claude-trust-folder` | claude | "trust this folder" / `agent-trust-workspace`, `codex-trust-workspace` | Down (`\x1b[B`), then Enter (Yes; the default No exits; 2.1.301/2.1.302) |
| `agy-trust-folder` | agy | "trust this folder" / `agent-trust-workspace`, `codex-trust-workspace` | Enter (yes) |
| `agy-announcement` | agy | "┃ esc to dismiss" (news card) / — | Esc (`\x1b`) |
| `kimi-trust-folder` | kimi | "Trust this folder?" / `agent-trust-workspace`, `codex-trust-workspace` | Enter (Trust and continue; 2.7.2 Windows) |

Any other `blockedReason`, a refused `terminal send`, or a modal still on screen after 3 dismissals (each then a `tui-idle` wait ≤ 10 s) → exit 5. A known `blockedReason` is stale when the rendered screen shows the ready marker and none of that dialog's text (Orca reads the stream tail, which keeps a redrawn-away dialog; agy, 2026-12-01) → no keys, ready, `stale_reason`. `install.py --repo` prevents the three trust dialogs (not in worktrees made later).

## Waiting

`orca orchestration check --wait --types "worker_done,escalation,question" --timeout-ms 900000 --json`. `--types` only chooses what wakes the wait: the answer is the whole unread batch, already marked handled (no `--ack`), so act on every message in it, oldest first; other types (heartbeat) → skip. `question` → `orca orchestration reply --id <msg> --body <answer> --json`; `worker_done` → accept (SKILL.md); `escalation` → SKILL.md "Failures".

Unknown dispatch (spawn exit 4): `orca orchestration request-show --request <request_id> --json` and `orca orchestration dispatch-show --task <task_id> --json`. `completed`, or a Dispatch with status `pending`/`dispatched`/`completed` → delivered, wait. `absent` and no Dispatch or a `failed` one (`last_failure` names the send error; the Task is `ready` again) → retry once: `orca orchestration dispatch --task <task_id> --to <h> --inject --retry-request <request_id> --json`. A retry that leaves a `failed` Dispatch again, or `circuit_broken` → one question at once. `pending`, contradicting answers or an unknown retry → leave the terminal, wait by the silence rules, then one question.

Orphaned terminals: before any repeated dispatch run `orca terminal show --terminal <h> --json`; `orphaned: true` only means "do not send here", not that the process exited. A settled worker there → close it, start a new terminal.

## Closing

- Path B terminal (created by `spawn`): `python3 <skill>/scripts/orca_dev.py close <h>` — exit 0 when the receipt has `ptyKilled: true` or the handle is gone from `orca terminal list --worktree current --json`; exit 1 = not confirmed (do not repeat; SKILL.md rule 9).
- Path A terminal: `orca orchestration worker-release --dispatch <id> --json`; `retained` in the answer → `orca_dev.py close <h>`.
- Start/resume cleanup: `orca orchestration worker-list --run <orca_run> --json` without a state filter (Path B rows are `retained`) → close every terminal whose Task is settled (`succeeded`/`failed`) with no live Dispatch; plus `orca terminal list --worktree current --json` rows titled `<slug>/…` with no live Dispatch. What never to touch: SKILL.md rule 9.

## Windows

- Coordinator shell: PowerShell 5.1/7. Helper: `py -3 <skill>\scripts\orca_dev.py <subcommand> …`.
- One process per command, `$LASTEXITCODE` checked before the next (SKILL.md rule 1); no `mktemp` or quote escaping: `orca_dev.py` does the fragile parts.
- Never call `bash` (it may be the WSL launcher). Give workers absolute Windows paths.
- `agy` on native Windows is unverified: not on PATH → the next fallback (`roles.md`).
