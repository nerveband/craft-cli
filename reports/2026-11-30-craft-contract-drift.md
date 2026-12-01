# Craft contract drift, 2026-11-30

Decision: nothing is broken for users. The drift is non-breaking. The PR is ready to merge once CI is green.

## What changed (live vs pin, 45 operations / 22 paths, unchanged)

No endpoints added, removed or renamed. No parameters changed.

- Additive: the Collection Item block in 7 responses (blocks get/post/put/search, collection items get/post/put, documents search) gains an optional `styling` object.
- Loosened: `separatorStyle` washi pattern now allows an optional second argument, `washi(name, color)`. Applied in about 20 places.
- Loosened: PUT /blocks page block `styling.coverImage` no longer lists `url` as required.
- Docs only: POST /blocks description and markdown text reworded. Page styling title and descriptions dropped on PUT.

craft-cli impact: none. REST `separatorStyle` is passed through as raw JSON. The washi flags are MCP only. No Go code reads Collection Item `styling` strictly. `docs/command-reference.json` is generated from the pin, so it was regenerated too (first CI run failed on `verify_agent_contract.py` until I did). `go vet`, `go test ./...` and `verify_agent_contract.py` pass locally; the other schema checks pass in PR CI.

## Root cause of the repeat failures

`--check` compared the canonical JSON byte for byte, so any change failed the job, including descriptions and new optional fields. Scheduled runs on main: 7 of the last 10 failed (09-28 to 11-30: fail on 10-05, 10-19, 11-02, 11-09, 11-16, 11-23, 11-30). Four in a row on the same SHA (11-02 to 11-23) show nobody was acting on a pure-noise failure email. Each time the "fix" was a pin refresh.

## Fix (on this branch)

The pin ships embedded in the binary, so refreshing it between releases reaches no user. The weekly job now raises an alarm only. It no longer maintains the pin.

- `scripts/craft_contract.py --check` classifies drift. Exit 0 identical, 10 non-breaking, 1 breaking. It ignores documentation keys. Breaking: removed paths, fields, enum values or parameters; type/format changes; newly required request fields or parameters. Constraint changes (pattern, min/max, default) count as non-breaking, because the CLI does not validate them locally.
- Weekly `upstream-drift` job: (1) live read-only smoke test `TestLiveRESTRead` against the public test endpoint, (2) schema classifier. It fails only on smoke failure or breaking drift. Non-breaking drift passes with a notice. No bot PRs, no write permissions.
- `TestLiveRESTRead` now covers connection, documents, document blocks, search, folders, tasks, collections and collection items. It asserts the IDs and types the CLI reads, because Go JSON decoding silently ignores renamed fields.
- Pin refresh moved to the release flow: `prompts/release.md` step 3a and `AGENTS.md`.
- `scripts/test_craft_contract.py` (12 cases) runs in the offline job.

## Before and after

| Run | Before | After |
|---|---|---|
| 2026-11-30 scheduled (this drift) | failure email | pass with notice (exit 10, 0 breaking of 33 changes) |
| Earlier scheduled failures (10-05 to 11-23, 6 runs) | failure email | not replayable: their live schemas were not saved |

Last 10 scheduled runs: 7 failed. Every one was fixed by a plain pin refresh, which suggests noise, but only today's run is verified. Pin-history replay: two refreshes classify as 0 breaking. One (fab0031 → 0f5e9ce) flags 8 false breaking changes, because a schema moved `anyOf` into an `allOf` wrapper. That errs toward alerting.

## Limits

- The new scheduled job has not run on GitHub yet. It runs on the next Monday cron or a manual dispatch. The smoke test passed locally against the live endpoint.
- The smoke test depends on the public test endpoint staying up and holding at least one document.
- Structural schema moves (like the allOf wrapper) still alert until a person reviews them.
