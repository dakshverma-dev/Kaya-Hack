<a id="top"></a>

<p align="center">
  <img src="assets/readme/hero.svg" alt="KitProof: promise a crew a complete kit only when every carton has proof" width="100%">
</p>

<p align="center">
  <a href="https://kitproof-field.vercel.app"><img src="https://img.shields.io/badge/Live_App-kitproof--field.vercel.app-2d5a3d?style=for-the-badge" alt="Open the live app"></a>
  <a href="https://kitproof-field.vercel.app/field-kit"><img src="https://img.shields.io/badge/Field_Kit-Printable_Labels_%26_QR-8f6f32?style=for-the-badge" alt="Field test kit"></a>
  <a href="#remote-mcp-in-one-line"><img src="https://img.shields.io/badge/Remote_MCP-7_Tools_Live-1c2230?style=for-the-badge" alt="Remote MCP"></a>
  <a href="#results-we-measured"><img src="https://img.shields.io/badge/Dev_Scenes-24%2F24_Exact_%C2%B7_0_False_Ready-2d5a3d?style=for-the-badge" alt="24 of 24 development scenes"></a>
  <a href="#results-we-measured"><img src="https://img.shields.io/badge/Real_Photos-907_Tested_%C2%B7_91.7%25_Prec.-8f6f32?style=for-the-badge" alt="907 real photos tested"></a>
</p>

<p align="center">
  <a href="#the-problem-on-site"><b>Problem</b></a> &nbsp;·&nbsp;
  <a href="#hard-product-invariants"><b>Invariants</b></a> &nbsp;·&nbsp;
  <a href="#what-the-app-looks-like"><b>App Tour</b></a> &nbsp;·&nbsp;
  <a href="#the-site-in-3d"><b>3D Site Map</b></a> &nbsp;·&nbsp;
  <a href="#architecture"><b>Architecture</b></a> &nbsp;·&nbsp;
  <a href="#results-we-measured"><b>Measured Results</b></a> &nbsp;·&nbsp;
  <a href="#remote-mcp-in-one-line"><b>MCP</b></a> &nbsp;·&nbsp;
  <a href="#quick-start"><b>Quick Start</b></a> &nbsp;·&nbsp;
  <a href="#the-team"><b>The Team</b></a> &nbsp;·&nbsp;
  <a href="#technical-reference"><b>Technical Reference</b></a>
</p>

<br>

## Guided demo and hosted build

The field-notebook interface follows the supplied Anthropic design reference.
Choose **Try the guided demo** to open four generated warehouse scenes with reviewed
sample readings. Save J17 at the gate, J17 at R1, J18 at R2, then the covered label:
the plan becomes B, stays B, becomes A, and stays A. These are explicitly marked
`reviewed_demo`; they are neither camera photos nor OCR successes. Each reading
has an archived source. Ordinary uploads still run Tesseract and can abstain.

The shift briefing comes directly from the saved plan and links to its evidence,
so it works without a model API key. Optional model features appear when configured.
The CSV slip-count comparator also accepts per-item row inputs.

For Vercel, link a separate project, attach a **private** Blob store (sets
`BLOB_READ_WRITE_TOKEN`), then run `vercel deploy`. `api/index.py` loads the same
ASGI app, writes mutable files under `/tmp/kitproof`, and restores workspaces from
private Blob storage. Linux uses the pinned `tesserocr` wheel and bundled English
language data; Windows keeps its existing Tesseract CLI. QR support needs the
optional OpenCV dependencies in `requirements-hosted.txt`. Verify pages, assets,
saved state, uploads and MCP after each deployment. Physical/practitioner trials
and independent blind scoring remain separate from this demonstration.

## The problem on site

A delivery note says eleven cartons arrived. The foreman sends Crew A to Hall A. Two hours later the crew finds one breaker carton was never unloaded, one sits on hold for a torn wrapper and one was quietly promised to Crew B yesterday. The shift is lost to paperwork that looked complete.

**KitProof sends a crew only when every carton it needs has proof**: an accepted tally row, a readable label photographed on a known rack, and no hold or prior reservation. When the answer is uncertain, it names the one check a storekeeper can make in a minute that could change the plan.

<p align="center"><img src="assets/readme/section-problem.svg" alt="Paperwork guessing versus KitProof evidence" width="100%"></p>

The plan is advisory. KitProof never writes reservations or dispatches anyone, and every pick it proposes leads back to the exact row, photo or floor event behind it.

<p align="center"><img src="assets/readme/workflow.svg" alt="Add project records, check cartons on site, take a complete pick list" width="100%"></p>

## Hard product invariants

<p align="center"><img src="assets/readme/invariants-banner.svg" alt="Five non-negotiable KitProof product invariants" width="100%"></p>

<p align="center"><img src="assets/readme/divider.svg" alt="" width="100%"></p>

## What the app looks like

<p align="center"><img src="assets/readme/screens/plan.png" alt="Shift plan: Crew B has a complete kit" width="100%"></p>
<p align="center"><sub><b>Shift plan.</b> One sentence answer first: which crew has a complete kit, with the print and audit-pack buttons beside it.</sub></p>

<table>
<tr>
<td width="50%"><img src="assets/readme/screens/evidence.png" alt="From delivery note to pick list"><br><sub><b>Carton evidence.</b> Per item: delivery note → accepted tally → readable sighting → verified → picked, with every gap linked to its record.</sub></td>
<td width="50%"><img src="assets/readme/screens/checks.png" alt="Storekeeper checks"><br><sub><b>Storekeeper checks.</b> Open checks ranked by whether they could change the plan, with assignee, status and a printable round.</sub></td>
</tr>
<tr>
<td><img src="assets/readme/screens/hold.png" alt="Plan after a hold"><br><sub><b>Record a stock event.</b> A hold on J17 from the floor creates a new saved plan, and the banner turns to “No crew has a complete kit yet”.</sub></td>
<td><img src="assets/readme/screens/history.png" alt="Plan history"><br><sub><b>Plan history.</b> Every saved plan, with an exact comparison of what one photo reading or event changed.</sub></td>
</tr>
<tr>
<td><img src="assets/readme/screens/records.png" alt="Project records"><br><sub><b>Project records.</b> Material lists, tally, delivery note, priorities and reservations, each row kept with its source hash.</sub></td>
<td><img src="assets/readme/screens/accuracy.png" alt="Accuracy and system"><br><sub><b>Accuracy &amp; system.</b> The 24 development scenes re-run live, real-photo results, field trials, and every engine with latency and cost.</sub></td>
</tr>
<tr>
<td><img src="assets/readme/screens/signin.png" alt="Sign in"><br><sub><b>Accounts.</b> scrypt passwords, signed sessions, lockout, and a workspace saved to private Vercel Blob storage.</sub></td>
<td><img src="assets/readme/screens/print.png" alt="Printable staging sheet"><br><sub><b>Print sheet.</b> The exact saved plan on paper for the floor, with cited sources and unresolved checks.</sub></td>
</tr>
</table>

### Built for one-handed use on site

<p align="center"><img src="assets/readme/screens/phones.png" alt="KitProof on a phone: plan, checks, evidence and photo sheet" width="100%"></p>
<p align="center"><sub>Bottom tab bar, thumb-reach camera button, bottom-sheet dialogs, card tables and an installable PWA that never caches a plan.</sub></p>

## The site in 3D

<p align="center"><img src="assets/readme/site-map-3d.svg" alt="Isometric site map with gate G1, racks R1 to R4 and halls A, B and C" width="100%"></p>

This is the self-prepared two-zone laydown the field test recreates with real boxes: a delivery at **Gate G1**, cartons on **racks R1–R4**, and three crews waiting in **Halls A, B and C**. A phone reads each carton label together with its rack card. Hall B is sent only after every carton it needs is proven; Hall A stays blocked until its breaker is sighted.

## How a carton earns its place

<p align="center"><img src="assets/readme/evidence-funnel-3d.svg" alt="Evidence funnel from delivery note to pick list" width="100%"></p>

<p align="center"><img src="assets/readme/divider.svg" alt="" width="100%"></p>

## Architecture

<p align="center"><img src="assets/readme/architecture-3d.svg" alt="Four-layer isometric architecture" width="100%"></p>

| Layer | Built with |
| --- | --- |
| People &amp; agents | Phone PWA, desktop browser, printed sheets, any MCP client |
| Services | Python · Starlette + uvicorn web app, stateless Streamable HTTP MCP at `/mcp`, Tesseract OCR (2-of-3 consensus) + OpenCV QR/barcode, Hugging Face Inference Providers (advisory only) |
| Decision core | Eligibility rules, exact pruned depth-first allocation (checked against brute force on 2,500 random cases), next-check ranking, delivery reconciliation |
| Evidence &amp; storage | SQLite with immutable content-addressed snapshots, source rows with SHA-256, metadata-free photo archive, Vercel Blob for accounts and guests |
| Hosting | Docker container on Vercel, `python:3.13-slim` with `tesseract-ocr` |

## Results we measured

<p align="center"><img src="assets/readme/accuracy-chart.svg" alt="Exact decisions and false-ready halls" width="100%"></p>

<p align="center"><img src="assets/readme/real-photos-chart.svg" alt="Label reader on 907 real photographs, before and after" width="100%"></p>

> **Honest scope:** The 24 scenes were written by the team as development checks, not a blind test. The 907 photos are real camera images of printed numbers from public Hugging Face datasets (`MiXaiLL76/TextOCR_OCR`, `MiXaiLL76/ICDAR2015_OCR`), used for evaluation only and never committed. The confidently-wrong reads dropped from **25 to 11** (raising precision from **78.3% to 91.7%**) because two of three OCR passes must agree before a label counts.

## Real-world field test

<p align="center"><img src="assets/readme/screens/field-kit.png" alt="Printable field test kit" width="100%"></p>

`/field-kit` prints 12 carton labels and 4 rack cards with large text and QR codes for the self-prepared `fixtures/field_test` project, with traps built in: a quarantined carton, one not accepted on the tally, one missing from the delivery note and one already reserved for Crew B. **Start the field test**, photograph about 36 cartons across light, distance, angle and label condition, and every attempt is scored and exportable as CSV.

## Remote MCP in one line

Any MCP client can ask the same decision core the web app uses:

<p align="center"><img src="assets/readme/mcp-terminal.svg" alt="Animated remote MCP tool call trace" width="100%"></p>

```text
https://kitproof-field.vercel.app/mcp
```

Tools: `assess_staging`, `observe_delivery`, `explain_change`, `reconcile_delivery`, `list_checks`, `simulate_check`, `resolve_source`. The stdio server (`python -m kitproof.mcp_server`) exposes the same Store.

## Feature list

<table>
<tr><td width="33%" valign="top">

**Planning**
- Complete-kit decision per crew
- What if this check passes?
- Priority what-if
- Plan history and compare
- Printable pick list
- Hash-verified audit pack

</td><td width="33%" valign="top">

**On site**
- Phone camera reading with preview
- QR and barcode labels
- Site label masks (`PKG-####`)
- Record issue, hold, move, reserve
- Storekeeper round with assignees
- Field test kit and scoring

</td><td width="33%" valign="top">

**Platform**
- Accounts across devices
- Private guest workspaces
- Remote and stdio MCP
- ISO 8601 or ordered timestamps
- CSV import with source hashes
- Optional HF briefing and Q&amp;A, ID-checked

</td></tr>
</table>

## Quick start

<p align="center"><img src="assets/readme/quickstart-terminal.svg" alt="Animated quick start commands for local and Docker setup" width="100%"></p>

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m kitproof.web --public --port 7860   # open http://localhost:7860
```

Or with Docker: `docker build -t kitproof . && docker run -p 7860:7860 kitproof`. Windows commands and every option are in the [technical reference](#technical-reference).

<p align="center"><img src="assets/readme/divider.svg" alt="" width="100%"></p>

## The team

<p align="center"><img src="assets/readme/team-showcase.svg" alt="KitProof team: Shristi Choudhary, Yash Jindal, Daksh Verma, Kartik Chilkoti" width="100%"></p>

### What we built together

| Area | Work |
| --- | --- |
| Product and decision rules | Problem framing, product invariants, the evidence funnel and the one-check rule |
| Decision core | Eligibility, exact allocation with reservations, next-check ranking, reconciliation |
| Evidence pipeline | Local OCR consensus, QR/barcode reading, site label masks, photo archive, source hashes |
| Web and phone app | Classical ledger interface, phone layout and PWA, print sheets, accounts |
| Agents and models | Stdio and remote MCP servers, Hugging Face briefing, Q&amp;A and vision cross-check |
| Evaluation | 24 development scenes, 907 real photos, the field test kit and its scoring |

<br>

---

## Technical reference

Expand any section below for the full engineering reference: Windows install, the MCP client, CSV imports, scoring, the photo pipeline, hosting, accounts and model features.

<details>
<summary><b>The workflow &amp; Windows install / seed snapshots</b></summary>

### The workflow

1. **Add project records.** In the app, choose **New project**, download the blank CSV templates and import the seven files together. Review each crew's material list, the accepted tally, delivery note, shift priority and reservations under **Project records**. Imported records retain their source rows and hashes.
2. **Check the cartons.** Choose **Add carton photo**, photograph one label and its rack card, then check the reading before saving. A repeated J17 sighting updates the same physical unit. An unreadable label stays unresolved. Capture order means when the photo was taken relative to the other project sightings; older photos must keep their earlier order.
3. **Review the pick list.** **Shift plan** shows which crew has a complete kit, verified quantities against requirements and the useful next check. Open **View proof** on a pick or search **Carton evidence**, then **Print pick list** to take the exact saved plan to the floor. **Version history** opens earlier plans.

For a quick demonstration, choose **Try the sample workflow**. It starts without carton sightings and supplies clearly labelled synthetic J17/J18/unreadable cards. The cards run through actual local OCR, with a preview before saving. J17 counts once even when seen at the gate and rack; J18 can change B to A; B's existing reservation remains protected. The **How it works** guide explains the same flow in the app. This is a synthetic software demonstration, not field validation.

### Install and run

Use **Python 3.10+**; the verified cold-install environment is Windows with Python 3.13. No API key is needed. From a checkout, run these PowerShell commands:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m kitproof.seed
.\.venv\Scripts\python.exe -m kitproof.mcp_smoke
```

On macOS/Linux use `.venv/bin/python` instead of `.\.venv\Scripts\python.exe`. That platform has not been cold-tested here. `requirements.txt` pins `mcp==2.3.0`; `constraints.txt` records the tested dependency versions (the Windows dependency has a platform marker).

The seed creates `.kitproof/kitproof.sqlite3` and prints four immutable snapshot IDs:

| Seed name | Expected simultaneous proposal |
| --- | --- |
| `b_only` | B; the two J17 sightings count once |
| `j18` | A; J18 adds the second shared kit |
| `reserved_b` | B; J17 remains reserved for B |
| `photo_start` | Neither; carton sightings must come from new photo readings |

Dedicated rails are included as separate BOM lines and verified units. Removing a rail blocks that hall. J19 remains unverified despite appearing on the slip and tally. Rerunning the seed preserves the same IDs for the same input bytes and creates no duplicate events. IDs include the project, complete inputs and revisions; paths and wall-clock time do not affect them.

**The seed is synthetic recorded replay, with typed observations and no photos or OCR.** `replay-*` image hashes are labels for this fixture, not claims of real image evidence. Member 3 supplies permissioned object-only photos and label extraction. No model, OCR, live inference or blind-evaluation result is claimed here.

</details>

<details>
<summary><b>External MCP client (stdio config &amp; tool arguments)</b></summary>

`python -m kitproof.mcp_smoke` is a runnable external SDK client. It launches a **separate server process from another working directory**, discovers the tools and verifies B → A → reserved B, idempotent observation replay, source resolution, project isolation, structured errors and the original JSON interface. It uses a temporary database and leaves the demo database untouched.

The server uses the installed SDK's `mcp.server.MCPServer` and explicit structured outputs. See the [official Python SDK](https://github.com/modelcontextprotocol/python-sdk). To connect another stdio MCP host, put this server entry in its `mcpServers` configuration (replace `/path/to/Kaya-Hack` with your checkout; on Windows use `.venv/Scripts/python.exe`):

```json
{
  "mcpServers": {
    "kitproof": {
      "command": "/path/to/Kaya-Hack/.venv/bin/python",
      "args": [
        "/path/to/Kaya-Hack/run_mcp.py",
        "--db",
        "/path/to/Kaya-Hack/.kitproof/kitproof.sqlite3"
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

</details>

<details>
<summary><b>Import project records (CSV schema, event rules &amp; SHA-256 provenance)</b></summary>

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

Times are nonnegative integer project ticks (or ISO 8601 date-times when used consistently across a project). Quantities are positive integers. Each BOM hall needs exactly one active revision and one schedule row. Lower priority numbers win; equal numbers remain tied. The demo supports indivisible accepted units (`unit=kit`), one item per physical unit. A tally quantity other than one needs review; it never multiplies a single physical ID. Tally states are `accepted`, `quarantined`, `unknown`; the latest effective row wins, with conflicting equal-time rows excluded conservatively. A slip never establishes contents acceptance or location.

Event types are `observed`, `transferred`, `reserved`, `issued`, `quarantined`, `released`. `transferred.hall` names the new station; `reserved.hall` names the owning hall. A release cancels a hold; an issue is terminal in this scope. Conflicting reservation owners fail import instead of silently taking the last row. Reimport rejects a dropped reservation or stock event; a new complete revision must retain their history; there is no automatic cancellation or warehouse write-back.

An optional `asset` column in the observation CSV names an object-only crop **inside the import directory**. Set `image_hash` to its SHA-256. The importer checks the bytes, rejects directory escapes, and archives the crop. Strip identifying metadata before import. Every CSV row receives `sha256:<original file hash>#row:<logical CSV record number>`. The database keeps the original file bytes, parsed row and crop bytes, so source lookup survives moving/deleting the import folder. An asset resolves to base64 bytes plus its original filename and hash. A row with a crop includes `asset_ref`; resolve that reference next. References and events are scoped by project.

Malformed inputs, unresolved sources, conflicting event identities and invalid BOM lines abort the transaction. Replaying the same event is a no-op; changing its physical reading under the same `event_id` is an error. A record's source pointer can change across CSV revisions, but the reading cannot. Snapshots are immutable; older proposals remain explainable after reimports.

</details>

<details>
<summary><b>Observation handoff, original JSON examples, scoring &amp; evidence limits</b></summary>

#### Observation handoff to Member 3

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

#### Original JSON examples

```powershell
python fixtures/check_example.py
python -m kitproof.tools assess_staging fixtures/snapshot_b_only.json
python -m kitproof.tools explain_change fixtures/snapshot_b_only.json fixtures/snapshot_j18.json
```

These minimal examples retain the original single-item interface. The CSV seed adds the complete rail requirements and source navigation.

#### Score it

```powershell
# Score KitProof and the "trust the delivery note" baseline on the 24 practice scenes
python -m kitproof.evaluate run data/dev/manifest.json

# Print the fingerprint that proves a test set hasn't changed since it was frozen
python -m kitproof.evaluate fingerprint data/dev/manifest.json

# Check a test set's format without running KitProof or any baseline
python -m kitproof.evaluate check data/blind/manifest.json
```

The scoring tool reads two layouts: the practice set's `scenes` (one file per scene) and the blind set's `cases` (everything in one file, with a `snapshot` per case). See the top of `kitproof/evaluate.py` for both. Systems only ever receive a case's snapshot, never its expected answer.

The scorecard reports exact decisions, false-ready halls (promising a hall materials the evidence doesn't support), decisive coverage, ambiguous scenes sent to review, whether a useful next check was named, promised units without evidence, system failures, latency and cost. The 24 practice scenes in `data/dev/` use typed observations and were written by the team. They are development checks, not independent blind or camera accuracy results. The original frozen private manifest was unavailable during the 6 December completion pass; no blind score is claimed.

The optional single-prompt baseline uses an installed local **Gemma 3 4B** through Ollama. Install Ollama and pull `gemma3:4b`, start the local service, then run:

```powershell
python -m kitproof.evaluate run data/dev/manifest.json --systems kitproof,slip_count,single_prompt --out .kitproof/development-results.json
```

It sends the same typed snapshot in one request, with a strict JSON output schema, no tools and no expected answers. Although the model supports vision, this comparison sends no images and cannot measure vision quality. Temperature is 0, seed 17, context 4096 and output limit 768 tokens. Reports record the model digest, prompt/schema hashes, call timings and failure count. Raw requests, responses and normalized outputs are saved under ignored `.kitproof/model-runs/`. Invalid or truncated responses are scored as system failures and never repaired using KitProof. API cost is $0; hardware and electricity are excluded. First/second-pass timings are sequential calls, not individually cold-loaded model calls; Ollama may reuse weights and prompt prefixes. Optional overrides: `KITPROOF_BASELINE_MODEL`, `KITPROOF_OLLAMA_URL` and `KITPROOF_BASELINE_RECORDS`.

To evaluate the original private set, use `python -m kitproof.blind_eval data/blind/manifest.json`. The runner checks the recorded frozen fingerprint before inference, keeps detailed rows private and writes a separate aggregate summary. A missing or changed manifest stops the run; it never manufactures a replacement set.

#### Evidence scores and limits

Findings expose `confidence_score` and `evidence_checks` for readable identity, accepted contents and an undisputed current location. The root `confidence` object averages those completed checks, including unresolved observations as zero. This is **evidence completeness out of 100, not a calibrated probability** of recognition or correctness. Holds, reservations, BOM requirements and allocation rules still decide availability. Source resolution's separate `source_integrity` score means the archived bytes match their SHA-256, not that the source is true.

Real carton photography, a physical phone/network trial, a practitioner walkthrough and the original blind evaluation remain unperformed. The automated photo tests use clearly labelled synthetic image cards. No customer validation, time saved or field accuracy is claimed.

</details>

<details>
<summary><b>Photo capture, local OCR setup, phone pairing &amp; smoke tests</b></summary>

Install the Python dependencies above, then check local OCR. Windows can install the pinned Tesseract build into this checkout's ignored `.tools/` folder:

```powershell
.\.venv\Scripts\python.exe -m kitproof.setup_ocr --install-windows
.\.venv\Scripts\python.exe -m kitproof.web --demo
```

On Ubuntu install `tesseract-ocr` and `tesseract-ocr-eng`; on macOS use `brew install tesseract`. Then use the environment's Python for the commands. `python -m kitproof.setup_ocr` checks the executable and English data. An existing installation can be selected with `TESSERACT_CMD`. The Windows download comes from the official Tesseract 5.5.3 release; its SHA-256 is pinned and verified before installation. Installation refuses an existing incomplete target folder. An existing Windows installation is reused from its recorded path; setup never silently replaces it. A first Windows installation may request normal Windows installation permission. No API key or paid model service is used.

Open the **paired URL printed in the terminal**. The board shows the selected snapshot, complete picks by crew, material gaps, protected reservations, evidence sources and the next useful check. Every source opens its archived row or image. A photo reading also opens the full metadata-free frame and its crop coordinates, OCR word boxes, threshold and extraction method. The URL preserves the selected snapshot; old results remain printable after new observations.

Use **Add a photo** to capture or select one JPEG, PNG or WebP under 12 MB and 24 megapixels. Drag on the preview to choose a crop containing both the carton label and the rack card, or keep the whole image. Set the **capture time**, in the project's integer ticks, to when it was taken: uploading an older photo must not give it a newer capture time. The default next tick is only for a new capture. If the rack card is outside the crop, a person may explicitly enter the rack they physically checked; the saved provenance records this.

For a complete photo demonstration, choose **photo start** in the snapshot selector. It has no J17/J18/J19 sightings. Upload J17 at G1, then the same J17 at R1: only one shared kit is eligible and B becomes ready. Upload unreadable J18, then readable J18 at R2: the first requests review; the second can change the proposal to A. The dedicated rail sightings and project records remain explicitly synthetic in this staged demonstration. Use **reserved b** to show that the same J18 evidence cannot take J17 away from B.

The current label reader handles `J` plus 2–6 digits, and rack/gate cards `R` or `G` plus 1–4 digits, for this staged project. It never repairs an `O` into a zero, matches a partial ID against the tally, or chooses between two visible labels. Words must meet the fixed Tesseract score threshold of 85, which is an unvalidated heuristic, not a probability. Inspect the preview before saving. Unreadable and ambiguous labels keep `unit_id: null`, add a sourced review request and never increase free stock. A missing or conflicting rack prevents application. OCR failure stays unresolved instead of guessing.

**Save observation & reassess** applies the published Member 2 observation contract through `Store.observe`, the same service used by MCP. Acceptance, items and quantities still come only from the current tally. A label for an unknown carton is insufficient to create accepted stock. Proposals remain advisory. **Replay saved reading** reuses archived OCR without another OCR call, retains its original capture time and event ID, and is labelled cached replay.

The server preserves an EXIF-oriented, metadata-free full frame and crop as PNG assets, plus the original input hash. It does **not** retain uploaded raw bytes containing EXIF/GPS/XMP. Pixel content must itself be object-only and permissioned. The source record keeps both assets, pixel crop coordinates, word rectangles, engine/version, OCR timing, input type and any operator-checked rack. These are stored in the project SQLite database, so they survive moving the original file.

To use a phone on the same trusted network:

```powershell
.\.venv\Scripts\python.exe -m kitproof.web --demo --host 0.0.0.0
```

Open a printed **Phone** URL on the phone. The phone's native file input can open its camera or gallery over local HTTP. The paired link grants access to this local project database; share it only with the intended operator. Requests require the paired cookie, an allowed host and the same origin for writes. This is a local demonstration server, not an internet deployment. No public hosting or firewall changes are needed for desktop use; phone access depends on the devices' network and firewall. A new server start uses a new pairing token.

**Print staging sheet** opens a view of that exact saved snapshot, with physical IDs, quantities, racks, gaps, review requests, effective tick and BOM revisions. Use the browser's print dialog to print or save a PDF. **Print carton labels** prepares J17–J19 and G1/R1/R2 cards for physical capture. The sheet and phone view contain no allocation logic.

#### Reproducible photo-boundary checks

```powershell
.\.venv\Scripts\python.exe -m kitproof.photo_smoke
```

This runs **actual local OCR on explicitly synthetic test cards**, archives the image evidence, then sends those exact sourced readings to an external stdio MCP client/server from another working directory. It verifies duplicate J17, stale replay, unreadable input, B → A, a preserved B reservation, unknown J42, old snapshots, source crops and idempotence. `--out result.json` saves its report. It does not validate camera photographs, a physical new-photo challenge, practitioner usability or an independent blind result. CI runs it on Windows and Ubuntu as well as the original MCP smoke and unit tests.

For a command-line camera image, use an existing snapshot ID from the seed or CSV import:

```powershell
python -m kitproof.photos two-halls <snapshot-id> photo.jpg --time 4 --apply
```

`--station R2` means a person physically checked R2. Without `--apply`, this only previews and archives the reading, leaving every stock snapshot unchanged. Use `--synthetic-test` for a generated development input. Committed test-card hashes and the synthetic text banner are also recognised and labelled. Saved readings are available in the board's photo history and in the SQLite `photo_captures` table; the CLI JSON includes the reading, source and provenance. Keep the project database for the recorded replay. No blind data are read.

</details>

<details>
<summary><b>Hosted mode, real-data readiness, floor tools, accounts &amp; advisory HF models</b></summary>

### Hosted demonstration and planning tools

`python -m kitproof.web --public --host 0.0.0.0 --port 7860` runs the hosted mode used by the `Dockerfile`. No pairing link is needed: each browser receives its own private copy of the sample project (a random workspace cookie, kept for 24 hours), so one visitor's readings never change another visitor's plan. **Restore the original sample** in the sidebar resets that copy. Photo reading is limited to 20 photos a minute per visitor and two concurrent OCR jobs. Local mode keeps the printed pairing link exactly as before.

```powershell
docker build -t kitproof .
docker run -p 7860:7860 kitproof
```

#### Real data: site labels, real photos, real timestamps, phones

| Area | What changed | How it is checked |
| --- | --- | --- |
| Site label formats | The reader accepts the project's own unit IDs from its tally, delivery note and sightings (any format, such as `pkg-0042`), and racks seen in its sightings. **Project records → label formats** adds masks for new labels (`#` digit, `A` letter, `?` either, `+` repeat, for example `PKG-####, BAY-#`). Masks compile to escaped patterns, so they cannot hang the server. Separators are ignored only when exactly one known unit matches. | `tests/test_real_data.py` |
| Real photographs | Three OCR passes (original sparse text, enlarged sparse text, enlarged block); a word counts only when two passes agree at score 85. QR codes and barcodes are decoded exactly with OpenCV when installed. | `python -m kitproof.real_photo_eval download && python -m kitproof.real_photo_eval run` on real photographed number crops from Hugging Face (`MiXaiLL76/TextOCR_OCR` and `MiXaiLL76/ICDAR2015_OCR`, `test_numbers`). Results are shown under **Accuracy & system → On real photographs** and stored in `kitproof/real_photo_results.json`. Images are downloaded for evaluation only and never committed. |
| Real timestamps | Every time column accepts an order number or an ISO 8601 date-time (`2026-12-06T08:30+05:30`); one project must use one style. Source rows keep the uploaded text, and comparisons parse both forms. | ISO copy of the fixture gives the same decision |
| Phones | Bottom tab bar, thumb-reach camera button, bottom-sheet dialogs, card tables, safe-area insets, and an installable PWA (manifest, icon, offline shell). The service worker never caches API responses, so a plan always comes from the server. | 390 px layout checked without horizontal scroll |

Still not supported: bulk quantities (each tally row must be one physical unit of quantity 1), and IDs printed across two separated words.

#### Floor tools, accuracy and the remote MCP server

| Feature | Where | What it does |
| --- | --- | --- |
| Record stock event | Page heading (`POST /api/event`) | Issue, hold, release, move or reserve a unit from the floor. The event gets its own archived `operator:` source row and creates a new saved plan with a change explanation. Newer events win, an issue is terminal, and a reservation that conflicts with an existing owner is refused. |
| From delivery note to pick list | Carton evidence (`GET /api/reconcile`) | Per item: on the delivery note → accepted tally → readable sighting → verified → picked, with every discrepancy (claim only, paperwork gap, never sighted, unknown unit, quantity mismatch, issued, on hold, two racks) linked to its record. |
| Storekeeper checks | Sidebar (`GET /api/checks`, `POST /api/checks/update`, `/checklist`) | Every open check, ranked by whether it could change the plan, with assignee, status and a floor note, plus a printable round. Marking a check done records the handoff only; the plan changes only with new evidence. |
| What if the shift priority changed? | Project records (`GET /api/simulate-priority`) | The plan under another crew order, without touching the schedule record. |
| Accuracy & system | Sidebar (`GET /api/evaluation`, `GET /api/system`) | Re-runs the 24 development scenes live for KitProof and the delivery-note count, shows the recorded Gemma baseline beside them, and lists every model and engine with measured latency and cost. Labelled as development scenes, not blind or field accuracy. |
| Remote MCP server | `https://<host>/mcp` | Streamable HTTP (stateless, JSON) with the stdio tools plus `reconcile_delivery`, `list_checks` and `simulate_check`, on a sample copy. Connect any MCP client to the URL; the sample snapshot IDs are on the Accuracy & system page. |

Large imports stay responsive: the next-check search simulates one extra unit per (item, owner) group instead of per unit, allocation buckets interchangeable units, and the unverified-unit pass is linear. A 3,000-unit, 30-crew import assesses in about 0.4 s (previously 6.8 s). Exported CSV cells that start with `=`, `+`, `-` or `@` are neutralised against spreadsheet formula injection.

#### Accounts

The hosted app has email and password accounts (`/login`). Passwords are hashed with scrypt; a session is an HMAC-signed, 14-day cookie that names the account and its session version, so **Sign out everywhere** and a password change revoke older sessions. Five wrong passwords lock the account for 15 minutes, sign-in attempts are rate-limited per network, and wrong-email and wrong-password errors are identical. Each account owns a workspace database that is saved to a private **Vercel Blob** store after every change (`BLOB_READ_WRITE_TOKEN`; a local folder otherwise) and refreshed when another server instance changed it. Signing up keeps the sample the visitor was working on as a guest. The account dialog changes the password, signs out everywhere or deletes the account and its data. Guests still get a private one-day sample copy without signing up.

#### Hugging Face model features (advisory)

With `HF_TOKEN` set (a fine-grained token with "Make calls to Inference Providers"), three features call Hugging Face Inference Providers through the OpenAI-compatible router. Models are chosen with `HF_TEXT_MODEL` / `HF_VISION_MODEL` (comma-separated fallbacks; default `Qwen/Qwen4-35B-A3B:fastest`).

| Feature | What the model sees | Guard |
| --- | --- | --- |
| **The foreman's briefing** | The saved plan as compact JSON facts and the product rules | Every unit ID the model writes in `[brackets]` is checked against the evidence: found IDs are shown in green, invented ones struck through in red with a warning. |
| **Ask the plan** | The same facts plus one question | Same check; the model must answer "This plan does not say" when the facts cannot answer. |
| **Vision cross-check** | The saved, metadata-free crop of one photo reading | Compares the vision reading with local Tesseract. Disagreement only asks for a check by eye; it never changes eligibility, allocation or reservations. |

No model output changes a plan. Requests are limited to 12 a minute per workspace, and the briefing is cached per saved plan.

Three read-only tools sit on top of the same `Store` decision:

| Tool | Where | What it answers |
| --- | --- | --- |
| What if this check passes? | Shift plan, Carton evidence (`GET /api/simulate`) | Which crews could be supplied if one named, unverified unit passed its check. Nothing is saved; an unreadable label is never simulated as stock. |
| Plan history | Sidebar (`GET /api/timeline`) | Every saved plan with its crews, verified units and open checks. A photo reading links to the plan it was applied to, and the comparison shows exactly what that reading changed. Prepared sample scenarios are labelled as such. |
| Download audit pack | Decision banner (`GET /api/audit-pack`) | A zip with `plan.json`, `pick-list.csv`, every cited source and photo crop, and `manifest.csv` with SHA-256 hashes so anyone can re-verify the evidence offline. |

The plan search is exact but pruned: units of one item are interchangeable and reservations are fixed, so feasibility is monotone and a priority-ordered depth-first search with per-item bounds returns the same plan as full enumeration (checked against brute force on 2,500 random cases in `tests/test_allocation_search.py`). A 200-crew ranked import plans in milliseconds; an unranked import with too many equal plans returns `plan_too_large` instead of stalling the server.

### Remaining physical and team checks

The Member 2/3 software is implemented: local OCR, paired phone uploads, crop and source navigation, printable views, saved replay and the real MCP handoff. **Genuine object-camera captures, the fresh-camera-photo challenge and a real storekeeper walkthrough remain unverified.** Use the printable labels to run those trials and record actual failures as well as successes. Member 1 joins the walkthrough. No practitioner quote or real-photo success is invented. The development comparison is implemented; independent blind evaluation still needs the original frozen manifest. The demo video and slide deck are linked from the submission page.

Specifications and the shared log live on [`prompts-and-docs`](https://github.com/dakshverma-dev/Kaya-Hack/tree/prompts-and-docs). Read [AGENTS.md](AGENTS.md) before contributing.

The interface uses a locally bundled Source Sans 3 font under its [SIL Open Font License](kitproof/web_assets/fonts/OFL.md).

</details>

<br>

<p align="center"><img src="assets/readme/divider.svg" alt="" width="100%"></p>

<p align="center">
  <img src="assets/readme/footer.svg" alt="KitProof footer: proof-carrying shift readiness" width="100%">
</p>

<p align="center">
  <a href="#top"><b>↑ Back to top</b></a> &nbsp;·&nbsp;
  <a href="https://kitproof-field.vercel.app"><b>Live App</b></a> &nbsp;·&nbsp;
  <a href="https://kitproof-field.vercel.app/field-kit"><b>Field Test Kit</b></a> &nbsp;·&nbsp;
  <a href="#remote-mcp-in-one-line"><b>Remote MCP</b></a> &nbsp;·&nbsp;
  <a href="https://github.com/dakshverma-dev/Kaya-Hack/tree/prompts-and-docs"><b>Specs &amp; Team Log</b></a> &nbsp;·&nbsp;
  <a href="AGENTS.md"><b>Contributing</b></a> &nbsp;·&nbsp;
  <a href="kitproof/web_assets/fonts/OFL.md"><b>Font License</b></a>
</p>
