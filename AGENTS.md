# Working in this repository

The repository has two long-lived branches:

- **`main`** holds the product only: the `kitproof/` package, its tests, sample data and setup instructions.
- **`prompts-and-docs`** holds everything else: the [team log](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/progress.md), the [PRD](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/PRD.md), [engineering contract](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/ENGINEERING.md), [build gates](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/BUILD_PLAN.md), [evaluation](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/EVALUATION.md), [submission runbook](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/SUBMISSION.md), [business model](https://github.com/dakshverma-dev/Kaya-Hack/blob/prompts-and-docs/docs/BMC.md), and [one prompt per team member](https://github.com/dakshverma-dev/Kaya-Hack/tree/prompts-and-docs/prompts).

Before starting, read the team log, your own prompt in `prompts/` and the relevant build gate. Each team member owns the work listed in their prompt. Anyone may pick up work that no one owns or that is blocked; say so in the log first.

To read a doc without leaving `main`, run, for example: `git fetch origin && git show origin/prompts-and-docs:docs/ENGINEERING.md`.

## Branches and pull requests

- Product code: branch off `main` and open the pull request into `main`. Never commit straight to `main`.
- Log entries in `progress.md`: commit them directly on `prompts-and-docs` and push. No separate branch or pull request. Pull first (`git pull origin prompts-and-docs`) so you don't overwrite a teammate's entry.
- Other docs and prompt changes: branch off `prompts-and-docs` and open the pull request into it.
- One feature = one branch = one pull request. Before opening it, pull the target branch and run all tests: `python -m unittest discover -s tests`.

## Keep the team in sync

- After each meaningful work session, change of behaviour, verified milestone, failed experiment that affects the plan, blocker, scope decision or handoff, **update `progress.md` on the `prompts-and-docs` branch**. For docs work, update it in the same commit. For product work, commit a log entry directly on `prompts-and-docs` in the same session, linking the product commit or pull request. Routine formatting can be grouped into the next meaningful entry.
- Refresh the dated snapshot at the top. Append a dated entry with what changed, the evidence (command, result, file or PR), open issues and the next reproducible step. Record partial results honestly. Anyone returning should know exactly what to try.
- Before merging parallel work, read the latest log and preserve both entries. Keep historical entries append-only; correct a mistaken entry with a dated correction. Keep implementation detail in the canonical spec it changes.
- Treat the PRD as the source of product behaviour, the engineering contract as the interface and the evaluation protocol as acceptance. If two disagree, record the conflict and resolve it in the relevant documents and example together. A new idea can be parked in the log; changing the agreed track, user or core decision requires an explicit team decision recorded there.
- Before handoff, rerun the checks affected by the change, include their results and distinguish live inference from replay. For photo or allocation changes exercise a duplicate, an ambiguous observation and a prior reservation. Link to the smallest reproducible input.
- Publish only self-prepared or permissioned data with provenance. Use object-only photos; strip metadata that identifies a person or their location. Keep secrets, private customer records and blind answer keys used for an active evaluation out of this repository.

##IMPORTANT - NEVER ADD Claude or Chatgpt or any AI  Attribution or collaborator anywhere 

## Product invariants

A physical unit can serve at most one allocation. A signed delivery slip alone never makes stock eligible. An unresolved identity, contents or current location never creates free stock. A confirmed reservation survives replanning. A proposal is advisory. Every material finding must lead back to a specific source. When uncertain, ask for one check a storekeeper can perform.
