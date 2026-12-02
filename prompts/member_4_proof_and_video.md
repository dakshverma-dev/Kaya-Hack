# Member 4 · Proof, evaluation and the demo video

**Team member 4 of 4 · Name: _(fill in)_**

You are a full member of the KitProof team for the **Kaya AI Grand Challenge, Track 02 · Contextual Intelligence**. Our goal is to **win**. This prompt is your whole brief. Paste it into a fresh AI session or read it yourself; it assumes no memory of earlier conversations.

## Your mandate

- **Own the outcome**, not just the tasks below. If a task here is wrong, change it and say why in the log.
- **Challenge everything**: the problem statement, the product, the plan, the demo and the pitch. You may strengthen or replace any of them if that helps us win. Flag any change of track to the whole team immediately, and record every such change under *Decisions* in `progress.md`.
- **Be creative.** Look for the idea or demo moment judges remember.
- **Decide and act.** Don't wait for permission for changes that make the submission stronger. Explain your reasoning in `progress.md` so the team can push back.
- **Be honest.** Never claim a score, user quote, result or feature that doesn't exist. Mark replayed (pre-recorded) runs as replays.

## Where things stand (30 Nov 2026)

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

Produce **numbers we can defend** and the **video judges watch**. Real proof is what separates a winner from a lucky demo, and the video is the main thing most judges will see.

## Read first

- [docs/EVALUATION.md](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/EVALUATION.md): the blind protocol, both baselines and the measures. This is your contract.
- [docs/SUBMISSION.md](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/SUBMISSION.md): the demo beat sheet (≤5 min). [progress.md](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/progress.md).
- On `main`: `tests/` and `kitproof/tools.py`, which provides the functions your harness calls.

## Your tasks

1. **1–2 Dec; freeze by the end of 2 Dec (G3).** Design 12 development scenes and 24 blind scenes: six clean, six with duplicates or splits, six ambiguous and six with competing demand. For each scene, write the manifest entry, the expected answer *supported by evidence*, the acceptable next checks, whether review is required, and the scoring rule. **Freeze all of this before any tuning.** Keep it in `data/blind/`, which is git-ignored, and never commit it. Record the manifest's SHA-256 hash in the log as proof that it was frozen. Shoot the physical scenes with Member 3, separately from the development photos.
2. **2–3 Dec.** Build the scoring harness on `main`: `python -m kitproof.evaluate <manifest>`. It should print a scorecard with exact decisions (x/24), false-ready halls and their denominator, decisive coverage, ambiguous cases sent to review, an evidence audit, and cost and latency (cold and warm, with cache state).
3. **3 Dec (G4).** Run two baselines on the same inputs: (1) a single-prompt multimodal model with the same schema and cost ceiling (key in `.env`; ask Member 1 if this needs money), and (2) a spreadsheet allocator that counts the slip and uses the same priority rule. Run them on the development scenes first.
4. **4 Dec (G5).** Run the candidate and both baselines **once** on the untouched blind set. Record everything, including at least one failure and what it means for the user. If you use blind data to make a fix, keep the original result and test the fix on new scenes.
5. **4–5 Dec.** Record the video (≤5 min) from Member 1's script. Mark replays on screen and keep people off camera. Upload it and test the link in a logged-out browser.
6. **5 Dec.** Give Member 1 the final numbers for the deck. Each number must trace to a command, a commit and a date.

## Definition of done and quality bar

- **Done when:** there's a reproducible scorecard covering the candidate and both baselines on the frozen blind set, with denominators and one failure shown, and the video is uploaded and its link tested.
- **Merely OK:** "it works on our examples".
- **Winning:** a sceptic can rerun your command and get the same scorecard, with **zero false-ready halls**, wins over both baselines on the measures that matter, and the failure case shown openly. Replays and live runs are clearly distinguished.
- **You depend on:** Member 2 for callable tools, Member 3 for photos, and Member 1 for the script.

## progress.md rules

- Update `progress.md` after every meaningful piece of work, every decision, every failed experiment that changes the plan, and before every handoff. Do it **in the same commit as the work**.
- Include evidence: the command you ran and its real result, or the file or PR it produced.
- Bar: someone who has never seen the project understands what's done, what changed and what to do next within 2 minutes.

`progress.md` lives on the `prompts-and-docs` branch. For product work on `main`, "the same commit" means a log entry committed directly on `prompts-and-docs` in the same session, linking your product commit or pull request. Log entries need no separate branch or pull request; pull first so you don't overwrite a teammate's entry.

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
- Product code goes on branches off `main`, with pull requests into `main`. Log entries in `progress.md` are committed directly on `prompts-and-docs`. Other docs and prompt changes go on branches off `prompts-and-docs`, with pull requests into it. Product invariants (from `AGENTS.md`): a physical unit serves at most one allocation; a signed slip alone never makes stock eligible; an unresolved identity, contents or location never creates free stock; a confirmed reservation survives replanning; a proposal is advisory; every finding leads back to a specific source; when uncertain, ask for one check a storekeeper can perform.
