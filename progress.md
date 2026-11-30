# Progress
_Last updated: 2026-11-30 21:17 IST, by Claude (teammate agent)_

> This is KitProof's **single team log**. It replaces `WHATS_HAPPENING.md` (now a one-line pointer). Update it **in the same commit** as any meaningful work, decision, failed experiment, or handoff. Bar: a newcomer understands what's done, what changed and what to do next within 2 minutes.

## Snapshot
- **Problem statement (one line):** KitProof — the staging agent that will only promise an electrical crew a *complete* material kit when it can prove every unit from evidence, and tells the superintendent the one check that would change its answer.
- **Status:** **at risk.** The spec is strong and the 5-case fixture passes, but there is **no working product yet** (no MCP server, no OCR, no app, no test suite beyond the fixture). 6 days to deadline. Execution is the binding constraint.
- **Next gate and deadline:** G1 (external MCP client sees observation + assessment for J17, B-only) — target 30 Nov–1 Dec. Submission 6 Dec 23:45 IST; internal target 19:00 IST.

## Done
- Read full spec: PRD, ENGINEERING, EVALUATION, BUILD_PLAN, SUBMISSION, BMC, fixtures. (2026-11-30)
- Verified the allocation fixture: `python fixtures/check_example.py` → `5 example cases passed`. (2026-11-30)
- Strategy review completed; decision recorded: **strengthen, do not pivot** (see Decisions). (2026-11-30)
- Migrated the team log into this file; `WHATS_HAPPENING.md` reduced to a pointer; `AGENTS.md` and `README.md` updated to point here. (2026-11-30)
- Created the 4-prompt pack in `prompts/` so any teammate or fresh session can pick up a lane. (2026-11-30)

## In progress (what, who, expected by when)
- **Build vertical slice** — allocation engine (generalized from fixture) + typed models + test suite — Claude agent, target 1 Dec.

## Pending (ordered by impact on winning)
1. Reservation-aware **allocation engine** as real package code, with pytest suite covering the 8 EVALUATION cases. *(highest leverage: this is the product)*
2. **Three MCP tools** (`observe_delivery`, `assess_staging`, `explain_change`) on `mcp==2.3.0` (`MCPServer`), callable from an external client.
3. **Replayed photo → observation path** (OCR/vision configurable, explicit unreadable outcome). Replay-first; live capture is a bonus.
4. **Synthetic two-hall project seed** + one-command setup so the full chain runs from a clean checkout.
5. **Printable staging sheet** + phone upload view from the one decision function.
6. **Blind evaluation harness** + two baselines (single-prompt multimodal; slip-count allocator) + scorecard.
7. **Demo video (≤5 min), 8–10 slide deck, cold-install check.**

## Decisions and changes (newest first: date, decision, why, what it replaces)
- **2026-11-30 — Strengthen KitProof, do not pivot.** The problem statement is a strong Track 02 fit; the weak link is that nothing is built. Pivoting with 6 days and no code destroys the spec and buys nothing. Replaces any open question about changing the track/user. *Authorized by the team onboarding prompt, which is the explicit team decision AGENTS.md requires.*
- **2026-11-30 — Lead the narrative with the "honest agent" hook** ("won't promise a kit it can't prove; names the one check that would change its mind"). Most memorable differentiator and the clearest expression of "Contextual Intelligence." Sharpens the README one-liner; does not change the Round-1 build or user.
- **2026-11-30 — `progress.md` is the single team log.** Replaces `WHATS_HAPPENING.md` per the onboarding prompt.

## Risks and blockers
- **R1 — No working build (highest).** Mitigation: ship the vertical slice (engine + MCP + replay path) before polish; defer live OCR.
- **R2 — Demo doesn't land / domain too niche.** Mitigation: one crisp allocation-flip moment, printable sheet as a physical artifact, honest-agent framing, de-jargoned script.
- **R3 — Live vision fragility.** Mitigation: replay-first and marked as replay on screen; live capture never a dependency.
- **BLOCKER (info) — Official judging weights unverified.** The Devpost pages (`kaya-ai-grand-challenge.devpost.com` and /rules, /resources, /details/dates) return **HTTP 403** to automated fetch (checked 2026-11-30). We are reasoning from standard hackathon criteria + the existing docs. **A human should open these pages and confirm: exact judging weights, video length cap, team-size/eligibility, and whether MCP is required or merely rewarded.**

## Next steps (the next 3 actions, each one runnable by anyone)
1. `git checkout -b feat/allocation-engine`; scaffold `kitproof/` Python package with typed models + port `fixtures/check_example.py` logic into `kitproof/allocation.py`; add `tests/` covering all 8 EVALUATION cases; `pytest`.
2. Add the three MCP tools on `mcp==2.3.0` in `kitproof/mcp_server.py` wrapping the engine; document the external-client call in README.
3. Seed the synthetic two-hall project (SQLite) with a one-command `python -m kitproof.seed`; confirm `assess_staging` returns "B only" with evidence.

---

## Strategy review (2026-11-30, by Claude teammate agent)

### 1. Strongest and weakest parts, vs. judging criteria
> Official weights are **unverified** (pages 403). Assessed against the criteria a Track 02 "Contextual Intelligence" hackathon typically uses: *problem significance, use of contextual AI, technical execution/working demo, evidence of real validation, and presentation.*

**Strongest**
- **A real user with a real decision.** "Which crew can I promise a complete kit to for the next shift?" is concrete, consequential and ownable by a superintendent. Not a toy.
- **Genuine contextual intelligence.** The agent fuses heterogeneous context — object photos, a packing slip, an accepted-item tally, a BOM, existing reservations and a priority policy — into one defensible allocation. That is exactly the track's theme.
- **Trust discipline.** It abstains when evidence is missing, never lets a signed slip alone create stock, preserves confirmed reservations, and cites a source for every finding. "Knows what it doesn't know" is the single most judge-memorable behavior and we have it in the spec.
- **MCP-native and reproducible.** Three callable tools + a passing fixture + an evaluation protocol that resists cherry-picking.

**Weakest**
- **Nothing is built.** The biggest weakness by far. A beautiful spec scores poorly without a running demo.
- **Subtle wow-moment.** The payoff (allocation flips B→A when J18 is verified) is logically elegant but visually quiet. Needs staging to read on camera.
- **Jargon load.** "hall, kit, rail, laydown, tally" cost judges attention. The script must translate to plain language fast.
- **Live-OCR risk.** Real photo reads fail unpredictably; a live failure on stage would hurt.

### 2. Alternatives considered (honest comparison)
- **(A) Widen to "any trade's shift-kit readiness."** Same engine, broader market (plumbing, mechanical, not just electrical), easier for judges to grok. *Verdict: adopt the framing, not a rebuild.* Keep the electrical demo concrete; mention generality in the deck.
- **(B) Headline as "proof-carrying inventory — the agent that refuses to lie about stock."** Leads with the trust angle. More memorable than "staging proposal." *Verdict: adopt as the narrative hook.* No build change.
- **(C) True pivot to another domain (field-service van stock, hospital crash-cart, retail backroom).** *Verdict: reject.* Throws away a strong spec and a passing fixture for no execution gain with 6 days left. Same category of problem, strictly worse timing.

### 3. Decision
**Keep the KitProof core (user + engine + Track 02). Strengthen the narrative (honest-agent hook, de-jargoned, generality mentioned). Spend every available hour building the vertical slice.** The idea is good enough to win *if it works*; our job is to make it work and make the proof honest.

### 4. Three biggest risks and reduction
1. **No working build** → vertical slice first (engine → MCP → replay path → seed), polish last; cut live OCR before cutting evidence quality (per BUILD_PLAN "what to cut").
2. **Demo doesn't land** → single clear flip moment on camera, printable sheet handed to a judge, plain-language script, replay marked honestly.
3. **Live vision fragility** → replay-first, configurable model with an explicit unreadable outcome, live capture as bonus only.

### 5. Next 24 hours
Workspace migration + strategy + prompt pack (this commit) → allocation engine + tests → three MCP tools → synthetic seed + one-command run. Ship each as a small PR. Re-run the fixture and the new tests at each handoff and record results here.

---

## Log (newest first, append only, never delete; fix mistakes with a dated correction)

### 2026-11-30 · Teammate onboarding, strategy review, log migration, prompt pack
Changed: created `progress.md` as the single team log (migrated `WHATS_HAPPENING.md` content below); `WHATS_HAPPENING.md` reduced to a pointer; `AGENTS.md` and `README.md` updated to point here; added `prompts/01..04`. Recorded decision to **strengthen, not pivot**.
Checked: `python fixtures/check_example.py` → `5 example cases passed` (real output). Official Devpost pages → HTTP 403 on automated fetch, so judging weights remain unverified.
Open or blocked: judging weights/eligibility/video-length need a human to confirm from the live Devpost pages. No build exists yet.
Next reproducible step: `git checkout -b feat/allocation-engine` and port the fixture logic into a tested `kitproof/` package (see Next steps #1).

### 2026-11-29 · Team pack established (migrated from WHATS_HAPPENING.md)
Agreed the user, material-availability scope, original/revised proposals, preserved reservations, acceptance thresholds and submission gates. The worked example (`fixtures/README.md`) is the first reproducible check. Next step was G1 in the build plan.
Checked: five stock/reservation cases; `python3 fixtures/check_example.py` reruns them.
Open or blocked (as of 29 Nov): team roster/division, practitioner access, OCR/vision choice, model cost, tested runtime, blind scores, video and deck. No live agent or field-validation result claimed.
