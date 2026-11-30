# Progress
_Last updated: 2026-11-30 22:05 IST, by Claude (teammate agent)_

> This is KitProof's **single team log**. It replaces `WHATS_HAPPENING.md` (now a one-line pointer). Update it **in the same commit** as any meaningful work, decision, failed experiment, or handoff. Bar: a newcomer understands what's done, what changed and what to do next within 2 minutes.

## Snapshot
- **Problem statement (one line):** KitProof — the staging agent that will only promise an electrical crew a *complete* material kit when it can prove every unit from evidence, and tells the superintendent the one check that would change its answer.
- **Status:** **at risk, improving.** The **honest decision core + a callable tool/CLI layer now exist and are tested** (14/14 unit tests; the whole decision path runs end-to-end from the command line with zero dependencies, including the B→A demo flip). Still missing: verified MCP transport, photo/OCR path, SQLite persistence, blind eval, demo assets. 6 days to deadline. Execution remains the binding constraint.
- **Next gate and deadline:** G1 (external MCP client sees observation + assessment for J17, B-only) — target 30 Nov–1 Dec. Submission 6 Dec 23:45 IST; internal target 19:00 IST.

## Done
- Read full spec: PRD, ENGINEERING, EVALUATION, BUILD_PLAN, SUBMISSION, BMC, fixtures. (2026-11-30)
- Verified the allocation fixture: `python fixtures/check_example.py` → `5 example cases passed`. (2026-11-30)
- Strategy review completed; decision recorded: **strengthen, do not pivot** (see Decisions). (2026-11-30)
- Migrated the team log into this file; `WHATS_HAPPENING.md` reduced to a pointer; `AGENTS.md` and `README.md` updated to point here. (2026-11-30)
- Created the 4-prompt pack in `prompts/` so any teammate or fresh session can pick up a lane. (2026-11-30)
- **Built the decision core** (`kitproof/` package): `models.py`, `eligibility.py` (dedup, abstention, newer-event-wins), `allocation.py` (reservation-aware, configurable requirements + priority). (2026-11-30)
- **Built the tool/CLI layer** (`kitproof/tools.py`): the three tools (`observe_delivery`, `assess_staging`, `explain_change`) as transport-agnostic functions + a zero-dependency CLI, including a `next_useful_check` that simulates each pending check's impact on the plan. Sample snapshots in `fixtures/`. **14/14 `unittest` cases pass**; CLI verified to produce B-only and the B→A flip. Fixture still green. (2026-11-30)
- **Wrote the MCP binding** (`kitproof/mcp_server.py`) over the same functions — **unverified** (the `mcp` package is not installed here; marked clearly). (2026-11-30)

## In progress (what, who, expected by when)
- **Verify the MCP transport** — `pip install mcp==2.3.0`, run `python -m kitproof.mcp_server`, call from an external client — needs the package; target 1 Dec.

## Pending (ordered by impact on winning)
1. **Verify the MCP server** against `mcp==2.3.0` (`MCPServer`) and document the external-client invocation. The decision logic is done and tested; only the transport binding is unproven.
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
1. `pip install mcp==2.3.0`; run `python -m kitproof.mcp_server`; call `assess_staging` from an external MCP client; fix the registration API in `kitproof/mcp_server.py` to match the installed SDK; record the verified invocation in README + progress.md.
2. Add the replayed photo → observation path feeding `observe_delivery` (OCR/vision configurable, explicit `unreadable` outcome). Pillow is installed; Tesseract/pytesseract are not — install or use a cached-text replay.
3. Build the printable staging sheet + phone upload view from the one decision function (reuse `assess_staging` output).

**Run the current build:** `python -m unittest discover -s tests -v` (expect **14 OK**); `python fixtures/check_example.py` (expect 5 passed); `python -m kitproof.tools assess_staging fixtures/snapshot_b_only.json` (promises B); `python -m kitproof.tools explain_change fixtures/snapshot_b_only.json fixtures/snapshot_j18.json` (B→A).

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

### 2026-11-30 · Branches pushed for review (stacked PRs)
Changed: pushed `setup/progress-and-prompts`, `feat/allocation-engine`, `feat/tool-layer` to origin. They are **stacked**: each builds on the previous one, so the PRs target main ← setup ← allocation-engine ← tool-layer. **Merge in that order, and delete each branch on merge.** GitHub then retargets the next PR to `main`.
Checked: `git fetch origin` showed main unchanged at 6b9b0eb (no rebase needed). Before pushing: `python -m unittest discover -s tests` → `Ran 14 tests ... OK`; `python fixtures/check_example.py` → `5 example cases passed`.
Open or blocked: GitHub CLI (`gh`) is not installed on this machine, so the PRs are opened by hand from pre-filled compare links rather than by command. Install `gh` to script this in future.
Next reproducible step: review and merge PR 1, then PR 2, then PR 3.

### 2026-11-30 · Tool/CLI layer + MCP binding (feat/tool-layer)
Changed: added `kitproof/tools.py` (the three tools as pure functions over JSON snapshots + a zero-dependency CLI; `next_useful_check` simulates each pending check's effect on the plan and prefers one that changes it, per ENGINEERING). Added `kitproof/mcp_server.py` (thin MCP adapter, **unverified** — `mcp` not installed). Added `tests/test_tools.py` and sample snapshots `fixtures/snapshot_b_only.json`, `fixtures/snapshot_j18.json`. Documented the run commands in README.
Checked (real output): `python -m unittest discover -s tests -v` → `Ran 14 tests ... OK`. CLI `assess_staging fixtures/snapshot_b_only.json` → `promised_halls = ['B']`, `eligible = ['J17']`. CLI `explain_change b_only → j18` → `before ['B'], after ['A'], reason "J18 became eligible ...; proposal changed from ['B'] to ['A']"`.
Open or blocked: MCP transport unverified (needs `pip install mcp==2.3.0`); no photo/OCR path or persistence yet.
Next reproducible step: verify the MCP server (Next steps #1).

### 2026-11-30 · Decision core built and tested (feat/allocation-engine)
Changed: added the `kitproof/` package — `models.py` (typed records), `eligibility.py` (dedup by physical id; abstention for unverified/unreadable/contents-unverified/disputed-location; newer issue/hold wins; stale replay cannot move or revive a unit; requested checks), `allocation.py` (reservation-aware subset allocation, configurable requirements + priority, single-hall alternatives, human-tie flag). Added `tests/test_decision.py`.
Checked: `python -m unittest discover -s tests -v` → `Ran 10 tests ... OK` (real output), covering all 8 scene→decision cases in EVALUATION.md. `python fixtures/check_example.py` → `5 example cases passed`.
Open or blocked: no MCP wrapper, no photo path, no SQLite persistence yet (core is in-memory/pure). Live OCR deferred (replay-first).
Next reproducible step: wrap the core in the three MCP tools (Next steps #1).

### 2026-11-30 · Teammate onboarding, strategy review, log migration, prompt pack
Changed: created `progress.md` as the single team log (migrated `WHATS_HAPPENING.md` content below); `WHATS_HAPPENING.md` reduced to a pointer; `AGENTS.md` and `README.md` updated to point here; added `prompts/01..04`. Recorded decision to **strengthen, not pivot**.
Checked: `python fixtures/check_example.py` → `5 example cases passed` (real output). Official Devpost pages → HTTP 403 on automated fetch, so judging weights remain unverified.
Open or blocked: judging weights/eligibility/video-length need a human to confirm from the live Devpost pages. No build exists yet.
Next reproducible step: `git checkout -b feat/allocation-engine` and port the fixture logic into a tested `kitproof/` package (see Next steps #1).

### 2026-11-29 · Team pack established (migrated from WHATS_HAPPENING.md)
Agreed the user, material-availability scope, original/revised proposals, preserved reservations, acceptance thresholds and submission gates. The worked example (`fixtures/README.md`) is the first reproducible check. Next step was G1 in the build plan.
Checked: five stock/reservation cases; `python3 fixtures/check_example.py` reruns them.
Open or blocked (as of 29 Nov): team roster/division, practitioner access, OCR/vision choice, model cost, tested runtime, blind scores, video and deck. No live agent or field-validation result claimed.
