# Working in this repository

Read the [current status](progress.md), [PRD](docs/PRD.md) and relevant [build gate](docs/BUILD_PLAN.md) before starting. Work is picked up from shared gates. There are no standing individual assignments.

## Keep the team in sync

- After each meaningful work session, change of behaviour, verified milestone, failed experiment that affects the plan, blocker, scope decision or handoff, **update `progress.md` in the same change** (the single team log; `WHATS_HAPPENING.md` is now only a pointer to it). Routine formatting can be grouped into the next meaningful entry.
- Refresh the dated snapshot at the top. Append a dated entry with what changed, the evidence (command, result, file or PR), open issues and the next reproducible step. Record partial results honestly. Anyone returning should know exactly what to try.
- Before merging parallel work, read the latest log and preserve both entries. Keep historical entries append-only; correct a mistaken entry with a dated correction. Keep implementation detail in the canonical spec it changes.
- Treat [PRD](docs/PRD.md) as the source of product behaviour, [engineering](docs/ENGINEERING.md) as the interface, [evaluation](docs/EVALUATION.md) as acceptance. If two disagree, record the conflict and resolve it in the relevant documents and example together. A new idea can be parked in status; changing the agreed track, user or core decision requires an explicit team decision recorded there.
- Before handoff, rerun the checks affected by the change, include their results and distinguish live inference from replay. For photo or allocation changes exercise a duplicate, an ambiguous observation and a prior reservation. Link to the smallest reproducible input.
- Publish only self-prepared or permissioned data with provenance. Use object-only photos; strip metadata that identifies a person or their location. Keep secrets, private customer records and blind answer keys used for an active evaluation out of this public repository.

## Product invariants

A physical unit can serve at most one allocation. A signed delivery slip alone never makes stock eligible. An unresolved identity, contents or current location never creates free stock. A confirmed reservation survives replanning. A proposal is advisory. Every material finding must lead back to a specific source. When uncertain, ask for one check a storekeeper can perform.
