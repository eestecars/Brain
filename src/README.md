# src

Our code lives here, inside the Brain project structure.

Rules:
- Do not modify Bosch-provided files unless necessary; if you must, note it in the pull request and in `monitoring/decisions.md`.
- One folder per component, e.g. `src/perception/lane/`, `src/planning/`, `src/control/`.
- Every component has a short `README.md`: what it does, its inputs, its outputs, how to run it alone.

Planned components (phase 1):

| Folder | What | Owner |
|---|---|---|
| `perception/lane/` | lane detection, lateral offset | Đorđe |
| `perception/signs/` | sign classification | Hana |
| `planning/` | state machine, behaviours | Aleksandar |
| `control/` | PID, pure pursuit | Anđela, Đorđe |
