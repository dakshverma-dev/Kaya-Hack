# KitProof

**Promise a crew a complete set of materials only when every physical unit has proof. Show the one check that could change the answer.**

Kaya AI Grand Challenge · Track 02, Contextual Intelligence. KitProof combines accepted tallies, object sightings, complete material lists, shift priorities and existing reservations into an **advisory** staging proposal. It never writes reservations or dispatches crews.

## Install and run

Use **Python 3.10+**; the verified cold-install environment is Windows with Python 3.13. No API key is needed. From a checkout, run these PowerShell commands:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m kitproof.seed
.\.venv\Scripts\python.exe -m kitproof.mcp_smoke
```

On macOS/Linux use `.venv/bin/python` instead of `.\.venv\Scripts\python.exe`. That platform has not been cold-tested here. `requirements.txt` pins `mcp==2.3.0`; `constraints.txt` records the tested dependency versions (the Windows dependency has a platform marker).

The seed creates `.kitproof/kitproof.sqlite3` and prints three immutable snapshot IDs:

| Seed name | Expected simultaneous proposal |
| --- | --- |
| `b_only` | B; the two J17 sightings count once |
| `j18` | A; J18 adds the second shared kit |
| `reserved_b` | B; J17 remains reserved for B |

Dedicated rails are included as separate BOM lines and verified units. Removing a rail blocks that hall. J19 remains unverified despite appearing on the slip and tally. Rerunning the seed preserves the same IDs for the same input bytes and creates no duplicate events. IDs include the project, complete inputs and revisions; paths and wall-clock time do not affect them.

**The seed is synthetic recorded replay, with typed observations and no photos or OCR.** `replay-*` image hashes are labels for this fixture, not claims of real image evidence. Member 3 supplies permissioned object-only photos and label extraction. No model, OCR, live inference or blind-evaluation result is claimed here.

## External MCP client

`python -m kitproof.mcp_smoke` is a runnable external SDK client. It launches a **separate server process from another working directory**, discovers the tools and verifies B → A → reserved B, idempotent observation replay, source resolution, project isolation, structured errors and the original JSON interface. It uses a temporary database and leaves the demo database untouched.

The server uses the installed SDK's `mcp.server.MCPServer` and explicit structured outputs. See the [official Python SDK](https://github.com/modelcontextprotocol/python-sdk). To connect another stdio MCP host, put this server entry in its `mcpServers` configuration (replace the absolute paths with your checkout):

```json
{
  "mcpServers": {
    "kitproof": {
      "command": "D:/hackathon/KAYA NEW/.venv/Scripts/python.exe",
      "args": [
        "D:/hackathon/KAYA NEW/run_mcp.py",
        "--db",
        "D:/hackathon/KAYA NEW/.kitproof/kitproof.sqlite3"
      ]
    }
  }
}
```

The absolute entry point works without a host-specific working-directory setting. The server speaks stdio and reserves stdout for MCP. Run the seed first, then use its printed IDs:

| Tool | Stored-project arguments |
| --- | --- |
| `assess_staging` | `{"project":"two-halls","snapshot":"<b_only ID>"}` |
| `observe_delivery` | `{"project":"two-halls","snapshot":"<old ID>","observation":{...}}` |
| `explain_change` | `{"project":"two-halls","old_snapshot":"<old ID>","new_snapshot":"<new ID>"}` |
| `resolve_source` | `{"project":"two-halls","reference":"<reference from a finding>"}` |

`assess_staging` also accepts optional `requested_packages: ["A"]`; it still respects reservations belonging to every other hall.

The first three also accept the original JSON snapshots: `snapshot` may be an object; `old_snapshot` and `new_snapshot` may both be objects. This keeps Member 4's harness compatible. JSON-only replay assumes caller-prepared observations; the stored-project path verifies their sources and derives tally acceptance. These modes are intentionally explicit in the call arguments.

`assess_staging` includes the snapshot ID, advisory mode, BOM revisions, physical assignments, per-hall gaps, evidence, review requests, alternative single-hall plans and the next useful check. Alternatives are **not simultaneous commitments**. Equal-priority best plans return `tied_plans`, require human review and promise no arbitrary winner. A missing snapshot/source returns `error.code` and a repair check, never a ready decision.

## Import project records

The decision path, CSV importer and SQLite tools use only Python's standard library; MCP is optional for these commands:

```powershell
python -m kitproof.project import my-project fixtures/project
python -m kitproof.project assess my-project <snapshot-id>
python -m kitproof.project explain my-project <old-id> <new-id>
python -m kitproof.project resolve my-project <source-reference>
```

Put `--db <path>` **before** the subcommand to choose a database. An import is one complete active revision, not an incremental patch. Empty optional tables still need their header. Use the seven CSV files in `fixtures/project/` as templates:

| File | Required columns |
| --- | --- |
| `bom.csv` | `hall,revision,item_id,quantity,unit,effective_time` |
| `slip.csv` | `unit_id,item_id,quantity,effective_time` |
| `tally.csv` | `unit_id,item_id,quantity,state,effective_time` |
| `schedule.csv` | `hall,priority,effective_time` |
| `reservations.csv` | `unit_id,hall,effective_time` |
| `observations.csv` | `event_id,unit_id,station,image_hash,time,evidence_quality` |
| `events.csv` | `event_id,type,unit_id,time,hall` |

Times are nonnegative integer project ticks. Quantities are positive integers. Each BOM hall needs exactly one active revision and one schedule row. Lower priority numbers win; equal numbers remain tied. The demo supports indivisible accepted units (`unit=kit`), one item per physical unit. A tally quantity other than one needs review; it never multiplies a single physical ID. Tally states are `accepted`, `quarantined`, `unknown`; the latest effective row wins, with conflicting equal-time rows excluded conservatively. A slip never establishes contents acceptance or location.

Event types are `observed`, `transferred`, `reserved`, `issued`, `quarantined`, `released`. `transferred.hall` names the new station; `reserved.hall` names the owning hall. A release cancels a hold; an issue is terminal in this scope. Conflicting reservation owners fail import instead of silently taking the last row. Reimport rejects a dropped reservation or stock event; a new complete revision must retain their history; there is no automatic cancellation or warehouse write-back.

An optional `asset` column in the observation CSV names an object-only crop **inside the import directory**. Set `image_hash` to its SHA-256. The importer checks the bytes, rejects directory escapes, and archives the crop. Strip identifying metadata before import. Every CSV row receives `sha256:<original file hash>#row:<logical CSV record number>`. The database keeps the original file bytes, parsed row and crop bytes, so source lookup survives moving/deleting the import folder. An asset resolves to base64 bytes plus its original filename and hash. A row with a crop includes `asset_ref`; resolve that reference next. References and events are scoped by project.

Malformed inputs, unresolved sources, conflicting event identities and invalid BOM lines abort the transaction. Replaying the same event is a no-op; changing its physical reading under the same `event_id` is an error. A record's source pointer can change across CSV revisions, but the reading cannot. Snapshots are immutable; older proposals remain explainable after reimports.

## Observation handoff to Member 3

After label extraction, use this exact reading shape:

```json
{
  "event_id": "capture-004",
  "unit_id": "J18",
  "station": "R2",
  "image_hash": "<SHA-256 of the supplied crop bytes>",
  "time": 4,
  "evidence_quality": "legible"
}
```

Use `unit_id: null` and `evidence_quality: "unreadable"` or `"ambiguous"` when unresolved. Never guess the physical ID. Save the reading as `reading.json`, then register and assess the crop:

```powershell
python -m kitproof.project observe two-halls <old-snapshot-id> reading.json path/to/crop.png
```

For an application, call `Store.register_observation(project, reading, crop_path)` at the local upload boundary. It archives the crop and returns the reading with a `source`; pass that result to MCP `observe_delivery`. The stored tool checks the reading against its archived source, derives `contents_accepted`, item and acceptance references from the current tally, and returns a new snapshot. Client-supplied acceptance fields are rejected. Observe only branches evidence; it does not confirm a reservation.

Unknown labels produce a sourced closer-crop request without increasing stock. `would_change_plan` is a simulated outcome, not a probability or guarantee. For unknown identities it stays false: a clearer crop might reveal a unit already counted. Known checks that could change the selected or tied plans rank first, then effort: tally check, location check, readable crop. Findings expose a textual confidence basis; no unmeasured probability is attached.

## Original JSON examples

```powershell
python fixtures/check_example.py
python -m kitproof.tools assess_staging fixtures/snapshot_b_only.json
python -m kitproof.tools explain_change fixtures/snapshot_b_only.json fixtures/snapshot_j18.json
```

These minimal examples retain the original single-item interface. The CSV seed adds the complete rail requirements and source navigation.

## Score it

```powershell
# Score KitProof and the "trust the delivery note" baseline on the 24 practice scenes
python -m kitproof.evaluate run data/dev/manifest.json

# Print the fingerprint that proves a test set hasn't changed since it was frozen
python -m kitproof.evaluate fingerprint data/dev/manifest.json

# Check a test set's format without running KitProof or any baseline
python -m kitproof.evaluate check data/blind/manifest.json
```

The scoring tool reads two layouts: the practice set's `scenes` (one file per scene) and the blind set's `cases` (everything in one file, with a `snapshot` per case). See the top of `kitproof/evaluate.py` for both. Systems only ever receive a case's snapshot, never its expected answer.

The scorecard reports exact decisions, false-ready halls (promising a hall materials the evidence doesn't support), decisive coverage, ambiguous scenes sent to review, whether a useful next check was named, promised units without evidence, latency and cost. The practice scenes in `data/dev/` use typed-in observations rather than photos, and the team wrote them, so they are a development check, not a result. Results we report come from the secret test set in `data/blind/`, which is never committed.

## Remaining team work

Real photographs, OCR, phone/print views belong to Member 3; independent blind evaluation and the video belong to Member 4. Product-wide code/model freeze is the team's 4 Dec gate, not implied by completing this component. The MCP smoke test verifies transport and deterministic replay, not a particular desktop host or real photo inference.

Specifications and the shared log live on [`prompts-and-docs`](https://github.com/dakshverma-dev/Kaya-Hack/tree/prompts-and-docs). Read [AGENTS.md](AGENTS.md) before contributing.
