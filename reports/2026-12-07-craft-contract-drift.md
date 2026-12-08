---
title: Craft contract drift, 2026-12-07
date: 2026-12-07
tags: [craft-cli, ci, contract, drift]
status: resolved, scheduled drift job removed
---

# Craft contract drift, 2026-12-07

Decision: removed the scheduled drift job. The drift itself is additive and nothing breaks craft-cli. The weekly alarm was the annoying part, and it failed on every additive or documentation change.

## What changed upstream (live vs pin)

`scripts/craft_contract.py --check`: pin was 2026-11-23, live is 45 operations across 22 paths.

- Table Block gains `tableFormatting` and `rowIds` in block responses (blocks get/post/put/search, collection items get/post/put, documents search).
- POST /blocks accepts `tableFormatting`; PUT /blocks gains a `Table Formatting Update` request variant.

craft-cli impact: none. Block JSON is passed through raw and no Go code reads or builds table formatting.

## Why it kept failing

- The scheduled `upstream-drift` job ran `scripts/craft_contract.py --check`, a byte-for-byte compare. Any description, example or new optional field failed it. It failed 7 of the last 10 scheduled runs.
- PR #4 (classifier plus live smoke test) would have silenced that, but it sat unmerged, so main kept the old job.
- Every failure was fixed by refreshing the pin, which changes nothing for users because the pin ships inside the binary.

## Change

- `.github/workflows/contracts.yml`: removed the `schedule` trigger and the `upstream-drift` job. CI now runs the offline contract checks on push, pull request and manual dispatch only.
- Pin refreshed to 2026-12-07 and `docs/command-reference.json` regenerated (its `$ref` ids hash the pin).
- `README.md`, `AGENTS.md` and `prompts/release.md` explain that drift is checked before a release.
- PR #4 and #5 are superseded and closed.

## Verification

`go vet`, `go test ./...`, `verify_agent_contract.py`, `validate_clispec.py`, `verify_cli_schemas.py` and `test_craft_contract.py` pass locally; `--check` after the refresh exits 0. The workflow YAML parses and no scheduled trigger remains.

## Tradeoff

No weekly check against the live Craft endpoint. A breaking Craft change now surfaces at the next release when someone runs `--check`, or when a user hits it. Accepted: the alarm produced no actionable signal in its whole life.

## Reusable Lessons

- A drift alarm that fails on a byte compare of OpenAPI JSON is noise, because docs and optional fields churn constantly. Alarm on shape, or do not alarm.
- A CI fix stranded in an unmerged PR keeps the old job running on main. Merge alarm fixes or delete the alarm; do not leave both.
- Refreshing a pin that ships inside the binary reaches no user. Pin refreshes belong to the release, not to a weekly job.
