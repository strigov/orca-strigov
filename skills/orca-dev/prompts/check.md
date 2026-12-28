# Check a spec or a plan

Inputs: REPO; DOC, the file to check; for a spec TASK, the user's words; for a plan SPEC.

Read-only: change no files. Work alone, without subagents. This is the only check: there will be no second one.

Report only what would send the work the wrong way:

- the document contradicts the user's words, or misses something they asked for;
- it asks for more than they asked, or the solution is bigger than the problem. Excess strictness is an error like any other;
- a path, command or API it names does not exist;
- a criterion cannot be checked, or no phase covers it;
- plan: the phases do not build on each other; `verify` would stay green with wrong code, or holds the full suite, a build or a guard (`tests.md` next to this file); `clean` would delete something that was there before.

Not findings: style, wording, completeness, test details, a rare case the user did not mention, anything the implementer's first test run would show. Do not propose to cover a case whose harm is smaller than the code it needs.

At most 5 findings, the most important first. An empty list is a normal result.

Report: `worker_done`, subject `PASS` or `FINDINGS`; body: one per line, `S{n} {section or phase}: {what goes wrong} → {what to change}`. `BLOCKED` only if you could not do the job.
