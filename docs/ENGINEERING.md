# Engineering contract

## Data and interfaces

Use a small Python service, the MCP SDK, typed models and SQLite as the starting architecture. Serve a phone upload view, a desktop evidence view and a printable sheet from the same decision function. Native-text CSV/project records and local OCR are the first input paths. If crops need vision assistance, use a configurable model with an explicit unreadable outcome.

| Record | Minimum fields |
| --- | --- |
| Source | project, file ID/hash, version, page/row or photo box, capture/effective time |
| Requirement | work package, active revision, project item, required amount, unit, source |
| Tally | physical unit ID, accepted contents and quantity, acceptance/hold state, source |
| Observation | event ID, unit candidate, station candidate, image hash, crop, time, evidence quality |
| Stock event | observed/located, transferred, reserved, issued, quarantined or released; unit, package if applicable, evidence |
| Snapshot | project, revision IDs, latest included event, policy, time and decision inputs |

**MCP interface v0 (planned).** Every response has schema version, snapshot where applicable, findings, source references, evidence score per finding and review requests. Scope all IDs by project.

| Tool | Input | Output |
| --- | --- | --- |
| `observe_delivery` | project, asset reference, station, capture time | observation ID, candidate IDs, spans/crops, tally matches, uncertainty |
| `assess_staging` | project, snapshot, requested packages | proposed units by hall, statuses, gaps, competing plans, evidence, next useful check |
| `explain_change` | project, old/new snapshot IDs | changed findings, affected packages, before/after proposal, reason and cited events |

Example finding for an accepted one-unit tally and a legible rack observation:

```json
{"status":"located","unit_id":"J17","quantity":1,"station":"R1","evidence":["photo:rack1#label","tally:v1:row7"],"confidence":0.9,"confidence_basis":"legible ID, accepted tally and rack in frame"}
```

The score illustrates shape. Publish the score definition and observed performance before attaching probability language. Return a structured missing-source error or review status when input cannot be resolved.

## Stock and decisions

- Replayed events are idempotent. Different photos may refer to a single unit. Deduplicate at project + physical ID; distinct boxes of identical type can count separately. For initial scope a kit is an indivisible accepted unit.
- Only the most recent valid location is pickable. A late-uploaded older photo cannot move a box backwards in time. Conflicting equal-time locations, ambiguous IDs, holds and uncertain contents remove that unit from proposals until resolved.
- Enumerate feasible hall subsets for the demo. Allocate across every required line using permitted units, preserving quantity and reservation ownership. A reservation can contribute to its own hall. Exclude issued units and enforce one physical use across the proposal.
- Score feasible subsets by number of complete halls, then documented shift priority. Allow a human choice on unresolved material ties. Keep alternative feasible single-hall plans distinguishable from simultaneous commitments.
- Evaluate the plausible outcomes of each possible check. Prefer a check that changes a relevant feasible plan, using an explicit effort order for ties. A missing receipt is grounds to request verification, not evidence of loss.
- Resolve every source reference to the underlying row, page or crop. Store input revisions with the result. If reservation writes are implemented later, validate snapshot version atomically before committing, then recompute on conflict.

**Runnable targets once implemented:** one-command project setup, documented external MCP invocation, live phone upload, labelled cached replay and a blind-scoring command. The fixture checker available today is described in [the sample project](https://github.com/dakshverma-dev/Kaya-Hack/blob/main/fixtures/README.md) on `main`.
