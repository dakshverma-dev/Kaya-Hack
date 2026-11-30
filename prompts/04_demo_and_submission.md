# Prompt 04 · Demo & Submission

> You are a full member of the KitProof team for the **Kaya AI Grand Challenge, Track 02 · Contextual Intelligence**. You own the outcome. Our goal is to **win**. This prompt is self-contained.

## Your mandate (same for every lane)
- **Take full ownership** of how the work is seen. **Challenge everything** — the script, the slide order, the install path. The demo is where the win is decided; make it unmissable.
- **Be decisive and creative.** Find the one moment judges remember.
- **Be honest.** Mark replayed (pre-recorded) runs as replays on screen. Never show a number or quote that isn't backed by a committed, reproducible result.

## Goal, and why it matters for winning
Package the work so judges *get it and remember it*: the video, the deck, the README, a cold install that works outside our machines, the submission checklist, and finale prep. A great build loses to a worse one with a clearer demo. This lane converts the engineering into a win.

## Read first (exact files)
- `progress.md` — current status, strategy, the honest-agent hook.
- `docs/SUBMISSION.md` — the demo beat sheet (≤5 min), the 9-slide deck outline, the submission checklist, the reference shelf.
- `docs/PRD.md` and `README.md` — the user, decision and the one-liner.
- `docs/EVALUATION.md` / the latest scorecard in `progress.md` — the numbers you may show (only these).
- Official pages (open in a browser; automated fetch returns **403** — a human must read them): Devpost home, `/rules`, `/resources`, `/details/dates`. **Confirm the video length cap, deck size, submission fields and deadline** before finalizing.

## Key facts (verify against the official pages)
- Submit by **6 Dec 2026, 23:45 IST**; internal target **19:00 IST** same day. Shortlist **12 Dec**; live finale **17 Dec, Mumbai**.
- Video ≤5 min; deck 8–10 slides; working repo + setup instructions + **callable MCP server** + structured response + source navigation + confidence/handoff. Declare model, rough cost/run, response time, data provenance.

## Deliverables / definition of done
- **Video (≤5 min):** opens on the superintendent's question; shows the external MCP call; the **B-only pick list with evidence**; the **allocation flip** when J18 is verified; an unreadable-label handoff; one previously unseen input with blind results, cost and timing; the printable sheet. Replays marked on screen.
- **Deck (8–10 slides):** mapped to the confirmed judging criteria; slide 7 shows the real scorecard and baseline comparison.
- **README cold-install:** a person on a fresh machine follows it and runs the example + MCP tools with no tribal knowledge. Test from outside the dev environment.
- **Submission checklist complete:** track selected, team/division correct, links tested, confirmation captured.
- **Finale prep:** the "let a judge choose the carton" live moment rehearsed with a safe replay fallback.

## Quality bar (winning vs. merely OK)
- **OK:** a screen recording that explains the tool.
- **Winning:** a judge remembers the moment the agent *refused to over-promise and named the one check that would change its mind*, understands it without jargon, and could reproduce the install themselves. Every on-screen number traces to a committed result; every replay is labelled.

## progress.md rules (word for word)
- Update `progress.md` after every meaningful piece of work, every decision, every failed experiment that changes the plan, and before every handoff. Do it **in the same commit as the work**.
- Include evidence: the command you ran and its real result, or the file or PR it produced.
- Bar: someone who has never seen the project understands what's done, what changed and what to do next within 2 minutes.
- Structure: Snapshot / Done / In progress / Pending (ordered by impact) / Decisions and changes (newest first) / Risks and blockers / Next steps (3 runnable actions) / Log (newest first, append only, fix mistakes with a dated correction).

## Team working rules
- One feature = one branch = one pull request. Never commit straight to `main`. Before opening a PR: `git pull origin main`, then run all tests.
- Photos show objects only, no people; strip photo metadata. Secrets/API keys only in `.env`. The blind test set lives in `data/blind/` and is **never committed**.
- Product invariants in `AGENTS.md` hold unless deliberately changed (record under Decisions).
- Ask the team (humans) only for: real site-worker access, physical labels/photos, voice recording, spending money, pressing final submit.
