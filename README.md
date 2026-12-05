# KitProof · prompts and docs

This branch holds KitProof's team documents. The product code (the `kitproof/` package, tests and setup instructions) lives on **[`main`](https://github.com/dakshverma-dev/Kaya-Hack)**.

KitProof is our entry for the **Kaya AI Grand Challenge, Track 02 · Contextual Intelligence**. It tells an electrical superintendent which crew can be promised a complete set of materials for the next shift, and promises only what it can prove.

## Start here

The 6 December written handoff is [here](docs/HANDOFF.md), with the confirmed
team, submission copy and remaining physical/access steps. See [the development
results](docs/DEVELOPMENT_RESULTS.md) for the actual counts and limitations.
Daksh's friend now handles the video and PPT; the original member prompts below
are historical assignments and do not override that change.

1. Open **[progress.md](progress.md)**, the team's single log: the status, the strategy review, decisions, risks and next steps.
2. Open **your own prompt** in [`prompts/`](prompts/). Each team member has one, and it contains everything they need.
3. Read the build gate for today in [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md).
4. Follow [AGENTS.md](AGENTS.md) for branches, pull requests, the log and the product rules.

## Team prompts (one per member)

| Member | Prompt | Owns |
| --- | --- | --- |
| 1 | [Product lead, pitch and submission](prompts/member_1_product_lead.md) | Judging rules, pitch, practitioner feedback, deck, submission, finale |
| 2 | [Core engine, MCP server and install](prompts/member_2_core_and_mcp.md) | MCP server, data import, SQLite snapshots, setup, cold install |
| 3 | [Photos, evidence and floor-facing views](prompts/member_3_photos_and_views.md) | Labels and photos, label reading, printable sheet, phone page |
| 4 | [Proof, evaluation and the demo video](prompts/member_4_proof_and_video.md) | Blind set, scoring harness, baselines, scorecard, video |

## Specifications

| When you need to… | Open |
| --- | --- |
| Understand the user, the decision and the scope | [Product requirements](docs/PRD.md) |
| Implement the tool interface and stock rules | [Engineering contract](docs/ENGINEERING.md) |
| Decide whether a build works on fresh inputs | [Acceptance and evaluation](docs/EVALUATION.md) |
| Plan the day | [Build gates](docs/BUILD_PLAN.md) |
| Prepare the video, deck, repository and finale | [Demo and submission](docs/SUBMISSION.md) |
| Discuss buyers, value or a future pilot | [Business Model Canvas](docs/BMC.md) |
| Use the final roster and written submission copy | [Written handoff](docs/HANDOFF.md) |
| Check actual development results and raw model records | [Development results](docs/DEVELOPMENT_RESULTS.md) |
| Check verified official entry requirements | [Official requirements](docs/OFFICIAL_REQUIREMENTS.md) |

[Official challenge](https://kaya-ai-grand-challenge.devpost.com/) · [Rules](https://kaya-ai-grand-challenge.devpost.com/rules) · [Judging](https://kaya-ai-grand-challenge.devpost.com/resources) · [Schedule](https://kaya-ai-grand-challenge.devpost.com/details/dates)
