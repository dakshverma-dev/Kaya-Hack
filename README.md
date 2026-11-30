# KitProof

**Which electrical crew can the superintendent promise a complete set of materials to for the next shift?**

KitProof is the team’s entry for **Kaya AI Grand Challenge, Track 02 · Contextual Intelligence**. It will combine photos taken in stores with an accepted-item tally, an approved bill of materials and existing reservations. Amber gets a feasible staging proposal, the proof behind it and the next observation worth requesting.

## Start here

1. Read the [product brief](docs/PRD.md) for the user, decision and scope.
2. Walk through the [sample project](fixtures/README.md). Run `python3 fixtures/check_example.py` from this directory with Python 3.8+. No packages or keys are needed.
3. Open [progress.md](progress.md) for current progress and strategy, then choose an unfinished gate in the [build plan](docs/BUILD_PLAN.md).
4. Follow [AGENTS.md](AGENTS.md) for updates and handoffs. It applies to humans and coding agents.

| When you need to… | Open |
| --- | --- |
| Implement the tool interface and stock rules | [Engineering contract](docs/ENGINEERING.md) |
| Decide whether a build works on fresh inputs | [Acceptance and evaluation](docs/EVALUATION.md) |
| Prepare the video, deck, repository and finale | [Demo and submission](docs/SUBMISSION.md) |
| Discuss buyers, value or a future pilot | [Business Model Canvas](docs/BMC.md) |

## Run the decision core (no packages or keys needed)

The honest staging decision is implemented and tested in the `kitproof/` package.

```bash
# 1) Run the test suite (14 cases: the 8 EVALUATION scenes + the tool layer)
python -m unittest discover -s tests -v

# 2) Run the original allocation fixture (5 worked cases)
python fixtures/check_example.py

# 3) Call the tools from the command line (the same functions the MCP server exposes)
python -m kitproof.tools assess_staging fixtures/snapshot_b_only.json
python -m kitproof.tools explain_change fixtures/snapshot_b_only.json fixtures/snapshot_j18.json
```

`assess_staging` on the first snapshot promises **hall B only** (one verified unit, J17, seen twice and deduped). `explain_change` shows the proposal move from **B to A** once a fresh J18 is verified at rack R2 — the demo's key moment.

**MCP:** `kitproof/mcp_server.py` binds these same three tools (`observe_delivery`, `assess_staging`, `explain_change`) to the Model Context Protocol. It needs `mcp==2.3.0` (`pip install mcp==2.3.0`) and is **not yet verified against a running SDK** — the CLI above is the proven path until then (see [progress.md](progress.md)).

**Current deliverable:** team specification, a tested decision core and a callable tool/CLI layer. The photo/OCR pipeline, MCP transport verification, SQLite persistence and the end-user application are the remaining build milestones. Live progress belongs in [progress.md](progress.md).

[Official challenge](https://kaya-ai-grand-challenge.devpost.com/) · [Rules](https://kaya-ai-grand-challenge.devpost.com/rules) · [Judging](https://kaya-ai-grand-challenge.devpost.com/resources) · [Schedule](https://kaya-ai-grand-challenge.devpost.com/details/dates)
