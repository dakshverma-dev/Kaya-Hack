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

**MCP interface v0 (target contract).** Every response has schema version, snapshot where applicable, findings, source references, evidence score per finding and review requests. Scope all IDs by project.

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

## Implemented interface · Member 2, 2 December 2026

The photo boundary and views added in [PR #5](https://github.com/dakshverma-dev/Kaya-Hack/pull/5)
are described in [the Member 2/3 handoff](PHOTO_CAPTURE.md). They use the same
stored observation contract and decision service documented below. OCR runs
locally before registration; it never supplies contents acceptance. The
`photo_start` seed snapshot has no typed carton sightings, allowing a complete
image-reading demonstration without preloading J17/J18 readiness. Genuine
camera and practitioner trials remain explicitly unverified.

[Product PR #2](https://github.com/dakshverma-dev/Kaya-Hack/pull/2) implements the stored-project core and MCP transport with `mcp==2.3.0`, `mcp.server.MCPServer` and typed structured outputs. The following specifies the actual interface; the photo extractor and views remain Member 3's work.

- `observe_delivery(project, snapshot, observation)`: `snapshot` is the base snapshot ID; the reading has `event_id`, nullable `unit_id`, `station`, `image_hash`, integer `time`, `evidence_quality` (`legible`, `unreadable`, `ambiguous`) and `source`. A local upload adapter archives the crop with `Store.register_observation(project, reading, crop_path)` and assigns the source. This is an explicit photo-reading handoff, not an MCP tool that performs OCR. Caller-supplied acceptance is rejected; the tool derives item, acceptance and tally references from the snapshot's current tally. It returns a new immutable snapshot ID, findings and review requests.
- `assess_staging(project, snapshot, requested_packages=None)`: returns the simultaneous proposal, evidence-backed physical picks (unit/item/quantity/station), per-hall status/gaps, single-hall alternatives, consequential ties, next check, snapshot ID, effective project tick and BOM revisions. Optional package IDs are hall IDs in this scope; reservations to other halls still constrain the pool. Tied best plans require human choice and do not produce an arbitrary promise. Assessment never writes a reservation.
- `explain_change(project, old_snapshot, new_snapshot)`: accepts project-scoped snapshot IDs, returns old/new decisions, eligibility gains/losses, changed findings, policy/reservation/location changes and cited sources. Old snapshots remain reproducible.
- `resolve_source(project, reference)`: resolves a hashed CSV record or archived asset. Rows include the filename, original file hash, logical record number and parsed fields. A row with a crop includes `asset_ref`; resolving it returns filename/hash/base64 bytes. References never cross projects. Missing records return structured `error.code` plus a repair check.

The original three plain JSON functions remain available to the evaluation harness. In MCP calls, `snapshot` may be the original JSON object, and `old_snapshot`/`new_snapshot` may both be JSON objects. This is caller-prepared replay and does not claim stored source verification. All findings retain a textual `confidence_basis`; no probability is claimed.

CSV input is one complete active revision of `bom.csv`, `slip.csv`, `tally.csv`, `schedule.csv`, `reservations.csv`, `observations.csv` and `events.csv`. The product README defines the exact headers. Every hall's complete BOM includes its rail line; nested requirements map hall → item → count, while original integer requirements mean item C. Units are indivisible one-item kits. Tally quantities other than one need review. Equal schedule ranks form priority groups. Reimports reject dropped reservation owners or stock-event history; changed readings under an existing event ID fail atomically. A source pointer may change with a file revision while the physical reading stays fixed.

Snapshot IDs hash canonical project inputs, source revisions and policy. Event identity is project-scoped; duplicate replay does not add stock. Only trusted import/fixture code assembles complete revisions; public observation calls append sourced readings, never commitments. `python -m kitproof.seed` sets up the labelled synthetic replay; `python -m kitproof.mcp_smoke` verifies a real external stdio client. Exact installation and client configuration live in the product README. This is not a claim of real photographs, live inference or a completed full-team release freeze.


## Evidence completeness · 6 December 2026

The product now returns an explicit root `confidence` object, per-finding `confidence_score` and `evidence_checks`. Each finding scores the proportion of completed identity, accepted-contents and undisputed-current-location checks. The root averages finding scores and zero for each unknown-ID observation. This is evidence completeness out of 100, with `calibrated_probability: false`; it never overrides holds, reservations or BOM/allocation rules. Source resolution separately uses `source_integrity` for SHA-256 agreement with archived bytes, not source truth. Structured missing-data errors return a zero evidence score and human repair check. The app displays the same definitions.


## Browser setup and workflow · 6 December 2026

PR #9 adds `POST /api/import` with `{project, files}`. `files` must contain exactly bom.csv, tally.csv, slip.csv, schedule.csv, reservations.csv, observations.csv and events.csv, each UTF-8 text under 1 MB. Same-origin pairing remains required. The endpoint writes only those fixed filenames into a temporary directory and delegates to `Store.import_csv`; source bytes are archived before cleanup. Confirmed reservations and event-history checks are unchanged. The sample project cannot be replaced through this endpoint. External image assets referenced inside CSVs are not part of this browser import; photos are added through the separate capture flow.

`GET /api/records-template` returns blank headers in a ZIP. `GET /api/sample-photo` serves only four whitelisted synthetic cards for the walkthrough. `/api/state` now also returns the current saved records and readable source labels. Priority groups retain their order and ties. The app has plan/evidence/records views, searchable sources, saved version selection and an in-app workflow explanation.

Crew quantity indicators count eligible physical units of each required item while excluding units reserved to other crews. They describe material coverage; only the existing service's simultaneous proposal marks a crew ready. No allocation decision is made by the interface.
