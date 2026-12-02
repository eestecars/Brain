# How we work

## Language

Code, comments, commit messages, documentation and pull requests: **English**.
Daily chat: Serbian.

## Branches

- `master` — always working. Only merge through a pull request.
- `feature/<area>-<short-name>` — new work, e.g. `feature/camera-lane-detect`.
- `fix/<short-name>` — bug fixes.
- `docs/<short-name>` — documentation only.

Keep branches short-lived. Rebase on `master` before opening a pull request.

## Commits

Format: `<area>: <what changed>`

```
camera: subscribe to image queue and log frame size
control: add PID on lateral error
docs: add first boot checklist
```

One logical change per commit. If a commit message needs "and", split it.

## Pull requests

Every pull request needs **one review** from someone who did not write the code.
The reviewer checks: it runs, it is readable, it does not break the main flow.
Use the template in `.github/pull_request_template.md`.

## Definition of done

A task is done when it **runs on the car or in the simulator** — not when the code is written.
Every pull request states where it was tested and what was observed.

## Reports and videos

Status lines for the report are collected every evening in `Project status/`.
Keep them factual: what worked, what did not, what is next. Numbers beat adjectives.

## Safety

- Always keep one hand on the stop switch during tests.
- Never test with the car on a table or near a staircase.
- Battery disconnected while soldering or rewiring.
