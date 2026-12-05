# Acceptance and evaluation

## Cases every implementation must satisfy

| Change in the scene | Required observation or decision |
| --- | --- |
| Signed slip says three; no physical unit verified | Neither hall can be promised. Report unverified units. |
| Two photos of accepted J17 | One eligible unit. B only. Open both photos. |
| Fresh legible J18 at R2, same accepted item | Two eligible units. A or B is individually feasible. Propose A under the fixture priority. |
| B already owns J17; J18 is free | Preserve B. A has one free unit and needs two. |
| All three units verified | Both halls can be staged. No repeated unit in allocations. |
| Covered digit, unknown tally, sealed carton without contents evidence | Request a specific check where useful. No silent match or stock increment. |
| Equal-time conflicting locations, newer issue/hold, stale replay | Keep disputed or issued stock out. Replay cannot reverse a newer event. |
| Swap hall priority, revise a BOM line, or remove a verified rail | Recompute all affected decisions from source records. Keep the old snapshot explainable. |

## Blind protocol

Prepare 12 development scenes and target 24 independent blind scenes: six clean, six duplicates or splits, six ambiguous and six competing-demand cases. Split by entire staged scene, including all photos, angles and mutations. Vary labels, carton layout, phone and document formatting. Freeze manifest, expected **evidence-supported** answer, acceptable next checks, review requirement, source regions and scoring rules before tuning. Do not show the model hidden physical truth.

Compare the candidate with (1) a single-prompt multimodal model with the same inputs, output schema and cost ceiling and (2) a slip-count spreadsheet allocator with the same priority policy. Keep any manual timing study separate from the model benchmark. Reproduce from recorded model, parameters, commit, inputs and cache state.

| Measure | Target or reporting rule |
| --- | --- |
| Exact case decision | Target ≥21/24. A case passes when all halls match the approved answer, including required reviews. |
| False ready | Target zero falsely proposed halls. Count absolute errors and report denominator of ground-truth unavailable halls. |
| Decisive coverage | Target correct automatic decisions on ≥80% of independently resolvable scenes. Abstaining on a resolvable case is a miss. |
| Consequential ambiguity | Every such case goes to human review. Report numerator and denominator. |
| Evidence | Inspect each ready decision for support from the actual cited crop, tally, demand and policy. List missing or wrong references. |
| Cost and speed | Report live cost and latency by model and cache state, sample size and measurement date. Show one failure and how it affects the user. |

The example arithmetic is a development aid. Its five scenarios are **not** independent model trials. Report mutations separately. If blind data are used for a fix, retain that version’s original result and test the fix on new scenes. No score or pilot outcome is claimed in this starter pack.


## Completion-pass evidence · 6 December 2026

The scorer, slip-count baseline and 24 typed development scenes are integrated in product PR #7. A strict-schema local single-prompt Gemma baseline records every request/response and configuration. It receives the same typed snapshot but no images; it is a decision-level baseline, not a completed multimodal-photo comparison. Invalid output is a system failure, never a repaired decision. Hall denominators come from input requirements; invented promised hall IDs are separate exact misses. See [development results and retained failures](DEVELOPMENT_RESULTS.md) for counts, denominators, original outputs and limits.

The original private manifest was unavailable in this pass. No blind run or replacement set was made. `python -m kitproof.blind_eval data/blind/manifest.json` verifies its recorded fingerprint before inference and separates private rows from public aggregates. First-pass accuracy and second-pass repeated-call timing remain distinct. The blind and physical acceptance gates above are still open.
