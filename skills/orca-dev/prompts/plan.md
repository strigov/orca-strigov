# Write the plan

Inputs: REPO; SPEC; PLAN, the file to write.

Write only PLAN. No code, no commits. Read `tests.md` next to this file first.

```yaml
---
spec: docs/specs/{date}-{slug}.md
status: active
phases:
  - id: F1
    title: {short title}
    covers: [AC1, AC2]
    verify:
      - {command that fails when this phase's code is wrong}
    status: pending
final:
  - {full test suite}
  - {build}
clean:
  - {command that removes what the setup created}
---
```

Body: one `## F1: {title}` per phase: what to do, in which files, which criteria to test and through which entry point. No ready code and no fixtures. If the checks need a setup (containers, migrations, install), describe it once at the top under `## Подготовка`.

- As few phases as possible, usually 1 to 5. A phase is one sitting of one worker, about 5 files and 300 lines of working code, and leaves the project working.
- Every criterion is covered; every phase covers something.
- `verify`: 1 to 3 commands, only the tests of what the phase changes and the type check of the touched package. Never the full suite, a whole package suite that takes minutes, a build, an install, `git diff` guards, or a grep for wording. A phase of documentation has `verify: []`.
- `final`: the full suite and the build, once for the whole plan. If the project has one script or CI job that does both, name only that.
- `clean`: removes by exact name what the setup and the checks create outside the repository: containers, volumes, test databases. Nothing that was there before, no `prune`. Usually `[]`.

A follow-up brings findings of the check: fix each one or answer `not fixed: {reason}`.

Report: `worker_done`, subject `DONE`; body: the phases with their criteria, the answers to findings. If the spec cannot be planned as written: `BLOCKED` and why.
