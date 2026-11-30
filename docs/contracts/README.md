# Craft contract snapshots

Captured data, not hand-maintained API definitions. Review upstream drift and update request fixtures before refreshing a snapshot. Record what changed in the refresh commit message.

| File | Source | Capture |
|---|---|---|
| `craft-rest-space-openapi.json` | [Live Craft Connect docs](https://connect.craft.do/link/HHRuPxZZTJ6/docs/v1), embedded OpenAPI 3.1.1 | 2026-11-30, 45 operations across 22 paths |
| `craft-mcp-tools.json` | User-supplied Craft MCP, tools/list | 2026-10-21; three workflow tools, current discovery and folder/task help verified |
| `craft-mcp-resources.json` | User-supplied Craft MCP, resources/list | 2026-10-21; edit-review UI resource metadata only |
| `clispec-v0.2.schema.json` | [Official frozen CLI Spec v0.2 schema](https://clispec.dev/schema/v0.2.json) | Validates `docs/command-reference.json` in CI |

```bash
python3 scripts/craft_contract.py --check   # exit 0 identical, 10 non-breaking drift, 1 breaking drift
python3 scripts/craft_contract.py           # refresh after reviewing upstream changes
```

The live docs embed OpenAPI; no separate stable public spec download URL was verified. The parser reads data literals and loader references without executing JavaScript. Scheduled CI classifies drift: only breaking changes (removed operations, fields or enum values, type changes, newly required request fields) fail the job. Additive, constraint and documentation changes open an automated refresh PR (`bot/craft-contract-refresh`) after the tests pass; review and merge it by hand. Classifier tests: `python3 scripts/test_craft_contract.py`. Default Go tests use fixtures and do not fetch Craft.

MCP capture negotiated protocol 2025-06-18 and server craft-workflow-links 1.0.0; this does not claim support for newer MCP revisions. Do not save private content, API keys or working MCP links here.
