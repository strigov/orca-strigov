# Tests: what to write, what to run, when to build

## What to write

- One test for the main path of each criterion of new behaviour, one for each refusal or permission a criterion names. It compares every value the criterion names, not just that something came back.
- A new endpoint, job or query gets one test through its real entry point with the real database or service the project already uses in tests, before any edge case. A mock there proves nothing.
- A fixed bug gets one test that reproduces it.
- Races, failures in the middle and unusual orders of events: only where money or data can be lost for good or leak outside.
- Extend an existing test file and its fixtures. No new test framework, no test for a test helper, no mutation runs, no copies of the application.
- Never test the wording of documents, plans or source code, configuration text, or a state the real interface cannot produce.
- Tests are fast: no real waiting, no network. A test slower than about 10 seconds stays out of the default suite; name it in the report as a release check.
- Test code more than twice the size of the working code is a sign of too many cases: keep the ones a user would notice.
- Change an old test only if the behaviour it checks has changed, and say why. Never loosen a check, a reference value or a timeout to get green.

## What to run

| moment | what runs |
|---|---|
| while writing | the test you are writing |
| phase ready | the tests of the changed modules and of their direct users, the type check of the touched package |
| after a fix | what was red and what the fix touches |
| the whole plan ready | full suite and build, once |
| release, or the user asks | full suite and build; for a release also packaging and slow suites |

- Choose by the change, with what the project has: name the test files, or `vitest related --run <files>`, `jest --findRelatedTests <files>`, `pytest <files>`, `cargo test -p <crate>`, `go test ./<pkg>/...`, `pnpm --filter "...[<base sha>]" test`.
- Selection does not see a changed schema, configuration, generated code or a file read at run time: name the affected tests by hand.
- A green result stands until the files it covers change. Do not repeat it on the same tree. The only exception is the coordinator's own run of `verify`.
- Report how many tests ran. Zero is not a pass, even with exit code 0.
- One suite at a time on a shared database or port.

## CI, only when the task is about it

- Push to a branch: lint, types and tests of the changed parts. A new push cancels the old run.
- Before the merge: the full suite and the build, once. After the merge nothing again if the same tree has passed.
- Release tag or a manual start: build once, test that artifact, publish that artifact; slow suites here or at night.
- A required check has no `paths` filter on the workflow, or it stays pending forever: filter by job and require one summary job that always runs and fails if any job failed or was cancelled.
- Git hooks: format and lint of the staged files only, no tests.
- Cache dependencies by the lock file. Do not add a monorepo tool only for this.
