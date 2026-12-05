# Development evaluation · 6 December 2026

These are **team-authored typed development scenes**, not independent blind, physical-photo or field accuracy. No images were sent to the model baseline. This comparison is diagnostic, not evidence that the approach generalizes to unseen sites.

| Measure | KitProof | Slip count | Gemma 3 4B, one prompt |
| --- | --- | --- | --- |
| Exact decisions | 24/24 | 9/24 | 2/24 |
| False-ready real halls | 0/23 | 14/23 | 8/23 |
| Correct decisive cases | 17/17 | 9/17 | 2/17 |
| Ambiguous cases sent to review | 7/7 | 0/7 | 0/7 |
| Useful next check | 6/6 | 0/6 | 0/6 |
| Units without located evidence | 0 | 57 | 18 |
| Invented hall IDs | 0 | 0 | 28 |
| System failures | 0 | 0 | 0 |
| First-pass mean, milliseconds | 0.144 | 0.057 | 10,150.752 |
| Second-pass mean, milliseconds | 0.125 | 0.060 | 10,790.981 |
| Paid model API cost per call | $0 | $0 | $0 |

## Reproduce and audit

Product inference commit: `2f55bd7`. Scoring correction: `0ad0506d5370dd9a6151ee812dca253bf9f508ea`. Run began 6 Dec 2026 at 01:34:57 IST on Windows/Python 3.13.7 with an NVIDIA T600 4 GB. Public manifest fingerprint: `16055013184bff8b7ecab901c77f80efcaf97e96c59901de0837bf8f12adf227`.

```powershell
python -m kitproof.evaluate run data/dev/manifest.json --systems kitproof,slip_count,single_prompt --out .kitproof/development-results.json
```

The first pass supplies accuracy. The second repeats each call for timing; no response cache is used, but Ollama may reuse loaded weights and prompt prefixes. These are not individually cold-loaded calls. Decision-core timings exclude OCR, HTTP, MCP, network and image loading. Hardware and electricity are excluded from the $0 API cost.

Gemma `gemma3:4b`, 4.3B Q4_K_M, digest `a2af6cc3eb7fa8be8504abaf9b04e88f17a119ec3f04a3addf55f92841195f5a`. Temperature 0, seed 17, context 4096, output limit 768. Prompt SHA-256 `13bed157d2647ab5b5e729da0a0728832a23e0a6f5f0a7f3aab6819fa27e1909`; output-schema SHA-256 `6f893d1d1c97432faa8cce5f1ee2c913a79c7ea7af046af7ea73fd519c39750a`. One request per scene, no tools, no expected answers. A model with vision capability was used at the typed-decision level only. This is one small local model/configuration, not a comparison with all multimodal models.

The [aggregate and per-case scorecard](../evidence/development-2026-12-06.json) and [48 raw request/response records](../evidence/model-development-records-2026-12-06.json) preserve the evidence. Model text was not corrected using KitProof.

## Failures and scoring correction

The [first development adapter trial](../evidence/first-model-adapter-trial-2026-12-06.json) used JSON mode without a schema: all 24 first-pass responses failed the required shape. Its 0/24 is a protocol failure, not a reasoning-accuracy result. We retained it, added a strict output schema and ran the development comparison again. No blind data were involved.

The successful schema run often returned carton/rack IDs as promised hall IDs. This exposed a scoring bug: a system's `halls` object could change its false-ready denominator. The scorer now takes hall IDs from input requirements and counts invented IDs separately. The 48 saved outputs were rescored without further inference. The initial aggregate's 36/37 false-ready figure for the model is superseded by **8/23 real unavailable halls plus 28 invented hall IDs**. Both remain exact-decision misses. The candidate and slip-count outcomes are unchanged.

Example: the single-prompt model's first scene promised J17 and J18 as if they were crews; KitProof's answer was crew A. The slip-count baseline promises A on the duplicate-J17 scene even though only B has a complete kit. These errors could send a crew to work without its materials. KitProof's own main limitation is that its 24/24 is on its authors' development cases; unseen-site performance is not established.

The evidence audit checks whether each assigned unit has a located finding with at least one reference. It does not independently verify every cited reference or physical fact. The source viewer and synthetic integration tests verify stored provenance separately.

## Unperformed validation

The original private manifest was not available in the expected local project copies or connected Drive search. Its recorded freeze fingerprint is `3e77e6402ee07b091fd04fa6be70bf4ff4b67531018176bbff6f2fe062f32f44`; raw-file SHA-256 was logged as `800f5d7d2b55ddaee4454283f1d70d224ff2321582a2fb67ec3294004fe43283`. No private answers were opened and no replacement set was created.

`python -m kitproof.blind_eval data/blind/manifest.json` refuses a missing or mismatched file before inference and separates full private rows from public aggregates. A future blind run must freeze the final code/model first and keep accuracy on the first pass.

Real carton photos, a physical phone/network test, an independent manual timing study and a storekeeper walkthrough remain unperformed. Practitioner feedback: **none yet**. No time saving, willingness to pay or customer quote is claimed.
