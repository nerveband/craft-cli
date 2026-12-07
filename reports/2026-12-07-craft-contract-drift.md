---
title: Craft contract drift, 2026-12-07
date: 2026-12-07
tags: [craft-cli, ci, contract, drift]
status: pin refreshed, PR open
---

# Craft contract drift, 2026-12-07

Decision: additive only, nothing breaks craft-cli. The scheduled alarm should not have fired; it did because main still runs the old byte-for-byte `--check`.

## What changed upstream (live vs 11-30 pin)

`scripts/craft_contract.py --check`: 0 breaking, 19 non-breaking, exit 10. Operations and paths unchanged (45 / 22).

- New Table Block fields `tableFormatting` and `rowIds`, in every response that returns blocks (blocks get/post/put/search, collection items get/post/put, documents search).
- New `New Table Block.tableFormatting` in POST /blocks requests and a new `Table Formatting Update` variant in the PUT /blocks request union.

craft-cli impact: none. Block JSON is passed through raw; no Go code reads or builds table formatting. Not added as a CLI flag (out of scope for a drift fix).

## Why the alarm fired

Run 47938702274 (main, ff85bbb) ran the old job. PR #4 (classifier + smoke-test alarm) is still open, so main never got it. Nothing new to fix in the classifier: on this branch it classifies the change as non-breaking and the job would pass with a notice.

## Changes

- Pin refreshed, capture date updated in `docs/contracts/README.md`.
- `docs/command-reference.json` regenerated (its `$ref` ids hash the pin).
- Stacked on `chore/craft-contract-drift-2026-11-30` (PR #4). Merge #4 first.

## Verification

`go vet`, `go test ./...`, `verify_agent_contract.py`, `validate_clispec.py`, `verify_cli_schemas.py`, `test_craft_contract.py` all pass locally; `--check` after refresh exits 0.

## Reusable Lessons

- A scheduled-job fix that sits in an unmerged PR does not stop the alarm. Merge the alarm fix before the next Monday cron, or the same email repeats.
- Check which branch a failing run's SHA belongs to before debugging the classifier.
- Table block schema additions are cheap to classify: new optional properties and new union variants in requests are additive.
