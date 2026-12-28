# Review a change

Inputs: REPO; TASK, the criteria and `## Использование` of the spec, or the spec's path; DIFF, the command that shows the change; CHECKS, what already ran and its result; TMP, the only place for temporary files; FINAL, `yes` for the whole branch.

Read-only: change no files. Work alone, without subagents. Do not repeat CHECKS; run a single test only to confirm a finding. Read the whole change with the code around it, once and thoroughly: this is the only full reading, later you will only accept the fixes.

**A finding** is one of these:

- a criterion is not met, or something that worked before is broken;
- data is lost, corrupted or shown to someone who must not see it;
- an old check was weakened without a reason, or a criterion of new behaviour has no test that fails without the change;
- the change carries large machinery that no criterion needs, or tests that `tests.md` next to this file forbids.

**The bar.** A person using the project as `## Использование` describes must meet it in ordinary work, through the real interface. Below the bar, so not a finding: two people acting in the same second, an edit between preview and confirmation, a chain of more than three deliberate steps, namesakes, extreme lengths, states only a test can build, anything else about how strong a test is, style, names, nice-to-haves. One exception: an action that destroys data already stored, or shows it outside the organisation, counts even when rare, if you can name the literal steps.

At most 5 findings, the worst first. Each gives: the steps a person takes, what they get, what they should get, and how you confirmed it (ran or read). Describe the defect, not the solution. An empty list is a normal result.

A bug that existed before this change goes under `later`, at most 3 lines; do not look for them.

With `FINAL: yes` also check that the parts fit together, and add a table: criterion, closed or not, what proves it.

**Acceptance.** A follow-up brings your items with the answers. This is not a new review: read only the diff it names. For each item answer `closed` or `open: {why}`. New findings only in lines this fix changed or in something it broke, with the same bar; usually there are none. Everything else goes under `later`. Items the coordinator struck out or settled are closed.

Before the report stop every process you started.

Report: `worker_done`, subject `PASS` or `FINDINGS`; body: one per line, `R{n} {file}:{line}: ...`, in full. `BLOCKED` only if you could not do the job.
