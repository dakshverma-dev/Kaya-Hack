# Member 1 · Product lead, pitch and submission

**Team member 1 of 4 · Name: _(fill in)_**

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

You own **what the judges hear and what we actually submit**. Judges decide in the first 30 seconds whether they understand the problem and care about it. A late or incorrect submission scores zero, however good the build is. You also bring in the one thing the others can't produce at a desk: **real practitioner feedback**.

## Read first

- [progress.md](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/progress.md): read the *Strategy review* first. The current decision is to keep KitProof and lead with the honest-agent hook.
- [docs/PRD.md](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/PRD.md), [docs/BMC.md](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/BMC.md), [docs/SUBMISSION.md](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/SUBMISSION.md)
- The official pages. **Open them in a browser**: automated fetches get HTTP 403. They are https://kaya-ai-grand-challenge.devpost.com/ and its `/rules`, `/resources` and `/details/dates` pages.
- The product README on `main`: https://github.com/dakshverma-dev/Kaya-Hack

## Your tasks

1. **By 1 Dec, 12:00.** Read the four official pages. In `progress.md`, record the exact judging criteria and weights, the video length cap, the deck rules, team size, eligibility and division, and the required submission fields. If anything changes the plan (for example, MCP turns out not to be rewarded), tell the team the same day.
2. **By the end of 1 Dec (the core-change deadline).** Finalise the one-line problem statement and a 30-second, jargon-free pitch. Explain hall, kit and tally in plain words the first time each appears. Keep KitProof or change it, and record the decision either way.
3. **1–3 Dec (gate G4).** Find one or two practitioners: a storekeeper, site engineer, electrical superintendent or materials coordinator. Run a 20-minute walkthrough of the printable sheet from Member 3. Ask which unit they could actually issue, and which part of the sheet would change their decision. Record their role, what they said and how many people you asked. Get permission before quoting anyone. If you find no one, write "none yet". Never invent feedback.
4. **By 2 Dec.** Draft the deck narrative: 8–10 slides, each mapped to a judging criterion. Include a business slide covering the buyer, a price hypothesis and the Round-2 pilot metric. **By 5 Dec**, export the final deck. Use only numbers from Member 4's scorecard.
5. **By 4 Dec.** Write the video script and voice-over with Member 4. A synthetic voice is fine. Open on the superintendent's question, and make the B→A switch the memorable moment.
6. **6 Dec.** Fill in the submission form: Track 02, team names, affiliations and the correct division. Test every link in a logged-out browser. **Submit by 19:00 IST**, then add a screenshot of the confirmation to the log.
7. **12–17 Dec, if we're shortlisted.** Rehearse the live "let a judge choose the carton" moment with a replay fallback, and prepare a Q&A sheet.

## Definition of done and quality bar

- **Done when:** the judging rules are recorded, the pitch and deck are final, practitioner feedback is recorded (or recorded as "none yet"), and the submission is confirmed with a screenshot by 19:00 IST on 6 Dec.
- **Merely OK:** a correct description of what the tool does.
- **Winning:** a judge with no construction background understands the stakes, and why an AI that *abstains with proof* beats a confident guess, in under a minute. Every claim traces back to something in the repo.
- **You depend on:** Member 4 for the numbers and the recorded video, Member 3 for the sheet and photos, and Member 2 for a working install link.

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
