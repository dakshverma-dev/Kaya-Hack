# Member 2/3 photo and view handoff

Software: [PR #5](https://github.com/dakshverma-dev/Kaya-Hack/pull/5), with the clearer workflow and browser import in [PR #9](https://github.com/dakshverma-dev/Kaya-Hack/pull/9).
The product README is the runnable setup reference. Daksh took Member 3's
software assignment at the user's request on 5 December; work continued into
6 December IST. No blind cases or answer keys were opened.

## What runs

- Metadata-free JPEG/PNG/WebP upload, EXIF orientation, bounded pixel crop,
  local Tesseract, an explicit preview and sourced unreadable/ambiguous handoff.
- A paired phone page and desktop staging board. Both display the existing
  decision service; they contain no stock or allocation rules.
- Archived full frame, crop, input hash, word boxes, OCR configuration, capture
  tick and any operator-checked rack, all scoped to the project.
- Immutable snapshots, change explanations, saved reading replay, source
  navigation and a printable staging sheet with physical picks and revisions.
- Printable J17/J18/J19 labels and G1/R1/R2 station cards at `/labels`.
- A real separate-process OCR-to-MCP smoke check using labelled synthetic cards.

The app has three views: **Shift plan**, **Carton evidence** and **Project records**. **Try the sample workflow** supplies synthetic cards to the real OCR path; a physical trial must use genuine camera photos instead. New project records can be imported in the app with the downloadable seven-file CSV template.

Run `python -m kitproof.web --demo`. Open the paired URL printed by the server.
For a phone on the same trusted network, add `--host 0.0.0.0` and open its printed
Phone URL. The native file input opens the phone camera or gallery. No public
deployment is required. Actual phone connectivity remains environment-dependent.

## Physical capture trial — prepared, not completed

Print `/labels` at 100% and attach the three carton labels to different objects.
Photograph objects only, with one unit label and its current rack card together.
The existing CSV records form a clearly staged project; they are not customer
records. Do not use the private blind shot list or blind labels for this trial.

1. Open **Version history** and choose **Start · no carton sightings**. Neither crew is ready. Only the dedicated rails have
   the preverified synthetic sightings; there are no typed carton sightings.
2. Capture J17 beside G1, then the same physical object beside R1. Use increasing
   **Capture order** values for genuine later captures. Preview each reading, inspect the
   crop and save it. J17 counts once, and B alone is proposed.
3. Cover a digit on J18 at R2. Save the unresolved observation. No extra shared
   kit appears. Open its source crop and the requested closer-photo check.
4. Uncover J18 and take a new photograph at R2. The accepted tally corroborates
   its contents; saving the reading should change the proposal from B to A.
   Open both snapshots and the change explanation.
5. In **Version history**, choose **B reservation protected** and reuse that saved J18 reading. B keeps J17 and the
   proposal remains B. A proposal itself never creates a reservation.
6. Replay the gate image after the rack image. Keep its original capture tick.
   The current rack must stay R1, and no unit may be counted twice.
7. Open a photo reading, its crop and its full frame. Open the accepted tally
   row separately. Print the exact saved snapshot and compare its units, racks
   and quantities with the board.

The system strips EXIF/GPS/XMP and stores a clean full frame, not the raw file
containing identifying metadata. The raw input hash remains for provenance.
If a rack is absent from the crop, a person may enter only a physically checked
rack; this is recorded explicitly. Conflicting rack evidence blocks application.

## Fresh-camera-photo challenge — not completed

Take a genuinely new image with a different angle or object layout. Record the
date, operator, device, lighting, capture tick, source and result. An unfamiliar
ID such as J42 must not create accepted contents without its own tally. A failed
or unclear read should produce a specific next check. Retain the initial failure
when making a later attempt. Do not tune on the private blind set.

`fixtures/photos/unknown-j42-r2.png` tests the unfamiliar-ID software behaviour;
it is not a completed physical challenge.

## Storekeeper walkthrough — not completed

Member 1 and an actual practitioner should use the printed sheet for a short
walkthrough. Ask: which crew can you stage, which physical carton would you pick,
which rack is it at, and what would you check next? Record the person's role,
the number of reviewers, their actual feedback and permission to quote. Keep any
matched manual timing trial separate from the model or decision benchmark.
No practitioner feedback has been collected in this implementation session.

## Model and replay declaration

Decision engine: deterministic Python; no generative model. OCR: Tesseract 5,
English, page segmentation 11, exact `J` plus 2–6 digits and `G`/`R` plus 1–4
digits, minimum word score 85. Scores are an unvalidated acceptance heuristic,
not probabilities. No fuzzy ID repair or forced tally matching. API inference
cost: zero; local CPU time is measured per image. The Windows installer is the
official 5.5.3 build, pinned by SHA-256 in `kitproof/setup_ocr.py`. Linux CI uses
the installed distribution build and records its actual version in smoke output.

Fresh OCR is labelled separately from cached replay. The development cards have
an explicit synthetic banner, and recognised card hashes are labelled
synthetic even if the caller selects uploaded photo. Perfect development-card
reads establish neither camera accuracy nor practitioner usability.

The Member 2/3 software checkpoint is separate from the final team code/model
freeze, Member 4's independent blind score, the video, the deck and submission.
