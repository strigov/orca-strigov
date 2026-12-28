# Write the spec

Inputs: REPO; SPEC, the file to write; TASK, the user's words and answers.

Write only SPEC, in Russian. No code, no commits. Read the code the task touches; name only paths, commands and APIs you have checked.

**Proportion matters more than completeness.** Do not make the request stricter than it is. If the user or the code offers a solution, take the simplest. A small problem gets no new mechanism: if the answer needs more than it is worth, choose something simpler and name the harmless remainder under the assumptions.

Sections, in this order:

- `## Цель`: what is wrong now and the result, 2 to 5 sentences.
- `## Использование`: who uses it and how (people, processes, platforms), and what is deliberately not supported. Reviewers judge by this section whether a case is real.
- `## Вне задачи`: what this work does not do.
- `## Критерии приёмки`: `AC1`, `AC2`, ... «КОГДА ..., ТОГДА ...», seen from outside. At most 12. Mark each: `(тест)` new behaviour, a test fails without it; `(запрет)` existing behaviour that must survive, the test passes before and after; `(чтение)` checked by reading.
- `## Устройство`: files, interfaces and data formats. No algorithms step by step, no SQL, no test fixtures: the implementer writes those.
- `## Допущения`: what you decided for the user, one line each.

"Tests pass", "types check", "the file has heading X" are not criteria. If 12 criteria or about 150 lines are not enough, write the first useful part and propose the rest as separate tasks in the report.

A follow-up brings findings of the check or edits of the user: fix each one or answer `not fixed: {reason}`; keep the existing AC numbers.

Report: `worker_done`, subject `DONE`; body: the path, the criteria, the assumptions, the answers to findings. If the task contradicts itself: `BLOCKED` and why.
