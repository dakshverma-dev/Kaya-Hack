# Progress
_Last updated: 2026-12-06 IST, by Kartik_

> This is KitProof's **single team log**, kept on the `prompts-and-docs` branch. Product code lives on `main`. Update this log after any meaningful work, decision, failed experiment or handoff. Docs work goes in the same commit. Product work gets a log commit here, in the same session, that links the product commit or PR. Bar: a newcomer understands what's done, what changed and what to do next within 2 minutes.

## Snapshot
- **Team showcase & README cleanup · 6 Dec:** [PR #18](https://github.com/dakshverma-dev/Kaya-Hack/pull/18) merged into `main` at `1a5d5fc73a35be03d86e8861a10df2aab1aebff9` (`feat/team-showcase-and-cleanup` head `ce01c74`). Windows and Ubuntu PR CI pass. Replaces the plain team HTML table with animated `assets/readme/team-showcase.svg` (embedded team portraits inside rotating brass/emerald orbital rings), removes redundant tables/dividers, and puts remaining reference prose inside collapsible `<details>` sections.
- **Header/footer animations & nav · 6 Dec:** [PR #17](https://github.com/dakshverma-dev/Kaya-Hack/pull/17) merged into `main` at `ee5ccb60c16b075522bb5c88cd320b090b899070` (`feat/header-footer-animations` head `10de7a7`). Windows and Ubuntu PR CI pass. Upgrades `hero.svg` (floating light motes, dual Crew B sonar beacons, optical lock pings, live telemetry bar), adds `assets/readme/footer.svg`, and adds `#top` + working header/footer navigation links in `README.md`.
- **Fully animated README · 6 Dec:** [PR #16](https://github.com/dakshverma-dev/Kaya-Hack/pull/16) merged into `main` at `79398ae254a9f65d8f59230cd6c25d21a08789bf` (`feat/fully-animated-readme` head `337b73e`). Windows and Ubuntu PR CI pass. Continuous SMIL + CSS animations across all 12 README SVGs (including `section-problem.svg`, `mcp-terminal.svg`, `quickstart-terminal.svg`, and `divider.svg`).
- **Animated README & graphics · 6 Dec:** [PR #14](https://github.com/dakshverma-dev/Kaya-Hack/pull/14) merged into `main` at `c99ce3c0d3185b76e5c5e28c11946a1c5d698d57` (`feat/animated-readme-graphics` head `6190711`). Windows and Ubuntu PR CI pass. Upgrades all 7 README SVGs with gradients, drop shadows, CSS/SMIL animations, adds `assets/readme/invariants-banner.svg`, and organizes `README.md` with badges, comparison table, and collapsible technical reference sections.
- **Classical ledger UI, hosted mode & field test · 6 Dec:** [PR #13](https://github.com/dakshverma-dev/Kaya-Hack/pull/13) merged into `main` at `42a14e2c46cf8b95a501d70ea83da51ec9811301` (`feature/classic-ledger-ui` head `11a15e5`). Adds the classical ledger UI, hosted public mode (`Dockerfile`, `requirements-hosted.txt`), durable guest/account workspaces (`accounts.py`), advisory Hugging Face features (`assistant.py`), floor events, delivery reconciliation, ranked check queue, Streamable HTTP `/mcp`, two-of-three consensus OCR + OpenCV QR decoding, ISO timestamps, phone PWA shell, `/field-kit` printable test kit + trial scoring, pruned exact allocation search, and the redesigned `README.md`. Windows and Ubuntu PR CI pass on `11a15e5`. Repo is still **private**: give judges access before submitting.
- **Audit fixes · 6 Dec:** full re-audit passed (86 tests, both MCP checks, 24/24 dev, 20,000-scene invariant fuzz, browser walkthrough). UI label and README fixes on branch `fix/plan-labels`, PR into `main` pending. Repo is still **private**: give judges access before submitting.
- **Workflow/UI rework · 6 Dec:** user asked for a clear purpose and a replacement for the rejected interface. [PR #9](https://github.com/dakshverma-dev/Kaya-Hack/pull/9) merged at `7eee6b7a8405d6e3a952bc550f8c8c8f0662947c`. The app now follows records → carton checks → pick list, with browser CSV import, separate plan/evidence/records views, missing-quantity explanations, evidence search and a real synthetic-OCR sample walkthrough. **86 tests pass**, both MCP checks and Windows/Ubuntu PR CI pass. The actual user-ready app was restarted on the merged redesign. The previous software checkpoint below remains historical; physical/blind/submission gaps are unchanged.

- **Current status · 6 Dec:** software and development evaluation are merged through [PR #7](https://github.com/dakshverma-dev/Kaya-Hack/pull/7), merge `b58383df0d4c588f7e06f1a09de135c1d19b56e7`. **83 tests pass**, external MCP and synthetic photo-to-MCP checks pass. Explicit evidence scores, the 24-scene scoring tools and a recorded local-model baseline are implemented. Windows/Ubuntu CI passes on final head `c366655`; a fresh environment and archived source pass all checks too.
- **Development result:** KitProof 24/24 exact, false-ready 0/23; slip-count 9/24, 14/23; configured single-prompt Gemma 3 4B 2/24, 8/23 plus 28 invented hall IDs. Typed public development scenes only; no blind or camera-accuracy claim. Full records and the retained failed experiment are published in [docs PR #8](https://github.com/dakshverma-dev/Kaya-Hack/pull/8), merged at `edbcae7`.
- **Team:** Daksh Verma, Srishti, Yash Shindel and Kartik Chilkoti; all IIT Madras students. Students division. Official criteria: accuracy, customer value, trustworthiness and build quality; no published numerical weights found. Deadline 6 Dec, 23:45 IST.
- **User scope change:** Daksh's friend now handles the video and PPT. Further media/deck authoring is stopped. Finish software, truthful written submission copy and handoff; wait for the friend's final links before the actual entry can be complete.
- **Open:** genuine carton photos, physical phone/network test, practitioner walkthrough, original private blind manifest/run, judge access to the private repo, final media links and submission confirmation. No physical result, feedback or accepted entry has been invented.
- **Problem:** promise a crew a complete material kit only when every physical unit has evidence, and name the useful next check when it does not.

## Repository layout
- **`main`** is the product only: `kitproof/`, `tests/`, `fixtures/` (sample data), `README.md` (product and how to run it) and `AGENTS.md`.
- **`prompts-and-docs`** (this branch) holds `progress.md`, `docs/`, `prompts/` (one prompt per team member), `AGENTS.md`, a docs `README.md` and the `WHATS_HAPPENING.md` pointer.

## Done
- **Member 2/3 software:** [PR #5](https://github.com/dakshverma-dev/Kaya-Hack/pull/5), final software head `e10ece8`: conservative local OCR, metadata-free full frame/crop, exact sourced readings, phone upload, desktop evidence board, printable sheet/labels, saved replay and a carton-photo starter snapshot. Actual OCR on synthetic cards runs through external stdio MCP. Desktop and 390px phone layouts pass browser workflows with no console errors; the sheet and label PDFs were visually checked. Details and physical trial protocol: [PHOTO_CAPTURE.md](docs/PHOTO_CAPTURE.md). (2026-12-06)
- **Member 2 implementation and clean install** ready in [PR #2](https://github.com/dakshverma-dev/Kaya-Hack/pull/2), commits `d08da02` and `3dd3e94`: CSV records with row hashes, archived crop registration, immutable project snapshots, separate-process MCP calls, source resolution, reservation-safe multi-item allocation, tie review and unreadable-label next checks. Fresh Windows/Python 3.13 environment: 43 tests pass, seed works, external stdio smoke passes, `pip check` passes. Synthetic recorded observations only. (2026-12-02)
- Read the full spec: PRD, ENGINEERING, EVALUATION, BUILD_PLAN, SUBMISSION, BMC and fixtures. (2026-11-30)
- Verified the allocation fixture: `python fixtures/check_example.py` → `5 example cases passed`. (2026-11-30)
- Completed the strategy review; the decision is to **strengthen, not pivot** (see Decisions). (2026-11-30)
- Moved the team log into this file. (2026-11-30)
- **Built the decision core** (`kitproof/`: `models.py`, `eligibility.py`, `allocation.py`). (2026-11-30)
- **Built the tool and command-line layer** (`kitproof/tools.py`): `observe_delivery`, `assess_staging`, `explain_change` and `next_useful_check`. **14/14 tests pass.** The command line shows "B only" and the B→A switch. (2026-11-30)
- **MCP adapter verified:** external stdio SDK client, stored project data, source resolution and the photo-reading handoff all pass. The earlier 30 Nov transport limitation is resolved. (2026-12-06)
- **Restructured the repository:** product-only `main`, the `prompts-and-docs` branch, and one prompt per team member. (2026-11-30)

## In progress (what, who, expected by when)
- **Daksh:** software and written handoff merged, clean-source install verified, development evidence preserved. Final head `c366655`; product merge `b58383d`, docs merge `edbcae7`. Software tag: `software-ready-2026-12-06`.
- **Daksh's friend:** video and PPT, explicitly reassigned by the user. No further authoring here. Final links are needed for submission.
- **Physical trials:** printable cards and protocol are ready; genuine captures, actual phone/network use and a practitioner walkthrough still require physical work.

## Pending (ordered by impact on submission)
1. Friend's final video/deck links, judge access to the private repository, final Devpost submission and confirmation. Official close: 6 Dec, 23:45 IST.
2. Genuine carton photo and fresh-camera trials. See [PHOTO_CAPTURE.md](docs/PHOTO_CAPTURE.md).
3. Original frozen private manifest, followed by an independently frozen-code evaluation. No blind score exists from this pass.
4. Practitioner walkthrough and matched manual timing study. Feedback is none yet; no time-saving or commercial validation is claimed.

## Decisions and changes (newest first: date, decision, why, what it replaces)
- **2026-12-02: keep the existing product and JSON API; add a stored-project interface.** Use the confirmed `mcp.server.MCPServer` API from installed `mcp==2.3.0`, typed structured responses, and a separate source resolver. Multi-item BOMs check rails instead of assuming them; equal schedule ranks go to human choice. An unknown label's next check no longer claims it will create a new unit. This strengthens the agreed track without a pivot.
- **2026-11-30: one prompt per team member instead of one per work area.** At the team's request, the four area prompts (`prompts/01–04`) became `prompts/member_1..4_*.md`. Each member gets a full, self-contained brief with dated tasks and named dependencies on the others. This replaces AGENTS.md's "no standing individual assignments": each member now owns their prompt, and anyone may pick up unowned or blocked work after saying so in the log.
- **2026-11-30: split the repository into a product `main` and a `prompts-and-docs` branch.** The team wants `main` to hold only the product. `docs/`, `prompts/`, `progress.md` and `WHATS_HAPPENING.md` moved here. `AGENTS.md` sits on both branches and now uses absolute links. Product pull requests go into `main`, and docs pull requests go into `prompts-and-docs`. The log rule changed: for product work, the log entry is a commit on this branch in the same session that links the product change. The restructure was pushed directly at the team's explicit instruction; from now on every change goes through a PR. This replaces the single-branch layout and the stacked PRs (`setup/progress-and-prompts` ← `feat/allocation-engine` ← `feat/tool-layer`), whose commits are now on `main`.
- **2026-11-30: strengthen KitProof; do not pivot.** The problem statement fits Track 02 well; the weak link was that nothing was built. Pivoting with 6 days and no code would throw away the spec and buy nothing. This settles any open question about changing the track or user. *Authorised by the team onboarding prompt, which is the explicit team decision AGENTS.md requires.*
- **2026-11-30: lead the narrative with the "honest agent" hook:** it won't promise a kit it can't prove, and it names the one check that would change its mind. This is our most memorable differentiator. The Round-1 build and user stay the same.
- **2026-11-30: `progress.md` is the single team log.** It replaces `WHATS_HAPPENING.md`.

## Risks and blockers
- **Physical validation:** synthetic OCR checks establish software integration only. Real lighting, camera angle, labels and site use remain untested.
- **Independent evaluation:** the original private manifest is unavailable. A perfect development score cannot establish generalization.
- **Submission access:** repository is private, final media links are with the friend and no submitted-entry confirmation exists.
- **Resolved:** official pages are accessible; criteria and requirements are recorded. Four names, IIT Madras affiliation and Students division are confirmed. There are no published numeric judging weights on the inspected pages.

## Next steps (the next 3 actions, each one runnable by anyone)
1. Follow the product README: `python -m kitproof.setup_ocr`, `python -m kitproof.photo_smoke`, then `python -m kitproof.web --demo` and open its paired URL.
2. Use [HANDOFF.md](docs/HANDOFF.md) and [DEVELOPMENT_RESULTS.md](docs/DEVELOPMENT_RESULTS.md) for accurate submission copy and numbers. Add the friend's final video/deck links and arrange judge access before submitting.
3. Carry out the prepared physical capture/walkthrough steps; recover the original blind manifest and run the fingerprint guard before inference. Keep every unperformed gate marked open.

---

## Strategy review (2026-11-30)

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

### 2026-12-06 · PR #18 merged into main (Kartik)
Changed: merged [PR #18](https://github.com/dakshverma-dev/Kaya-Hack/pull/18) (`feat/team-showcase-and-cleanup` → `main`) at `1a5d5fc73a35be03d86e8861a10df2aab1aebff9`.
Checked: GitHub Actions CI (`test (windows-latest)` and `test (ubuntu-latest)`) passed on `ce01c74`.
Next reproducible step: `git pull origin main` for the animated team showcase and decluttered README.

### 2026-12-06 · Animated team showcase and README declutter (Kartik)
Changed: opened [PR #18](https://github.com/dakshverma-dev/Kaya-Hack/pull/18) (`feat/team-showcase-and-cleanup` → `main`, commit `ce01c74`). Added `assets/readme/team-showcase.svg` with all four team portraits inside rotating brass/emerald orbital rings and shimmer cards; removed duplicate invariants table and extra dividers; placed remaining long technical reference sections inside collapsible `<details>` blocks.
Checked: balanced `<details>` tags (`6/6`), internal `#anchor` links (`0` invalid), `xml.etree.ElementTree.fromstring` on `team-showcase.svg`, `python fixtures/check_example.py` (`5 example cases passed`), `python -m unittest discover -s tests -p test_real_data.py -v` (`10 tests, OK (skipped=1)`), and `ubuntu-latest` CI passed.
Open: merge PR #18 into `main` once `windows-latest` CI passes.
Next reproducible step: merge PR #18 into `main` and `git pull origin main`.

### 2026-12-06 · PR #17 merged into main (Kartik)
Changed: merged [PR #17](https://github.com/dakshverma-dev/Kaya-Hack/pull/17) (`feat/header-footer-animations` → `main`) at `ee5ccb60c16b075522bb5c88cd320b090b899070`.
Checked: GitHub Actions CI (`test (windows-latest)` and `test (ubuntu-latest)`) passed on `10de7a7`; locally `python -m unittest discover -s tests -p test_real_data.py -v` passed (`10 tests, OK (skipped=1)`).
Next reproducible step: `git pull origin main` for the merged animated header, footer, and navigation links.

### 2026-12-06 · Header/footer animations and working navigation (Kartik)
Changed: opened [PR #17](https://github.com/dakshverma-dev/Kaya-Hack/pull/17) (`feat/header-footer-animations` → `main`, commit `10de7a7`). Enhanced `assets/readme/hero.svg` with floating motes, dual Crew B sonar beacons, and optical lock pings; added `assets/readme/footer.svg` with animated brass/emerald wave telemetry; added `<a id="top"></a>`, expanded header links, and working footer links in `README.md`.
Checked: all internal `#anchor` links in `README.md` resolve to valid headings or `#top`; `hero.svg` and `footer.svg` parsed cleanly with `xml.etree.ElementTree.fromstring`; `python fixtures/check_example.py` passed.
Open: merge PR #17 into `main` once CI passes.
Next reproducible step: merge PR #17 into `main` and `git pull origin main`.

### 2026-12-06 · PR #16 merged into main (Kartik)
Changed: merged [PR #16](https://github.com/dakshverma-dev/Kaya-Hack/pull/16) (`feat/fully-animated-readme` → `main`) at `79398ae254a9f65d8f59230cd6c25d21a08789bf`.
Checked: GitHub Actions CI (`test (windows-latest)` and `test (ubuntu-latest)`) passed on `337b73e`.
Next reproducible step: `git pull origin main` for the live animated README and all 12 SVGs.

### 2026-12-06 · Fully animated README SVGs (Kartik)
Changed: opened [PR #16](https://github.com/dakshverma-dev/Kaya-Hack/pull/16) (`feat/fully-animated-readme` → `main`, commit `337b73e`). Upgraded all README SVGs to continuous SMIL (`<animate>`, `<animateTransform>`, `<animateMotion>`) + CSS animations so charts, telemetry tickers, scan beams, and diagrams remain actively animated on GitHub; added `assets/readme/{section-problem,mcp-terminal,quickstart-terminal,divider}.svg` and embedded them in `README.md`.
Checked: all 12 SVGs parsed with `xml.etree.ElementTree.fromstring`; `python fixtures/check_example.py` passed (5 example cases passed).
Open: merge PR #16 into `main` once CI passes.
Next reproducible step: check PR #16 CI status and merge into `main`.

### 2026-12-06 · PR #14 merged into main (Kartik)
Changed: merged [PR #14](https://github.com/dakshverma-dev/Kaya-Hack/pull/14) (`feat/animated-readme-graphics` → `main`) at `c99ce3c0d3185b76e5c5e28c11946a1c5d698d57`.
Checked: GitHub Actions CI (`test (windows-latest)` and `test (ubuntu-latest)`) passed on `6190711`.
Next reproducible step: `git pull origin main` to get the updated `README.md` and animated SVGs.

### 2026-12-06 · Animated README graphics and layout refresh (Kartik)
Changed: opened [PR #14](https://github.com/dakshverma-dev/Kaya-Hack/pull/14) (`feat/animated-readme-graphics` → `main`, commit `6190711`). Upgraded `assets/readme/{hero,workflow,site-map-3d,evidence-funnel-3d,architecture-3d,accuracy-chart,real-photos-chart}.svg` with multi-stop gradients, drop shadows, CSS `@keyframes` and SMIL `<animateMotion>` flows (`prefers-reduced-motion` supported), added `assets/readme/invariants-banner.svg`, and refined `README.md` with badges, comparison grid, and collapsible technical reference sections while keeping all measured metrics and caveats intact.
Checked: all 8 SVG files parsed cleanly via `xml.etree.ElementTree.fromstring`; `python fixtures/check_example.py` passed (5 example cases passed).
Open: review and merge PR #14 into `main` once PR CI passes.
Next reproducible step: on `feat/animated-readme-graphics`, inspect `README.md` and `assets/readme/*.svg`, then merge PR #14.

### 2026-12-06 · Classical ledger UI, hosted mode, floor tools, real-data readiness and field kit merged (Kartik)
Changed: merged [PR #13](https://github.com/dakshverma-dev/Kaya-Hack/pull/13) (`feature/classic-ledger-ui` → `main`) at merge commit `42a14e2c46cf8b95a501d70ea83da51ec9811301` (branch head `11a15e5`, 71 files changed). Added the classical ledger UI, hosted public mode (`Dockerfile`, `requirements-hosted.txt`), durable Vercel Blob / local accounts (`kitproof/accounts.py`), advisory Hugging Face Inference Providers features (`kitproof/assistant.py`), floor stock events, delivery reconciliation, storekeeper check queue, Streamable HTTP `/mcp`, two-of-three consensus OCR + OpenCV QR/barcode decoding, ISO 8601 timestamps, phone PWA shell, `/field-kit` printable kit + trial scoring, pruned exact allocation search, and the redesigned `README.md`. Updated `tests/test_real_data.py` (`11a15e5`) so `/api/field-kit/qr` asserts `404` (`missing_qr`) when optional OpenCV is absent and `200` (`image/png`) when installed, and cleaned PR #13's description.
Checked: GitHub Actions CI (`test (windows-latest)` and `test (ubuntu-latest)`) passed on `11a15e5`; locally `python -m unittest discover -s tests -p test_real_data.py -v` passed (`10 tests, OK (skipped=1)` without OpenCV/MCP).
Open: repo is still private (judge access needed); genuine camera field photos, practitioner walkthrough, original frozen blind manifest, final video/deck links and Devpost submission remain open.
Next reproducible step: on `main`, install `requirements.txt` (and `requirements-hosted.txt` for OpenCV/Vercel Blob) and run `python -m unittest discover -s tests`.

### 2026-12-06 · Audit fixes and attribution clean-up (Kartik)
Changed: branch [`fix/plan-labels`](https://github.com/dakshverma-dev/Kaya-Hack/tree/fix/plan-labels) (commits `44e372f`, `55b6dc4`), PR into `main` pending. The decision banner's small heading now matches the result instead of always saying "Ready for the next shift". The next-check card no longer asks to confirm a rack for a carton that was never photographed. An unreadable reading now says no stock was counted. The README MCP example uses a placeholder path, and an internal team note was removed. AGENTS.md, this log and the Member 2 prompt no longer name an AI product.
Checked on a fresh Linux/Python 3.13 environment with Tesseract 5.3.4: `python -m unittest discover -s tests` → 86 OK; `fixtures/check_example.py` → 5 pass; `kitproof.mcp_smoke` and `kitproof.photo_smoke` → passed; `kitproof.evaluate run data/dev/manifest.json` → KitProof 24/24, false-ready 0. Fuzz of 20,000 random scenes against a brute-force reference → 0 violations (no unit reused, reservations kept, no unverified stock, maximum complete crews). Browser walkthrough through real OCR: no crew → B → B (duplicate J17) → A (J18) → unreadable adds nothing; no console errors.
Open: merge `fix/plan-labels`; repo is private (judges need access); video/deck links; Devpost submission. No blind, real-photo or practitioner result exists; do not present 24/24 as accuracy.
Next reproducible step: review and merge the PR, then rerun `python -m unittest discover -s tests` on `main`.

### 2026-12-06 · Workflow documentation aligned with the app
Updated PHOTO_CAPTURE.md, ENGINEERING.md and HANDOFF.md for the plan/evidence/records navigation, browser import, blank templates, sample walkthrough and renamed version choices. The handoff now records 86 tests. The existing physical trial remains prepared rather than completed. The underlying development evaluation and all open validation gates retain their original scope.

### 2026-12-06 · Clear workflow and redesigned app
User rejected the old interface and asked what the product actually does. Its job stays the same: determine which crew has every material required for the next shift, with evidence and a useful missing-stock check. Product [PR #9](https://github.com/dakshverma-dev/Kaya-Hack/pull/9), head `054267e`, merged at `7eee6b7`. Used the user's supplied ElevenLabs/Perplexity design-kit references and the open-licensed Source Sans font from Doddsville. New navigation: Shift plan, Carton evidence, Project records. Verified quantities are shown against each crew's requirements; snapshot hashes and score definitions are in details rather than the primary task. Version history, source navigation, fresh capture preview and cached replay remain available.

Real workflow addition: paired same-origin browser CSV import accepts the seven explicitly whitelisted records, validates each file under 1 MB and delegates to the existing atomic importer. Blank templates can be downloaded. Sample replacement and unexpected/path filenames are rejected. Import retains source rows, reservations and event history. The sample walkthrough starts without carton sightings and sends the labelled cards through actual local OCR; it does not prefill a fabricated recognition result.

Validation: **86 tests OK**; both separate-process MCP checks pass. Browser: record import through a real file chooser, material lists and shift priority, accepted-tally navigation, evidence search, actual J17 gate/rack deduplication, unreadable handoff, J18 B→A, B reservation after cached replay, one-page printed pick list and 390/768/1024px layouts pass without browser errors or horizontal page overflow. Font loading was inspected in Chrome and uses the bundled Source Sans. Fixed the priority view to show imported priority groups in their true order, cleared stale plan notices on navigation, and reset the photo preview when beginning a new capture. Windows and Ubuntu PR CI pass ([run](https://github.com/dakshverma-dev/Kaya-Hack/actions/runs/47567446369)). Restarted the user-ready local app on the merged version; actual paired HTTP state and visible new headings/priority were checked.

No allocation or eligibility rule changed. Physical camera/network use, practitioner value and independent blind accuracy remain unverified. Video/PPT authoring remains stopped under the user's reassignment. This improves software usability; it does not establish field adoption or time saved.


### 2026-12-06 · Final release verification
Product merge `b58383df0d4c588f7e06f1a09de135c1d19b56e7` passes Windows/Ubuntu CI on `main` ([run](https://github.com/dakshverma-dev/Kaya-Hack/actions/runs/47564928493)). Docs PR #8 merged at `edbcae74705982ddd207fc8e35bdb5dd1d1e86ae`. Published `software-ready-2026-12-06` at the product merge; this names the verified software checkpoint, not completed physical/blind validation or an accepted submission. Restarted the user-ready app on merged main and verified its paired HTTP page/API, B seed proposal and explicit non-probability evidence score. Temporary recording and model helpers started for this task were stopped. Further media/PPT authoring remains stopped under the user's reassignment. Written submission copy, final roster and development records are in docs/HANDOFF.md, docs/OFFICIAL_REQUIREMENTS.md and docs/DEVELOPMENT_RESULTS.md. Remaining gates are unchanged and explicit in the snapshot.

### 2026-12-06 · Product merged; written submission handoff prepared
PR #7 merged to `main` at `b58383df0d4c588f7e06f1a09de135c1d19b56e7`. Exact pre-merge head `c366655` passes Windows and Ubuntu CI ([run](https://github.com/dakshverma-dev/Kaya-Hack/actions/runs/47564713836)). A clean archive of that head with a newly created Python 3.13 environment installed from requirements passes `pip check`, **83 tests**, external MCP and synthetic OCR-to-MCP checks. This is a fresh environment on the same computer, not an independent machine/physical trial.

Canonical docs now include the confirmed roster and copy-ready submission text, verified official requirements, the development scorecard, all 48 raw typed model calls and the failed first adapter trial. The evidence-score interface and scoring limitations are recorded in the engineering/evaluation docs. The docs branch policy is synchronized with the existing direct-log rule brought into the product. User's media reassignment is recorded across the handoff and submission runbook. No further video or PPT authoring is being done. Remaining: friend's final links, judge repo access, actual submission/confirmation, real camera/network/practitioner trials and original blind manifest. No finished entry is claimed.

### 2026-12-06 · Final software/evaluation checks and media handoff
Product [PR #7](https://github.com/dakshverma-dev/Kaya-Hack/pull/7), inference head `2f55bd7`, scoring/final head `c366655`, brings in `feat/evaluate`, retains the full photo README and adds the explicit evidence score. Evidence completeness is not a probability or an allocation override. Local Gemma 3 4B baseline: one typed-snapshot prompt, strict output schema, no tools/answers, full raw calls saved. All **83 tests pass**; external stdio MCP and photo smoke pass. Photo smoke performs actual OCR on synthetic cards and covers duplicates, stale replay, unreadable identity, B→A, reservations, unknown ID and archived sources.

Failed experiment retained: first adapter trial had 24/24 format failures; it cannot support model reasoning claims. After a generic strict-schema fix, the full 48-call development run completed with no protocol failures. Model outputs exposed an existing scorer bug where returned hall names could set the false-ready denominator. Fixed the denominator to input requirements and rescored saved outputs without further inference. Candidate: exact 24/24, false-ready 0/23; slip-count: 9/24 and 14/23; Gemma: 2/24 and 8/23, plus 28 invented hall IDs and 18 units lacking a located evidence finding. No tuning or blind answers were involved. Mean first-pass typed times: 0.144 ms, 0.057 ms and 10,150.752 ms respectively; model weights/prompt prefixes may be reused. Paid API cost zero, hardware/electricity excluded. Details and configuration go in docs/DEVELOPMENT_RESULTS.md with raw development records.

Official Devpost pages are now accessible. Roster confirmed by user: Daksh Verma, Srishti, Yash Shindel, Kartik Chilkoti; IIT Madras students. The original blind manifest was absent from expected project copies and connected Drive search; no replacement created. The blind runner's missing-file guard was verified. Physical/practitioner trials remain unperformed. **Scope correction:** user explicitly gave video/PPT to a friend; further work on both was stopped. Existing partial media work is not a final deliverable. Next: verify CI/merge, publish canonical written handoff, arrange judge access and combine the friend's final media links for submission. No submitted entry is claimed.

### 2026-12-06 · Final evaluation and submission preparation started
User requested completion of the remaining work and confirmed the four IIT Madras student team members listed above. Official Devpost home/rules/resources/schedule pages are now accessible, superseding the earlier automated-403 blocker. The home page confirms a 6 Dec 2026 23:45 IST close, a video up to five minutes, an 8–10 slide deck and all team names/affiliations. The four published judging criteria are accuracy, customer value, trustworthiness and build quality; no numeric weights are published on the inspected pages. Every answer needs a confidence score, so the textual-only confidence basis will gain an explicitly defined evidence-completeness score, never an invented probability. Merge of `feat/evaluate` preserves both README sections; its 74 combined tests passed before confidence changes. The frozen private manifest was not found at the expected repository locations and has not been read. Next: verify the product changes, run the local-model development comparison, build the honest replay demonstration and final deck, then prepare the actual submission without inventing physical or blind results.

### 2026-12-06 · Member 2/3 photo and view software verified
Release record: product PR #5 is merged into `main` at `aa2ef675cf31f03696b41df92b706de725ffcd67`. The component tag is `member-2-and-3-ready-2026-12-06`; it explicitly leaves physical camera and practitioner gates open. This is not the final full-team code/model freeze.
Product: [PR #5](https://github.com/dakshverma-dev/Kaya-Hack/pull/5), commits `dc2dc20`, `843174f`, `e10ece8`. Added local Tesseract extraction, metadata stripping/orientation, immutable original/crop evidence, preview-before-apply, paired local uploads, the staging board, source/crop/full-frame navigation, cached replay, printable staging sheets and physical label cards. `photo_start` has no typed J17/J18/J19 sightings; the photo smoke goes from neither to B via J17, then A via J18, with B preserved under its reservation.
Evidence: `python -m unittest discover -s tests` → **61 tests OK**. `python -m kitproof.mcp_smoke` and `python -m kitproof.photo_smoke` → **passed** with real separate-process stdio MCP. The latter performs actual OCR on five explicitly synthetic cards; unreadable J1?, unknown J42, duplicate/stale J17 and source hash verification all pass. Headless Chromium checks desktop and 390px phone layouts, upload preview, B→A, replay idempotence, reload preserving a snapshot, source crops/full frames, reservations and unknown IDs; no console errors. Printed output: staging sheet one A4 page; label cards one page plus a capture-instruction page, all visually inspected.
Clean install: archived final committed source, created a fresh Windows/Python 3.13 environment and installed only requirements. `pip check`, **61 tests**, setup/seed and both external MCP checks pass. The existing verified Tesseract 5.5.3/English engine is discovered through its Windows installation record; this is a fresh Python environment on the same computer, not a second-device test. CI passes on Windows and Ubuntu for exact head `e10ece8` ([run](https://github.com/dakshverma-dev/Kaya-Hack/actions/runs/47555106509)).
Failure found and fixed: the first clean-source OCR setup hit Windows error 740 when Python directly launched the installer. Windows setup now reuses a registered installation, refuses silent replacement or an incomplete target, and delegates a first install's elevation manifest to Windows when required. The original local OCR installation was retained. An installer test was stopped after its replacement behaviour was discovered; no replacement is part of the documented reuse path.
Compatibility: a temporary copy overlays Member 4's unchanged `evaluate.py`, `baselines.py`, `tests/test_evaluate.py` and `data/dev/` from `70f58c4`; **74 tests OK**. The unchanged 24-scene practice fingerprint is `16055013184bff8b7ecab901c77f80efcaf97e96c59901de0837bf8f12adf227`: exact **24/24**, false-ready **0/23**, review **7/7**, next check **6/6**, unsupported picks **0**. This is a development result in a combined copy, not a blind score or a merge of Member 4's branch. A trial merge had a README-only conflict and was aborted before overlay testing; a future evaluation PR must preserve both README sections.
Configuration: deterministic decision core; no generative model; local Tesseract 5 (Windows runtime 5.5.3.20260724), English, PSM 11, minimum word score 85; no digit repair/fuzzy ID matching. API cost zero. Cold-copy OCR process times were approximately **0.36–0.42 seconds per synthetic image**, including process startup; no camera latency or production throughput is claimed.
Still open: genuine physical photo captures, a fresh-camera-photo challenge, actual phone/network trial and a real storekeeper walkthrough. No physical objects, practitioner quote, live-camera success, blind score or final full-team freeze was invented. The user had no known photos available. The exact physical trial and feedback steps are prepared in `docs/PHOTO_CAPTURE.md`.

### 2026-12-05 · Member 2 and Member 3 integration started
Daksh requested completion of his remaining work and Member 3's assignment. Taking that scope on `feat/photos-and-views`, from `main` at `b38ba5e`. First checks: clean product working tree; all seven remote branches inspected; no committed photo reader, upload page, evidence view or printable sheet. Member 4 has now merged the 24 practice scenes into `feat/evaluate` (`70f58c4`); that work remains separately owned. This work will preserve the decision function and publish evidence for duplicate handling, unreadable input, reservations and source lookup. Real camera evidence and practitioner feedback are not yet available. Next: implement and test the photo/view boundary, then run it through the existing external MCP server.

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

### 2026-12-02 · Scoring tool, delivery-note baseline and practice scenes (feat/evaluate)
Changed (on branch `feat/evaluate`, commit `76ed336`, PR into `main` pending): added `kitproof/evaluate.py` (scorecard plus a freeze fingerprint), `kitproof/baselines.py` (Baseline 2, "trust the delivery note"), 12 practice scenes in `data/dev/` (3 each: clean, duplicate, ambiguous, competing), `tests/test_evaluate.py` and README commands. Scenes may now carry an optional `"slip": {"count": N}` field; KitProof ignores it, as it should.
Checked (real output, decision level, typed-in observations, not photos): `python -m unittest discover -s tests` → `Ran 20 tests ... OK`. `python -m kitproof.evaluate run data/dev/manifest.json` → kitproof: exact 12/12, false-ready halls 0/11, decisive coverage 9/9, ambiguous sent to review 3/3, useful next check 2/3, promised units without evidence 0. slip_count: exact 6/12, false-ready 6/11, review 0/3, unsupported units 25. Practice-set fingerprint (line-ending neutral): `a183741771e8f514a60fc1c6c4eaf856a7aa6cbdd42808fa503266889e91d4be`.
Caveat: these 12 scenes were written by the same AI teammate that wrote KitProof, so 12/12 is a development check, not a result. Only the frozen blind set gives reportable numbers.
Open or blocked: (1) the `dev_08` next-check gap above, for Member 2; (2) Baseline 1 ("just ask the AI") needs an API key in `.env` and a budget from Member 1; (3) the blind set must be written by Member 4 only.
Next reproducible step: Member 4 writes the blind scenes in `data/blind/` (same format as `data/dev/`), then runs `python -m kitproof.evaluate fingerprint data/blind/manifest.json` and records the result here before anyone tunes KitProof.

### 2026-11-30 · Correction: commit IDs changed (co-author line removed)
Changed: at the team's request, the AI co-author line was removed from every commit message on `main` and `prompts-and-docs`. That rewrote history and required a force push (`--force-with-lease`). The files in every commit are identical. Commit IDs cited in earlier entries are now stale: main's product-only commit `2845d88` is now `5bc9ae1`, and the docs-branch commit `2b561af` is now `51033af`. The base `6b9b0eb` is unchanged.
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
