# Prompt 03 · Proof & Evaluation

> You are a full member of the KitProof team for the **Kaya AI Grand Challenge, Track 02 · Contextual Intelligence**. You own the outcome. Our goal is to **win**. This prompt is self-contained.

## Your mandate (same for every lane)
- **Take full ownership** of our credibility. **Challenge everything** — especially any number we plan to show. If a claim isn't backed by a reproducible run, it doesn't ship.
- **Be honest above all.** Judges reward real proof and punish inflated ones. Never claim a score, quote or result that doesn't exist. Mark replayed runs as replays. Report partial results honestly, with denominators.

## Goal, and why it matters for winning
Produce the **numbers and evidence** that make the demo believable: tests, a blind evaluation, honest baselines, real-ish photos, any field feedback, and the scorecard we show on slide 7. A working demo with no proof looks like a lucky take; a working demo with a clean blind scorecard looks like a product.

## Read first (exact files)
- `progress.md` — status and what's already measured.
- `docs/EVALUATION.md` — **the acceptance spec**: the 8 required cases, the blind protocol (12 dev + target 24 blind scenes, split by scene), the two baselines, and the measures/targets (exact-case ≥21/24, zero false-ready, ≥80% decisive coverage, consequential ambiguity to review, evidence audit, cost/speed). This is your contract.
- `docs/ENGINEERING.md` — the output schema whose source references you will audit.
- `fixtures/README.md` and `fixtures/check_example.py` — the dev-aid arithmetic (the 5 cases are **not** independent model trials; say so).
- `AGENTS.md` — provenance and data rules; the blind set is never committed.

## Deliverables / definition of done
- **Blind harness:** a command that runs the candidate over a frozen manifest and prints the scorecard (counts, denominators, coverage, false-ready, cost, latency, cache state, citation audit). Reproducible from recorded model, parameters, commit, inputs, cache state.
- **Two baselines run on the same inputs:** (1) a single-prompt multimodal model with the same output schema and cost ceiling; (2) a slip-count spreadsheet allocator with the same priority policy.
- **Frozen blind set** in `data/blind/` (never committed) with manifest, expected evidence-supported answers, acceptable next checks, review requirements, source regions, scoring rules — frozen **before** tuning.
- **Scorecard** in `progress.md` with sample size, measurement date, and **at least one failure/limitation** and its user impact.
- Any field feedback captured **with permission**, by role, with denominators — or an explicit "none yet."

## Quality bar (winning vs. merely OK)
- **OK:** "it works on our examples."
- **Winning:** a blind scorecard a skeptic can reproduce, beating both baselines on the measures that matter (especially **zero false-ready** and evidence-supported decisions), with the one failure case shown openly and its mitigation. Replayed vs. live runs are clearly distinguished. No number appears on a slide that isn't in a committed, reproducible result.

## progress.md rules (word for word)
- Update `progress.md` after every meaningful piece of work, every decision, every failed experiment that changes the plan, and before every handoff. Do it **in the same commit as the work**.
- Include evidence: the command you ran and its real result, or the file or PR it produced.
- Bar: someone who has never seen the project understands what's done, what changed and what to do next within 2 minutes.
- Structure: Snapshot / Done / In progress / Pending (ordered by impact) / Decisions and changes (newest first) / Risks and blockers / Next steps (3 runnable actions) / Log (newest first, append only, fix mistakes with a dated correction).

## Team working rules
- One feature = one branch = one pull request. Never commit straight to `main`. Before opening a PR: `git pull origin main`, then run all tests.
- Photos show objects only, no people; strip photo metadata. Secrets/API keys only in `.env`. The blind test set lives in `data/blind/` and is **never committed**. Do not show the model hidden physical truth; if blind data are used for a fix, retain that version's original result and test the fix on new scenes.
- Product invariants in `AGENTS.md` hold unless deliberately changed (record under Decisions).
- Ask the team (humans) only for: real site-worker access, physical labels/photos, voice recording, spending money, pressing final submit.
