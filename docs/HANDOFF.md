# KitProof · final written handoff

## Current demo update · 6 December

The user reduced scope to a 1–2 hour demo pass. [Product PR #19](https://github.com/dakshverma-dev/Kaya-Hack/pull/19)
adds the Anthropic-reference field-notebook UI, source-linked shift briefing without
a model key, and a guided example with generated warehouse scenes. Generated images
are not real photos; the guided readings are reviewed transcriptions (`reviewed_demo`),
not successful OCR runs. Ordinary uploads still run the real reader. The historical
numbers below describe their original build/input/configuration, not this new replay.

Current verification: **138 tests pass on Windows and Ubuntu CI** (2 optional
Windows checks skipped, 1 on Ubuntu); external
stdio MCP and photo-to-MCP checks pass. Browser verifies B → duplicate B → A → covered
label A, source links, search, records, an actual OCR upload and responsive layouts.
The new Vercel project is `kitproof-field` in Daksh's account, with private Blob storage.
Its build is Ready; public access and full live acceptance were still pending at this
checkpoint. See the newest shared-log entry for the authoritative deployment status.

Explicit reservation cancellation, full Amber shortage exports and independent image
benchmarking were deferred. Physical/practitioner trials, the private blind set and
submission gates remain open. Video and PPT remain with the friend.

## Team

| Name | Affiliation | Status |
| --- | --- | --- |
| Daksh Verma | IIT Madras | Student |
| Srishti | IIT Madras | Student |
| Yash Shindel | IIT Madras | Student |
| Kartik Chilkoti | IIT Madras | Student |

Project: **KitProof**. Track: **02 · Contextual Intelligence**. Division: **Students**. The user confirmed these names and affiliations. Individual teammate-role mapping was not supplied.

## Submission copy

**Tagline:** Promise a crew a complete material kit only when the evidence supports it.

**Problem:** A signed delivery slip says three kits arrived, but the superintendent needs to know which crew has every material required for the next shift. A delivery claim, repeated photo or unclear label cannot establish ready stock.

**What it does:** KitProof combines accepted tallies, carton sightings, full material lists, shift priorities and existing reservations into an advisory pick list. Each physical unit can appear in one allocation. The user can open the crop, full frame and tally behind a pick. Missing evidence creates a specific storekeeper check. A new observation saves a new snapshot and explains the change; prior reservations stay protected.

**How it was built:** Python, SQLite, local Tesseract OCR, Pillow, Starlette/uvicorn, HTML/CSS/JavaScript and a real stdio MCP server using mcp 2.3.0. The app and MCP tools call the same decision service. Image metadata is removed; source hashes and crop coordinates are retained. The evidence-completeness score counts identity, contents and location checks and is explicitly not a probability.

**What works:** Duplicate J17 sightings count once; J18 at R2 changes the unreserved B proposal to A; B keeps J17 under its existing reservation. Unreadable labels do not create stock. Saved readings replay without another recognition call. Source navigation, phone layout and printable snapshot sheets work in the tested software flow.

**Validation:** 86 automated tests pass, and both external stdio MCP checks pass. The photo integration check performs actual OCR on explicitly synthetic test cards. The team's 24 typed development scenes give KitProof 24/24 exact decisions and 0/23 false-ready halls. Those are development results, not independent blind, camera or field accuracy. The configured local Gemma baseline gives 2/24; see the full recorded comparison before using any number.

**Models, cost and speed:** The application uses local Tesseract 5.5.3, English/PSM 11, conservative word threshold 85, plus deterministic allocation. It uses no paid recognition API. One synthetic OCR run measured about 0.22–0.36 seconds per image, including local process startup; not camera/network latency. Typed decision computation averaged 0.144 milliseconds on the first pass. Hardware/electricity are excluded from $0 API cost. Gemma 3 4B Q4_K_M is an evaluation-only baseline, about 10.15 seconds per first-pass typed request, with no API charge. It is not part of the app's runtime decision path.

**Challenges and learning:** A model's structurally valid output can still confuse a rack or carton with a crew. Records must be tied to physical identities, complete requirements and current events. Evidence hashes prove which bytes were stored, not that the source is true. Conservative handoff and preserved reservations are essential.

**Next:** Real carton photography under different lighting and angles; a storekeeper walkthrough; the original frozen private evaluation; then a limited package-level pilot. No practitioner, customer result, time saving or price validation exists yet.

**Data:** All committed sample records and OCR cards are self-prepared synthetic data. No confidential site records, real-person tracking or blind answer keys are included.

## Links and remaining submission steps

- Repository: https://github.com/dakshverma-dev/Kaya-Hack
- Product PR: https://github.com/dakshverma-dev/Kaya-Hack/pull/7
- Official requirements: https://kaya-ai-grand-challenge.devpost.com/
- Detailed results: docs/DEVELOPMENT_RESULTS.md on the prompts-and-docs branch.
- Run locally: follow the product README; `python -m kitproof.web --demo` opens a paired local app. A local URL is not a public deployment.

Daksh explicitly handed the video and PPT to his friend. Further media/deck authoring was stopped; no finished video or final deck is claimed. The friend must supply the final accessible links. The GitHub repository is currently private; arrange judge access or consciously publish a reviewed copy before submitting. No repository visibility change has been made. Fill the final links into Devpost, confirm eligibility/declarations and capture the submission confirmation. No submission is claimed yet.

Physical photo and practitioner gates remain open; use docs/PHOTO_CAPTURE.md for the prepared steps. The original blind set is unavailable; use the fingerprint-checking runner when recovered. Do not call the development score a blind result.


## Updated app workflow

The interface redesign is merged in PR #9. Start on **Shift plan** for the crew decision and exact material shortfall. Use **Project records** to inspect or import the seven CSVs, **Add carton photo** to preview and save a reading, **Carton evidence** to search/open its proof, and **Print pick list** to take the saved plan to the floor. **Try the sample workflow** starts at no carton sightings and supplies labelled synthetic cards to the real local reader. **How it works** explains the purpose and example in plain language. This remains a software demonstration; no new field-validation claim is made.
