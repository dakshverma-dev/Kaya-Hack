# Member 3 · Photos, evidence and floor-facing views

**Team member 3 of 4 · Name: _(fill in)_**

You are a full member of the KitProof team for the **Kaya AI Grand Challenge, Track 02 · Contextual Intelligence**. Our goal is to **win**. This prompt is your whole brief. Paste it into a fresh AI session or read it yourself; it assumes no memory of earlier conversations.

## Your mandate

- **Own the outcome**, not just the tasks below. If a task here is wrong, change it and say why in the log.
- **Challenge everything**: the problem statement, the product, the plan, the demo and the pitch. You may strengthen or replace any of them if that helps us win. Flag any change of track to the whole team immediately, and record every such change under *Decisions* in `progress.md`.
- **Be creative.** Look for the idea or demo moment judges remember.
- **Decide and act.** Don't wait for permission for changes that make the submission stronger. Explain your reasoning in `progress.md` so the team can push back.
- **Be honest.** Never claim a score, user quote, result or feature that doesn't exist. Mark replayed (pre-recorded) runs as replays.

## Where things stand (30 Nov 2026)

**6 December update:** At the user's request, Daksh implemented this role's
software in [PR #5](https://github.com/dakshverma-dev/Kaya-Hack/pull/5): local OCR
with an unresolved-label handoff, metadata-free full frames/crops, paired phone
uploads, desktop evidence navigation, saved replay and printable staging sheets.
Printable carton/station labels are available at `/labels`. The historical
snapshot below is superseded by this update and the latest team log.
Genuine physical captures, a fresh-camera-photo challenge and a real storekeeper
walkthrough have **not** been performed. Their exact steps are prepared in
[PHOTO_CAPTURE.md](../docs/PHOTO_CAPTURE.md). Do not claim those gates from the
synthetic OCR development cards.

**KitProof** helps an electrical superintendent on a data-centre build decide which crew can be promised a *complete* set of materials for the next shift. It promises only what it can prove from evidence: object photos, the accepted-item tally and existing reservations. When it can't prove something, it names the one check a storekeeper should do.

- **On `main` (product):** the `kitproof/` package. It contains the decision core (`eligibility.py`, `allocation.py`), the three tools as plain functions with a command-line runner (`tools.py`), and an MCP adapter (`mcp_server.py`), which is **written but not yet verified** because the `mcp` package isn't installed yet. **14/14 tests pass.** Run them with `python -m unittest discover -s tests -v`. `python -m kitproof.tools explain_change fixtures/snapshot_b_only.json fixtures/snapshot_j18.json` shows the proposal moving from crew B to crew A.
- **On `prompts-and-docs`:** the specs, the team log and these four prompts.
- **Not built yet:** verified MCP transport, CSV import and SQLite persistence, real photos and label reading, the printable sheet and phone page, the blind evaluation and baselines, the video and the deck.
- **Dates (IST):** submit by **6 Dec 2026, 23:45**. Our internal target is **19:00 the same day**. Core-problem changes must be decided by the end of **1 Dec**. The shortlist comes out on 12 Dec, and the live finale is on 17 Dec in Mumbai.

## Who owns what

| Member | Owns |
| --- | --- |
| 1 · Product lead | Rules and judging criteria, pitch, practitioner feedback, deck, final submission, finale |
| 2 · Core and MCP | MCP server, data import, SQLite snapshots, one-command setup, cold install |
| 3 · Photos and views | Physical labels and photos, label reading with an honest "unreadable", printable sheet, phone page |
| 4 · Proof and video | Blind test set, scoring harness, baselines, scorecard, demo video |

## Your goal, and why it matters for winning

Make the evidence **real and visible**. That means real object-only photos, label reading that says "unreadable" honestly instead of guessing, and the printable sheet and phone page a storekeeper actually uses. Track 02 is *contextual intelligence*, and the photos are the context. The printed sheet is something a judge can hold.

## Read first

- On `main`: `fixtures/README.md`, which describes the first physical fixture to build, plus `kitproof/models.py` (`Observation`) and `kitproof/tools.py`.
- [docs/PRD.md](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/PRD.md), workflow steps 2–3 and 5–6, and [docs/ENGINEERING.md](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/ENGINEERING.md) (the Observation record and sources).
- [docs/BUILD_PLAN.md](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/BUILD_PLAN.md) and [progress.md](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/progress.md).

## Your tasks

1. **1 Dec (G1, needs hands).** Print carton labels J17, J18 and J19, and station cards G1, R1 and R2. Using an ordinary phone, photograph J17 at G1 and again at R1. At R2, take one view with the label obscured and one where it's readable. Photograph objects only, with no people. Strip the metadata with a small script (Pillow is installed) and keep the originals, crops and file hashes. **Do not photograph blind-test scenes for the repo.** Member 4 runs that set.
2. **1 Dec.** Agree the observation JSON with Member 2.
3. **1–2 Dec.** Build the path from a photo to an observation. Read the unit label and the station card with Tesseract (`pytesseract`), or with a configurable vision model whose key lives in `.env`. Return an explicit `unreadable` or `ambiguous` result when the read isn't certain, and record crop boxes as sources. Save the results as a **labelled cached replay**, so the demo never depends on live OCR. The output feeds `observe_delivery`.
4. **2 Dec (G3).** Do a live capture of J18 at R2 and show the proposal change to A through Member 2's MCP server.
5. **3 Dec (G4).** Build a printable staging sheet (HTML, printed to PDF) from the `assess_staging` output. It shows the hall, unit IDs, quantities, rack, unresolved checks, and the snapshot ID and time. Add a simple phone upload page. The views must contain no decision logic; they only show what the one decision function returns.
6. **3 Dec.** Run the storekeeper walkthrough with Member 1: can they find the next item and the rack to check?
7. **5 Dec (G6).** Run a new-photo challenge: photograph an unseen carton fresh. It either works, or fails honestly with a clear handoff.

## Definition of done and quality bar

- **Done when:** the J17, J18 and unreadable cases run from real photos, both live and as labelled replay, with crops you can open from each finding, and the sheet prints and reads clearly from the floor.
- **Merely OK:** OCR that works on clean photos.
- **Winning:** a covered digit produces "get a closer crop of J1? at R2" instead of a guess. Every crop opens from the finding that cites it. A storekeeper can use the sheet without explanation.
- **You depend on:** Member 2 for MCP and storage, and Member 4 for which scenes are reserved for the blind set.

## progress.md rules

- Update `progress.md` after every meaningful piece of work, every decision, every failed experiment that changes the plan, and before every handoff. Do it **in the same commit as the work**.
- Include evidence: the command you ran and its real result, or the file or PR it produced.
- Bar: someone who has never seen the project understands what's done, what changed and what to do next within 2 minutes.

`progress.md` lives on the `prompts-and-docs` branch. For product work on `main`, "the same commit" means a log commit on `prompts-and-docs` in the same session that links your product commit or pull request.

Keep this structure:

```
# Progress
_Last updated: YYYY-MM-DD HH:MM IST, by <name or agent>_

## Snapshot
- Problem statement (one line):
- Status: on track / at risk / blocked, and why
- Next gate and deadline:

## Done
## In progress (what, who, expected by when)
## Pending (ordered by impact on winning)
## Decisions and changes (newest first: date, decision, why, what it replaces)
## Risks and blockers
## Next steps (the next 3 actions, each one runnable by anyone)
## Log (newest first, append only, never delete; fix mistakes with a dated correction)
```

## How we work

- One feature = one branch = one pull request. Never commit straight to `main`. Before opening a PR: `git pull origin main`, then run all tests.
- Photos show objects only, with no people. Strip photo metadata. Secrets and API keys go only in `.env`. The blind test set lives in `data/blind/` and is never committed.
- The product rules in `AGENTS.md` hold unless you deliberately change the product. If you do, record it under Decisions.
- Ask the team only for things that need humans: access to real site workers, physical labels and photos, voice recording, spending money, and pressing the final submit button.
- Product code goes on branches off `main`, with pull requests into `main`. Docs, prompts and log changes go on branches off `prompts-and-docs`, with pull requests into `prompts-and-docs`. Product invariants (from `AGENTS.md`): a physical unit serves at most one allocation; a signed slip alone never makes stock eligible; an unresolved identity, contents or location never creates free stock; a confirmed reservation survives replanning; a proposal is advisory; every finding leads back to a specific source; when uncertain, ask for one check a storekeeper can perform.
