# Progress
_Last updated: 2026-12-02 15:54 IST, by Claude (teammate agent, helping Member 4)_

> This is KitProof's **single team log**, kept on the `prompts-and-docs` branch. Product code lives on `main`. Update this log after any meaningful work, decision, failed experiment or handoff. Docs work goes in the same commit. Product work gets a log commit here, in the same session, that links the product commit or PR. Bar: a newcomer understands what's done, what changed and what to do next within 2 minutes.

## Snapshot
- **Problem statement (one line):** KitProof is a staging agent. It promises an electrical crew a *complete* material kit only when it can prove every unit from evidence, and it tells the superintendent the one check that would change its answer.
- **Status:** **at risk, improving.** The decision core and a tool/command-line layer are built and tested on `main` (14/14 tests), and the B→A switch runs end to end. Still missing: verified MCP transport, data import and persistence, real photos, the printable sheet, the blind evaluation, and the video and deck. Work is now split across four owners (see below).
- **Next gate and deadline:** G1: an external MCP client sees the observation and assessment for J17 and returns "B only" (target 1 Dec). Judging rules confirmed by 1 Dec 12:00. Core-problem changes close at the end of 1 Dec. Submission: 6 Dec, 23:45 IST official, 19:00 IST internal target.

## Repository layout
- **`main`** is the product only: `kitproof/`, `tests/`, `fixtures/` (sample data), `README.md` (product and how to run it) and `AGENTS.md`.
- **`prompts-and-docs`** (this branch) holds `progress.md`, `docs/`, `prompts/` (one prompt per team member), `AGENTS.md`, a docs `README.md` and the `WHATS_HAPPENING.md` pointer.

## Done
- Read the full spec: PRD, ENGINEERING, EVALUATION, BUILD_PLAN, SUBMISSION, BMC and fixtures. (2026-11-30)
- Verified the allocation fixture: `python fixtures/check_example.py` → `5 example cases passed`. (2026-11-30)
- Completed the strategy review; the decision is to **strengthen, not pivot** (see Decisions). (2026-11-30)
- Moved the team log into this file. (2026-11-30)
- **Built the decision core** (`kitproof/`: `models.py`, `eligibility.py`, `allocation.py`). (2026-11-30)
- **Built the tool and command-line layer** (`kitproof/tools.py`): `observe_delivery`, `assess_staging`, `explain_change` and `next_useful_check`. **14/14 tests pass.** The command line shows "B only" and the B→A switch. (2026-11-30)
- **Wrote the MCP adapter** (`kitproof/mcp_server.py`). It is **unverified** because `mcp` isn't installed. (2026-11-30)
- **Restructured the repository:** product-only `main`, the `prompts-and-docs` branch, and one prompt per team member. (2026-11-30)

## In progress (what, who, expected by when)
Owners and dates come from the member prompts in `prompts/`. Each member writes their name in their prompt and in this section.
- **Member 1 (product lead):** confirm the judging rules (1 Dec 12:00); write the final pitch (end of 1 Dec).
- **Member 2 (core and MCP):** verify the MCP server with `mcp==2.3.0` and an external client (1 Dec, G1).
- **Member 3 (photos and views):** physical labels J17–J19, station cards and the first object-only photos (1 Dec, G1).
- **Member 4 (proof and video):** design and freeze the blind set (end of 2 Dec, G3). The scoring tool, the "trust the delivery note" baseline and 12 practice scenes are ready for review on `feat/evaluate`. The secret blind scenes and their answers are still to be written by Member 4 only.

## Pending (ordered by impact on winning)
1. **Verified MCP server** called from an external client (Member 2).
2. **Real photos → observations**, with an honest "unreadable" result and a labelled replay (Member 3).
3. **CSV import, SQLite snapshots and one-command seed**, so that every finding resolves to a row (Member 2).
4. **Blind set frozen before tuning, scoring harness and two baselines** (Member 4).
5. **Printable staging sheet and phone page** (Member 3).
6. **Practitioner walkthrough and feedback** (Member 1).
7. **Video (≤5 min), deck (8–10 slides), cold install, submission** (Members 4, 1 and 2).

## Decisions and changes (newest first: date, decision, why, what it replaces)
- **2026-12-02: log entries go directly onto `prompts-and-docs`, with no branch or PR (Option A, chosen by Member 4).** Since the split, every piece of product work needed two branches and two pull requests: one for the code on `main` and one for its log entry on `prompts-and-docs`. Now code still uses one branch and one PR into `main`, and the matching `progress.md` entry is committed directly on `prompts-and-docs` after `git pull`. Other docs and prompt edits still go through a PR. `main` stays product-only. This replaces the rule "never commit straight to either branch" for log entries only. `AGENTS.md` and all four member prompts are updated. Option B, moving `progress.md` back to `main`, was rejected to keep `main` product-only.
- **2026-11-30: one prompt per team member instead of one per work area.** At the team's request, the four area prompts (`prompts/01–04`) became `prompts/member_1..4_*.md`. Each member gets a full, self-contained brief with dated tasks and named dependencies on the others. This replaces AGENTS.md's "no standing individual assignments": each member now owns their prompt, and anyone may pick up unowned or blocked work after saying so in the log.
- **2026-11-30: split the repository into a product `main` and a `prompts-and-docs` branch.** The team wants `main` to hold only the product. `docs/`, `prompts/`, `progress.md` and `WHATS_HAPPENING.md` moved here. `AGENTS.md` sits on both branches and now uses absolute links. Product pull requests go into `main`, and docs pull requests go into `prompts-and-docs`. The log rule changed: for product work, the log entry is a commit on this branch in the same session that links the product change. The restructure was pushed directly at the team's explicit instruction; from now on every change goes through a PR. This replaces the single-branch layout and the stacked PRs (`setup/progress-and-prompts` ← `feat/allocation-engine` ← `feat/tool-layer`), whose commits are now on `main`.
- **2026-11-30: strengthen KitProof; do not pivot.** The problem statement fits Track 02 well; the weak link was that nothing was built. Pivoting with 6 days and no code would throw away the spec and buy nothing. This settles any open question about changing the track or user. *Authorised by the team onboarding prompt, which is the explicit team decision AGENTS.md requires.*
- **2026-11-30: lead the narrative with the "honest agent" hook:** it won't promise a kit it can't prove, and it names the one check that would change its mind. This is our most memorable differentiator. The Round-1 build and user stay the same.
- **2026-11-30: `progress.md` is the single team log.** It replaces `WHATS_HAPPENING.md`.

## Risks and blockers
- **R1: The build is incomplete (highest).** The decision core is done; the MCP transport, photos and persistence aren't. Mitigation: Member 2 and Member 3 hit G1 on 1 Dec. Cut live OCR before cutting evidence quality.
- **R2: The demo doesn't land, or the domain feels too niche.** Mitigation: one clear switch moment, the printed sheet, plain language (Member 1 and Member 4).
- **R3: Live vision is fragile.** Mitigation: replay first, marked as replay on screen.
- **Gap found by the practice set (for Member 2):** when a label is unreadable and no unit ID is known (practice scene `dev_08`), KitProof correctly flags review, but `next_useful_check` returns nothing. It only considers units with known IDs (`kitproof/tools.py: _next_useful_check`), so it never says "get a closer photo at R2". The expected answer was not changed to hide this.
- **R4 (new): Four owners, one log.** The log can fall out of sync, and the owners depend on each other. Mitigation: each prompt names its dependencies. Agree the observation JSON (Members 2 and 3) on 1 Dec. Everyone updates this log at least once a day.
- **BLOCKER (info): The official judging weights are unverified.** The Devpost pages return **HTTP 403** to automated fetches (checked 2026-11-30). **Member 1** must confirm them in a browser by 1 Dec 12:00.
- **Team roster and names:** not recorded yet. Each member fills in their prompt.

## Next steps (the next 3 actions, each one runnable by anyone)
1. Each member opens their prompt in `prompts/`, adds their name and posts "started" in *In progress*.
2. Member 1 reads the four official pages and records the judging criteria and weights here.
3. Member 2 runs `pip install mcp==2.3.0`, confirms the server API, fixes `kitproof/mcp_server.py` on a branch off `main`, and calls `assess_staging` from an external client.

**Run the product (on `main`):** `python -m unittest discover -s tests -v` (expect **14 OK**); `python fixtures/check_example.py` (expect 5 passed); `python -m kitproof.tools explain_change fixtures/snapshot_b_only.json fixtures/snapshot_j18.json` (B→A).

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

### 2026-12-02 · Log entries without a separate branch; feat/evaluate missing from GitHub
Changed: adopted the rule above in `AGENTS.md` (docs branch) and in `prompts/member_1..4_*.md`. The entry below (scoring tool) used to sit on its own branch, `log/evaluate`. It is now committed directly here, and that branch is deleted.
Found: `feat/evaluate` (commit `76ed336`: scoring tool, Baseline 2, 12 practice scenes, 20 tests) and `log/evaluate` were **deleted from GitHub** before being merged (`git fetch --prune` reported both as gone on 2026-12-02). The only copy of `feat/evaluate` is on Member 4's machine. It will be pushed again with Member 4's approval, and a PR opened into `main`. **If you deleted these branches, tell Member 4.** Don't delete unmerged branches.
Checked: `git merge-base --is-ancestor log/evaluate prompts-and-docs` → true, so no log text was lost. On `feat/evaluate`, `python -m unittest discover -s tests` → `Ran 20 tests ... OK`.
Open or blocked: `AGENTS.md` on `main` still shows the old rule; it is updated in the same PR as `feat/evaluate`. Members 1–3 have not logged since 30 Nov. The blind set is not yet written or frozen (deadline: end of 2 Dec).
Next reproducible step: Member 4 writes `data/blind/`, runs `python -m kitproof.evaluate fingerprint data/blind/manifest.json` and records the fingerprint here.

### 2026-12-02 · Scoring tool, delivery-note baseline and practice scenes (feat/evaluate)
Changed (on branch `feat/evaluate`, commit `76ed336`, PR into `main` pending): added `kitproof/evaluate.py` (scorecard plus a freeze fingerprint), `kitproof/baselines.py` (Baseline 2, "trust the delivery note"), 12 practice scenes in `data/dev/` (3 each: clean, duplicate, ambiguous, competing), `tests/test_evaluate.py` and README commands. Scenes may now carry an optional `"slip": {"count": N}` field; KitProof ignores it, as it should.
Checked (real output, decision level, typed-in observations, not photos): `python -m unittest discover -s tests` → `Ran 20 tests ... OK`. `python -m kitproof.evaluate run data/dev/manifest.json` → kitproof: exact 12/12, false-ready halls 0/11, decisive coverage 9/9, ambiguous sent to review 3/3, useful next check 2/3, promised units without evidence 0. slip_count: exact 6/12, false-ready 6/11, review 0/3, unsupported units 25. Practice-set fingerprint (line-ending neutral): `a183741771e8f514a60fc1c6c4eaf856a7aa6cbdd42808fa503266889e91d4be`.
Caveat: these 12 scenes were written by the same AI teammate that wrote KitProof, so 12/12 is a development check, not a result. Only the frozen blind set gives reportable numbers.
Open or blocked: (1) the `dev_08` next-check gap above, for Member 2; (2) Baseline 1 ("just ask the AI") needs an API key in `.env` and a budget from Member 1; (3) the blind set must be written by Member 4 only.
Next reproducible step: Member 4 writes the blind scenes in `data/blind/` (same format as `data/dev/`), then runs `python -m kitproof.evaluate fingerprint data/blind/manifest.json` and records the result here before anyone tunes KitProof.

### 2026-11-30 · Correction: commit IDs changed (co-author line removed)
Changed: at the team's request, the `Co-Authored-By: Claude` line was removed from every commit message on `main` and `prompts-and-docs`. That rewrote history and required a force push (`--force-with-lease`). The files in every commit are identical. Commit IDs cited in earlier entries are now stale: main's product-only commit `2845d88` is now `5bc9ae1`, and the docs-branch commit `2b561af` is now `51033af`. The base `6b9b0eb` is unchanged.
Checked: `git diff` between the old and rewritten branch tips → no changes; `git log --grep='Co-Authored-By'` → no results.
Open or blocked: anyone who pulled `main` or `prompts-and-docs` before this must run `git fetch origin && git reset --hard origin/<branch>`, after saving any local work. The old branches `setup/progress-and-prompts`, `feat/allocation-engine` and `feat/tool-layer` still carry the line.
Next reproducible step: delete those three old branches on origin.

### 2026-11-30 · Repository split and one prompt per member
Changed: `main` is now product-only (commit `2845d88`, a fast-forward from `6b9b0eb` that keeps all history). The new long-lived branch `prompts-and-docs` (commit `2b561af` and this one) holds `progress.md`, `docs/`, `prompts/` and `AGENTS.md`. The per-area prompts `prompts/01–04` are replaced by `prompts/member_1_product_lead.md`, `member_2_core_and_mcp.md`, `member_3_photos_and_views.md` and `member_4_proof_and_video.md`. AGENTS.md describes the two branches and is the same on both.
Checked (on `main`, before pushing): `python -m unittest discover -s tests` → `OK` (14); `python fixtures/check_example.py` → `5 example cases passed`; `explain_change` b_only → j18 → `['B'] -> ['A']`. `git push origin main` → `6b9b0eb..2845d88`, not forced.
Open or blocked: the old branches `setup/progress-and-prompts`, `feat/allocation-engine` and `feat/tool-layer` are still on origin. Their commits are on `main`, so they are safe to delete. Do not open the stacked PR links from the earlier entry; close them if they were opened. Team names have not been filled in yet.
Next reproducible step: each member opens their prompt, adds their name and starts task 1.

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
