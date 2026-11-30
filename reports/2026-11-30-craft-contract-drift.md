# Craft contract drift, 2026-11-30

Decision: nothing is broken for users. The drift is non-breaking. The PR is ready to merge once CI is green.

## What changed (live vs pin, 45 operations / 22 paths, unchanged)

No endpoints added, removed or renamed. No parameters changed.

- Additive: the Collection Item block in 7 responses (blocks get/post/put/search, collection items get/post/put, documents search) gains an optional `styling` object.
- Loosened: `separatorStyle` washi pattern now allows an optional second argument, `washi(name, color)`. Applied in about 20 places.
- Loosened: PUT /blocks page block `styling.coverImage` no longer lists `url` as required.
- Docs only: POST /blocks description and markdown text reworded. Page styling title and descriptions dropped on PUT.

craft-cli impact: none. REST `separatorStyle` is passed through as raw JSON. The washi flags are MCP only. No Go code reads Collection Item `styling` strictly. `docs/command-reference.json` is generated from the pin, so it was regenerated too (first CI run failed on `verify_agent_contract.py` until I did). `go vet`, `go test ./...`, `verify_agent_contract.py`, `validate_clispec.py` and `verify_cli_schemas.py` pass locally.

## Root cause of the repeat failures

`--check` compared the canonical JSON byte for byte, so any change failed the job, including descriptions and new optional fields. Scheduled runs on main: 7 of the last 10 failed (09-28 to 11-30: fail on 10-05, 10-19, 11-02, 11-09, 11-16, 11-23, 11-30). Four in a row on the same SHA (11-02 to 11-23) show nobody was acting on a pure-noise failure email. Each time the "fix" was a pin refresh.

## Fix (on this branch)

- `scripts/craft_contract.py --check` now classifies drift. Exit 0 identical, 10 non-breaking, 1 breaking. Documentation keys are ignored. Breaking: removed paths, fields, enum values or parameters; type/format changes; newly required request fields or parameters. Constraint changes (pattern, min/max, default) count as non-breaking, because the CLI does not validate them locally.
- Workflow: breaking fails the job. Non-breaking refreshes the pin, regenerates `docs/command-reference.json`, runs the Go tests and `verify_agent_contract.py`, and opens or updates the PR `bot/craft-contract-refresh`. Merging stays manual.
- `scripts/test_craft_contract.py` (12 cases) runs in the offline job.
- README in docs/contracts describes the new behavior.

## Before and after

| Measure | Before | After |
|---|---|---|
| Scheduled runs failed, last 10 | 7 of 10 | 0 of 10 would fail (replay below) |
| This drift | exit 1, failure email | exit 10, bot PR |

Replay of the pin history with the classifier: 0f5e9ce vs c29b139 → 0 breaking; 165ea7c → fab0031 → 0 and 0 changes; current drift → 0 breaking, 33 non-breaking. fab0031 → 0f5e9ce flagged 8 breaking, all false positives: a schema moved `anyOf` into an `allOf` wrapper, and the classifier does not unwrap that. That is the conservative direction. I could not replay the 6 older failed runs, because their live schema is not recorded.

## Limits

- The bot PR needs Settings → Actions → "Allow GitHub Actions to create pull requests". Not verified, and the workflow has not run on GitHub yet. Local checks only.
- GITHUB_TOKEN PRs do not trigger the CI workflow by themselves. Reviewers should run the workflow manually on that branch or push an empty commit.
- All 45 operations are covered by the inventory test, so the whole pin counts as used. Structural moves (like the allOf wrapper) show as breaking until reviewed.
