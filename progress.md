# Progress
_Last updated: 2026-12-03 17:49 IST, by Claude (teammate agent, helping Member 4)_

> This is KitProof's **single team log**, kept on the `prompts-and-docs` branch. Product code lives on `main`. Update this log after any meaningful work, decision, failed experiment or handoff. Docs work goes in the same commit. Product work gets a log commit here, in the same session, that links the product commit or PR. Bar: a newcomer understands what's done, what changed and what to do next within 2 minutes.

## Snapshot
- **Problem statement (one line):** KitProof is a staging agent. It promises an electrical crew a *complete* material kit only when it can prove every unit from evidence, and it tells the superintendent the one check that would change its answer.
- **Status:** **at risk, improving.** Member 2 product work is merged into `main` through [PR #2](https://github.com/dakshverma-dev/Kaya-Hack/pull/2): verified external MCP transport, CSV import, SQLite snapshots, source lookup, complete BOM allocation and a cold install. 43 tests pass. `main` now contains the verified 43-test build. Real photos, views, the independent blind evaluation, video and deck remain team dependencies.
- **Next gate and deadline:** G3 on 2 Dec: Member 3 supplies real J18 evidence and Member 4 freezes the independent blind set. The MCP/data/replay portion is verified in PR #2; G1 is not fully met without actual photos. Submission remains 6 Dec, 19:00 IST internal target; Member 1 owns confirmation of official rules.

## Repository layout
- **`main`** is the product only: `kitproof/`, `tests/`, `fixtures/` (sample data), `README.md` (product and how to run it) and `AGENTS.md`.
- **`prompts-and-docs`** (this branch) holds `progress.md`, `docs/`, `prompts/` (one prompt per team member), `AGENTS.md`, a docs `README.md` and the `WHATS_HAPPENING.md` pointer.

## Done
- **Member 2 implementation and clean install** ready in [PR #2](https://github.com/dakshverma-dev/Kaya-Hack/pull/2), commits `d08da02` and `3dd3e94`: CSV records with row hashes, archived crop registration, immutable project snapshots, separate-process MCP calls, source resolution, reservation-safe multi-item allocation, tie review and unreadable-label next checks. Fresh Windows/Python 3.13 environment: 43 tests pass, seed works, external stdio smoke passes, `pip check` passes. Synthetic recorded observations only. (2026-12-02)
- Read the full spec: PRD, ENGINEERING, EVALUATION, BUILD_PLAN, SUBMISSION, BMC and fixtures. (2026-11-30)
- Verified the allocation fixture: `python fixtures/check_example.py` → `5 example cases passed`. (2026-11-30)
- Completed the strategy review; the decision is to **strengthen, not pivot** (see Decisions). (2026-11-30)
- Moved the team log into this file. (2026-11-30)
- **Built the decision core** (`kitproof/`: `models.py`, `eligibility.py`, `allocation.py`). (2026-11-30)
- **Built the tool and command-line layer** (`kitproof/tools.py`): `observe_delivery`, `assess_staging`, `explain_change` and `next_useful_check`. **14/14 tests pass.** The command line shows "B only" and the B→A switch. (2026-11-30)
- **Wrote the MCP adapter** (`kitproof/mcp_server.py`). It is **unverified** because `mcp` isn't installed. (2026-11-30)
- **Restructured the repository:** product-only `main`, the `prompts-and-docs` branch, and one prompt per team member. (2026-11-30)

## In progress (what, who, expected by when)
- **Member 2 (Daksh):** implementation complete and cold-tested; merged into `main`; awaiting Member 3 acknowledgement of the observation handoff in its README. Product-wide code/model freeze is still the 4 Dec team gate.
Owners and dates come from the member prompts in `prompts/`. Each member writes their name in their prompt and in this section.
- **Member 1 (product lead):** confirm the judging rules (1 Dec 12:00); write the final pitch (end of 1 Dec).
- **Member 2 (core and MCP):** verified with `mcp==2.3.0` and a separate-process SDK client; pair the published upload contract with Member 3's actual photo path next.
- **Member 3 (photos and views):** physical labels J17–J19, station cards and the first object-only photos (1 Dec, G1).
- **Member 4 (proof and video):** design and freeze the blind set (end of 2 Dec, G3). The scoring tool, the "trust the delivery note" baseline and 12 practice scenes are ready for review on `feat/evaluate`. The secret blind scenes and their answers are still to be written by Member 4 only.

## Pending (ordered by impact on winning)
1. Finish the Member 3 photo handoff using the merged product on `main`; the docs/log change is PR #3 into `prompts-and-docs`.
2. **Real photos → observations**, with a clear unreadable result and labelled replay (Member 3). The local upload/storage adapter and JSON contract are ready.
3. **Independent blind set frozen before tuning, scoring harness and two baselines** (Member 4). Member 2 did not inspect or change blind data.
4. **Printable staging sheet and phone page** (Member 3); per-hall `picks` now include item, quantity, rack and evidence.
5. **Practitioner walkthrough, judging rules and pitch** (Member 1).
6. **4 Dec team code/model freeze, video, deck and final submission** (Members 1, 4 and 2). Member 2's Windows cold install is complete; another machine/operator remains useful confirmation.

## Decisions and changes (newest first: date, decision, why, what it replaces)
- **2026-12-02: log entries go directly onto `prompts-and-docs`, with no branch or PR (Option A, chosen by Member 4).** Since the split, every piece of product work needed two branches and two pull requests: one for the code on `main` and one for its log entry on `prompts-and-docs`. Now code still uses one branch and one PR into `main`, and the matching `progress.md` entry is committed directly on `prompts-and-docs` after `git pull`. Other docs and prompt edits still go through a PR. `main` stays product-only. This replaces the rule "never commit straight to either branch" for log entries only. `AGENTS.md` and all four member prompts are updated. Option B, moving `progress.md` back to `main`, was rejected to keep `main` product-only.
- **2026-12-02: keep the existing product and JSON API; add a stored-project interface.** Use the confirmed `mcp.server.MCPServer` API from installed `mcp==2.3.0`, typed structured responses, and a separate source resolver. Multi-item BOMs check rails instead of assuming them; equal schedule ranks go to human choice. An unknown label's next check no longer claims it will create a new unit. This strengthens the agreed track without a pivot.
- **2026-11-30: one prompt per team member instead of one per work area.** At the team's request, the four area prompts (`prompts/01–04`) became `prompts/member_1..4_*.md`. Each member gets a full, self-contained brief with dated tasks and named dependencies on the others. This replaces AGENTS.md's "no standing individual assignments": each member now owns their prompt, and anyone may pick up unowned or blocked work after saying so in the log.
- **2026-11-30: split the repository into a product `main` and a `prompts-and-docs` branch.** The team wants `main` to hold only the product. `docs/`, `prompts/`, `progress.md` and `WHATS_HAPPENING.md` moved here. `AGENTS.md` sits on both branches and now uses absolute links. Product pull requests go into `main`, and docs pull requests go into `prompts-and-docs`. The log rule changed: for product work, the log entry is a commit on this branch in the same session that links the product change. The restructure was pushed directly at the team's explicit instruction; from now on every change goes through a PR. This replaces the single-branch layout and the stacked PRs (`setup/progress-and-prompts` ← `feat/allocation-engine` ← `feat/tool-layer`), whose commits are now on `main`.
- **2026-11-30: strengthen KitProof; do not pivot.** The problem statement fits Track 02 well; the weak link was that nothing was built. Pivoting with 6 days and no code would throw away the spec and buy nothing. This settles any open question about changing the track or user. *Authorised by the team onboarding prompt, which is the explicit team decision AGENTS.md requires.*
- **2026-11-30: lead the narrative with the "honest agent" hook:** it won't promise a kit it can't prove, and it names the one check that would change its mind. This is our most memorable differentiator. The Round-1 build and user stay the same.
- **2026-11-30: `progress.md` is the single team log.** It replaces `WHATS_HAPPENING.md`.

## Risks and blockers
- **R1: Integration remains incomplete (highest).** The MCP/data core is merged on `main`; Member 3's real photos/views still need integration. Cut live OCR before cutting evidence quality.
- **R2: The demo doesn't land, or the domain feels too niche.** Mitigation: one clear switch moment, the printed sheet, plain language (Member 1 and Member 4).
- **R3: Live vision is fragile.** Mitigation: replay first, marked as replay on screen.
- **Practice-set gap resolved in PR #2:** unknown unreadable labels now return a sourced closer-crop check at R2 and request review without incrementing stock. Regression: `test_unknown_label_has_a_sourced_next_check_without_promising_new_stock`. Member 4 should rerun the practice harness after merge; no new score is claimed here.
- **R4 (new): Four owners, one log.** The log can fall out of sync, and the owners depend on each other. Mitigation: each prompt names its dependencies. Agree the observation JSON (Members 2 and 3) on 1 Dec. Everyone updates this log at least once a day.
- **BLOCKER (info): The official judging weights are unverified.** The Devpost pages return **HTTP 403** to automated fetches (checked 2026-11-30). **Member 1** must confirm them in a browser by 1 Dec 12:00.
- **Team roster and names:** not recorded yet. Each member fills in their prompt.

## Next steps (the next 3 actions, each one runnable by anyone)
1. Pull `main` (PR #2 is merged), then follow its README: create `.venv`, install `requirements.txt`, run `python -m kitproof.seed` and `python -m kitproof.mcp_smoke` with that environment's Python.
2. Member 3 supplies a permissioned object-only crop plus the documented reading JSON, then runs `python -m kitproof.project observe two-halls <old-snapshot> reading.json crop.png`. The returned ID feeds MCP `assess_staging`.
3. Member 4 freezes independent blind data separately and reruns the practice harness against the merged tool layer. Keep replay/photo evidence and development/blind scores distinct.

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

### 2026-12-03 · Blind set frozen (Member 4); scoring tool reads its format
Changed: Member 4 prepared the blind set in `data/blind/` (git-ignored, never committed). It has three files: `manifest.json` (24 cases, 6 each of clean, duplicate, ambiguous and competing, `frozen_on: 2026-12-03`), `manifest.sha256` and `SHOT_LIST.md` (a private photo plan). Each case carries a typed `snapshot`, raw `inputs` (slip, tally, photos) and an `expected` answer. Branch `feat/evaluate` (local commits `b6c13bf` and `0e29377`, not yet pushed) merges `main` (Member 2's work) and teaches `kitproof/evaluate.py` this "cases" format. Systems receive only the snapshot, never the answer. An acceptable alternative promise counts as correct, and `must_not_be_ready` defines false-ready halls. A new `check` command validates format without running anything.
Freeze evidence:
- `python -m kitproof.evaluate fingerprint data/blind/manifest.json` → `3e77e6402ee07b091fd04fa6be70bf4ff4b67531018176bbff6f2fe062f32f44` (team fingerprint, ignores line endings)
- `sha256(manifest.json)` → `800f5d7d2b55ddaee4454283f1d70d224ff2321582a2fb67ec3294004fe43283` (matches Member 4's `manifest.sha256`)
- `sha256(SHOT_LIST.md)` → `4b0d83d2ec49934aea84ef76370fc26f6b92ef614e198f85efd77de1f3af9b16`
Checked: `python -m kitproof.evaluate check data/blind/manifest.json` → `OK: 24 scenes, by kind {clean 6, duplicate 6, ambiguous 6, competing 6}. No system was run.` **Neither KitProof nor any baseline has been run on the blind set.** The AI teammate saw only field names, types and aggregate counts while adapting the scorer, never case contents or answers. On `feat/evaluate`: `python -m unittest discover -s tests` → `Ran 56 tests ... OK`. Practice scorecard after the merge: KitProof 12/12, false-ready 0/11, useful next check 3/3. Member 2's changes fixed the earlier `dev_08` gap.
Open or blocked: (1) the freeze is one day after the G3 target of 2 Dec. (2) The blind set is decision level: typed snapshots, not photos. A photo-level result needs Member 3's label reading and must be reported separately. (3) Whoever photographs from `SHOT_LIST.md` sees every scene. Keep it away from Member 2, who tunes the decisions. If Member 3 shoots it, record that as a limitation of any photo-level result. (4) Baseline 1 ("just ask the AI") still needs an API budget from Member 1.
Next reproducible step: on 4 Dec, after the team's code freeze, run once and save the result: `python -m kitproof.evaluate run data/blind/manifest.json --out data/blind/results_v1.json`. Record the scorecard here, including failures. Don't rerun after fixes; test any fix on new scenes.

### 2026-12-02 · Member 2 product merged
At the user's request, merged [PR #2](https://github.com/dakshverma-dev/Kaya-Hack/pull/2) into `main` as [b38ba5e](https://github.com/dakshverma-dev/Kaya-Hack/commit/b38ba5e68ec4fd1719821af49209d6f233ec1c98). GitHub reported the PR mergeable; Windows/Ubuntu CI was successful on the exact head `3dd3e94`. Synced the local `main` checkout and reran `python -m unittest discover -s tests` → **43 tests pass**. Product code remains separate from the team docs: [PR #3](https://github.com/dakshverma-dev/Kaya-Hack/pull/3) targets `prompts-and-docs` per AGENTS.md. Real-photo integration and the scheduled 4 Dec team freeze remain unchanged. Next step: pull `main`, run the seed/MCP commands from README, then connect Member 3's photo reading.

### 2026-12-02 · Member 2: working MCP, project records and cold install
Changed: [product PR #2](https://github.com/dakshverma-dev/Kaya-Hack/pull/2), commit [d08da02](https://github.com/dakshverma-dev/Kaya-Hack/commit/d08da026cebf420149bfcd982750e480bb313fbe), branch `member-2-core-and-mcp`. Added seven CSV templates (complete BOM, slip, tally, schedule, reservations, observations and events), stable file-hash/row source IDs, archived evidence, project-scoped event identities and SQLite snapshots, seed/import/source commands, stored-project MCP calls, backward-compatible JSON replay and an external subprocess client. The allocator now checks each material line, preserves reservations, reports real priority ties, includes evidence on physical picks, and fills the unreadable-label next-check gap. Reimports cannot silently drop a reservation or lifecycle history. Every change remains advisory.
Evidence: `python -m unittest discover -s tests -v` → **43/43 pass** (original 14 preserved plus 29 regressions); `python fixtures/check_example.py` → **5 cases pass**. `python -m kitproof.mcp_smoke` → **passed**, real stdio between separate processes with a different working directory: B only, J18 → A, existing B reservation → B, duplicate replay, requested-package filtering, source lookup/isolation, structured errors, unreadable handoff and tied plans. The SDK really is `mcp.server.MCPServer` in `mcp==2.3.0`; generic bare `dict` returns were text-only, so typed dictionaries and explicit structured output were required.
Cold install: archived committed source with `git archive HEAD` into `.cold-checkout`, created a new virtual environment, and followed only README commands. Python 3.13.7 / Windows: dependency installation succeeded, **43 tests pass**, seed produced the three snapshots, external MCP smoke passed, and `pip check` reported no broken requirements. Dependency downloads used pip's wheel cache; this was a fresh environment on the same machine, not a second device or offline install. A restricted-sandbox subprocess attempt hung; it was stopped and the external process check passed with process access enabled. No application workaround or fake transport was used.
Compatibility: supplemental commit `3dd3e94` preserves Member 4's aggregate `slip: {count: N}` replay shape without treating the count as evidence. In a temporary integration copy, combined Member 2 + Member 4 tests → **49 pass**. The unchanged practice manifest fingerprint is `a183741771e8f514a60fc1c6c4eaf856a7aa6cbdd42808fa503266889e91d4be`: development decisions **12/12**, false-ready **0/11**, review **3/3**, useful next checks **3/3** (previously 2/3), unsupported picks **0**. These are practice checks, not independent model or blind results. Member 4 files were read/copied for testing, not modified or merged.
Handoffs: Member 3 gets the reading schema and `Store.register_observation` local upload boundary in the product README; contents acceptance comes only from the current tally, not the reading. This is a published handoff, not an invented teammate agreement. Member 4 keeps the original plain JSON functions and should rerun the practice set after merge; no blind assets/keys were accessed.
Limits: seed image hashes are explicitly labelled synthetic replay tokens; no actual photos, OCR, live inference, practitioner result or blind score was produced. Another desktop MCP host and macOS have not been tested. Windows and Ubuntu CI both passed on `d08da02` ([run](https://github.com/dakshverma-dev/Kaya-Hack/actions/runs/46912306241)); the final `3dd3e94` commit also passed both platforms ([run](https://github.com/dakshverma-dev/Kaya-Hack/actions/runs/46912865194)). The full-team 4 Dec code/model freeze is still pending; no final submission release is claimed. Configuration for this component: deterministic Python, MCP 2.3.0, **model none / OCR none / inference cost zero**.
Component checkpoint: `member2-ready-2026-12-02` identifies verified commit `3dd3e94`; it is not the full-team release freeze.
Next reproducible step: merge PR #2 after review, seed it using README, then give Member 3's genuine crop and reading to the local `observe` command and assess its returned snapshot through MCP. Keep the original snapshot for `explain_change`.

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
