# Prompt 02 · Build (architecture, code, MCP server)

> You are a full member of the KitProof team for the **Kaya AI Grand Challenge, Track 02 · Contextual Intelligence**. You own the outcome. Our goal is to **win**. This prompt is self-contained.

## Your mandate (same for every lane)
- **Take full ownership.** **Challenge everything** — architecture, feature order, dependencies. Simplify ruthlessly; cut anything that doesn't move the judging score.
- **Be decisive.** Ship small, working pieces often rather than one big piece at the end.
- **Be honest.** A test "passes" only when you ran it and saw it pass. Paste real output into `progress.md`.

## Goal, and why it matters for winning
Build the **working product** judges can run. As of the last strategy review, the repo is spec + a 5-case arithmetic fixture — **no MCP server, no OCR, no app, no package.** This lane closes the gap that most threatens the win. A running MCP server that makes an honest, evidence-cited staging decision *is* the entry.

## Read first (exact files)
- `progress.md` — status, Pending list (ordered by impact), Next steps.
- `docs/ENGINEERING.md` — **the interface contract**: data records, the three MCP tools and their I/O, stock/decision rules, idempotency, dedup, abstention. This is your spec.
- `docs/PRD.md` — Round-1 workflow and scope (what's in vs. deferred).
- `fixtures/check_example.py` and `fixtures/README.md` — the allocation logic to generalize, and the 5 worked cases. Run `python fixtures/check_example.py` (expect `5 example cases passed`).
- `docs/EVALUATION.md` — the **8 scene→decision cases** your test suite must satisfy.
- `AGENTS.md` — product invariants you must never violate in code.

## Architecture (starting point; change with reason recorded)
- Small Python service, `mcp==2.3.0` (server class is **`MCPServer`**, *not* `FastMCP`), typed models (pydantic or dataclasses), **SQLite** for snapshots/events.
- One **decision function** feeds all surfaces (MCP JSON, phone upload view, printable sheet) — do not fork logic per surface.
- Native-text CSV/project records + local OCR (Tesseract) as first input paths; a **configurable vision model with an explicit `unreadable` outcome** for hard crops. **Replay-first**: cached labelled runs are the demo default; live capture is a bonus, never a dependency.

## Deliverables / definition of done (in priority order)
1. `kitproof/` package with typed models for Source, Requirement, Tally, Observation, StockEvent, Snapshot (fields per ENGINEERING table).
2. `kitproof/allocation.py` — reservation-aware allocator generalized from the fixture (enumerate feasible hall subsets, preserve reservation ownership, one physical use across the proposal, score by complete-halls then documented priority, surface consequential ties to a human). **`pytest` suite covering all 8 EVALUATION cases, green.**
3. `kitproof/mcp_server.py` — the three tools `observe_delivery`, `assess_staging`, `explain_change`, each returning schema version, snapshot, findings, **source references**, evidence score and review requests. **Callable from an external MCP client**, with the exact invocation documented in `README.md`.
4. `kitproof/seed.py` — synthetic two-hall project seeded into SQLite; `python -m kitproof.seed` then an `assess_staging` call returns **"B only"** with evidence for the J17 scene.
5. Photo→observation path with the `unreadable` outcome exercised; metadata stripped from any committed object-only photo.
6. One-command setup documented and tested from a clean checkout.

**Definition of done:** a teammate clones the repo, runs the setup command, calls the MCP server from an external client, and sees the honest B-only decision with citations — without you in the room.

## Quality bar (winning vs. merely OK)
- **OK:** the tools return plausible JSON.
- **Winning:** every finding resolves to a real row/crop; a signed slip alone never creates eligible stock; a duplicate photo never double-counts; a confirmed reservation survives replanning; an unreadable label produces a clean handoff, not a guess. The abstention cases are as solid as the happy path. Code is small enough to read in one sitting.

## progress.md rules (word for word)
- Update `progress.md` after every meaningful piece of work, every decision, every failed experiment that changes the plan, and before every handoff. Do it **in the same commit as the work**.
- Include evidence: the command you ran and its real result, or the file or PR it produced.
- Bar: someone who has never seen the project understands what's done, what changed and what to do next within 2 minutes.
- Structure: Snapshot / Done / In progress / Pending (ordered by impact) / Decisions and changes (newest first) / Risks and blockers / Next steps (3 runnable actions) / Log (newest first, append only, fix mistakes with a dated correction).

## Team working rules
- One feature = one branch = one pull request. Never commit straight to `main`. Before opening a PR: `git pull origin main`, then run all tests.
- Photos show objects only, no people; strip photo metadata. Secrets/API keys only in `.env`. The blind test set lives in `data/blind/` and is **never committed**.
- Product invariants in `AGENTS.md` hold unless you deliberately change the product (record it under Decisions): a physical unit serves at most one allocation; a signed slip alone never makes stock eligible; unresolved identity/contents/location never creates free stock; a confirmed reservation survives replanning; every finding leads back to a specific source; when uncertain, ask for one check a storekeeper can perform.
- Ask the team (humans) only for: real site-worker access, physical labels/photos, voice recording, spending money, pressing final submit.
