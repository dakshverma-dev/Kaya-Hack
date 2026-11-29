# Product requirements

## User and outcome

An electrical superintendent decides which data-hall crew can receive a complete material package before a shift. A storekeeper can verify what is physically in the laydown area. The superintendent needs an actionable pick list with hall, physical IDs, quantities, rack and unresolved checks. Readiness here covers materials for staging; authorisation for installation and other site constraints belong to the project team.

## Round 1 workflow

1. Load approved work-package material lists, order, packing slip, accepted-item tally, shift priorities and existing reservations. Keep their versions and as-of times.
2. Capture an object-only, ordinary phone photo with a unit label and station marker. Preserve the evidence reference and extract readable candidates.
3. Match each physical unit to its accepted contents and current location. Consolidate repeat sightings. Queue uncertain or conflicting observations.
4. Find a combination of **complete** packages using eligible stock. Respect reservations, maximise complete packages, then use the project’s documented priority. Show unresolved consequential ties to a person.
5. Return each hall’s status, alternatives where relevant, pickable unit IDs and evidence. Recommend the lowest-effort available check that could change the plan. Reassess after new evidence and show what changed.
6. Produce a printable staging sheet that can be inspected from the floor. Proposed picks leave the committed stock ledger untouched.

## Scope decisions

| In the accepted build | Deferred |
| --- | --- |
| Two halls, one electrical package family, project-supplied BOM and decision policy | Whole-site planning, general inventory platform, substitute-product engineering |
| Ordinary label text, rack marker, fresh phone upload, original and crop | Mandatory QR tags, new hardware, faces, worker tracking |
| Three callable MCP tools, source resolver, JSON and human review | Production ERP integration, ordering, automated crew dispatch |
| Existing reservations, holds, issues, duplicate handling, snapshot comparison | Full warehouse write-back or multi-site scheduling |

**Complete material list** means every required row for a hall has eligible units. The fixture pre-verifies dedicated rails so the disputed kit can be seen clearly. A real run must check every row. A carton’s outer identifier proves identity only; accepted contents and quantity require corroboration.

## Acceptance

Open [the evaluation protocol](EVALUATION.md). A feature is ready when it changes a named user decision or demonstrably improves its reliability. A layout improvement alone cannot satisfy a functional gate.
