# KitProof

**It promises an electrical crew a complete set of materials for the next shift only when it can prove every unit, and it names the one check that would change its answer.**

KitProof is our entry for the **Kaya AI Grand Challenge, Track 02 · Contextual Intelligence**. It combines object photos from the stores area, the accepted-item tally, the approved bill of materials and existing reservations into a staging proposal for the superintendent. That proposal says which data hall can receive a complete kit, which physical units to pick, the evidence behind each one and, when the evidence falls short, the single check a storekeeper should do next.

## Run it (Python 3.8+, no packages or keys needed)

```bash
# Run the tests: 20 cases, covering the 8 evaluation scenes, the tool layer and the scoring tool
python -m unittest discover -s tests -v

# Run the original allocation example: 5 worked cases
python fixtures/check_example.py

# Call the tools from the command line (the same functions the MCP server exposes)
python -m kitproof.tools assess_staging fixtures/snapshot_b_only.json
python -m kitproof.tools explain_change fixtures/snapshot_b_only.json fixtures/snapshot_j18.json
```

On the first snapshot, `assess_staging` promises **hall B only**. There is one verified unit, J17. It was photographed twice and counted once. `explain_change` shows the proposal moving from **B to A** once a fresh J18 is verified at rack R2.

**MCP.** `kitproof/mcp_server.py` exposes the same three tools (`observe_delivery`, `assess_staging` and `explain_change`) over the Model Context Protocol. It requires `mcp==2.3.0` and **has not yet been verified against a running SDK**. Until it has, the command line above is the proven path.

## Score it

```bash
# Score KitProof and the "trust the delivery note" baseline on the 12 practice scenes
python -m kitproof.evaluate run data/dev/manifest.json

# Print the fingerprint that proves a test set hasn't changed since it was frozen
python -m kitproof.evaluate fingerprint data/dev/manifest.json
```

The scorecard reports exact decisions, false-ready halls (promising a hall materials the evidence doesn't support), decisive coverage, ambiguous scenes sent to review, whether a useful next check was named, promised units without evidence, latency and cost. These practice scenes use typed-in observations rather than photos, and the team wrote them, so they are a development check, not a result. Results we report come from the secret test set in `data/blind/`.

## What's in this repository

| Path | What it is |
| --- | --- |
| `kitproof/models.py` | Data records: photo sighting, stock event, reservation, requirements, priority policy |
| `kitproof/eligibility.py` | Decides which units are proven and usable: deduplication, abstention, newer events win |
| `kitproof/allocation.py` | Chooses which halls can be promised a complete kit, respecting reservations and priority |
| `kitproof/tools.py` | The three tools as plain functions, plus the command-line runner |
| `kitproof/mcp_server.py` | MCP adapter for the same three tools (unverified) |
| `kitproof/evaluate.py` | Scoring tool: runs systems over a set of scenes and prints a scorecard |
| `kitproof/baselines.py` | Systems the scoring tool can run, including the "trust the delivery note" baseline |
| `tests/` | Automated tests |
| `fixtures/` | Sample project data and the original allocation example |
| `data/dev/` | 12 practice scenes with expected answers (the secret test set goes in `data/blind/`, which is never committed) |

**Not built yet:** verified MCP transport, CSV import and SQLite snapshots, photo label reading, the printable staging sheet and phone page, the blind test set and the "just ask the AI" baseline.

## Team documents

The specifications, the team log and each member's prompt live on the **[`prompts-and-docs`](https://github.com/dakshverma-dev/Kaya-Hack/tree/prompts-and-docs)** branch. Contributors should read [AGENTS.md](AGENTS.md) first.

[Official challenge](https://kaya-ai-grand-challenge.devpost.com/) · [Rules](https://kaya-ai-grand-challenge.devpost.com/rules) · [Judging](https://kaya-ai-grand-challenge.devpost.com/resources) · [Schedule](https://kaya-ai-grand-challenge.devpost.com/details/dates)
