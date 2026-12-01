# Release Prompt

Copy-paste this into Claude Code after you're done with your changes and ready to release:

---

Use only for an explicitly authorized release. Live checks use the intended profile and read-only calls; any mutating check needs approval and disposable test artifacts. If the compatibility-based version bump is ambiguous, ask before changing it. A source edit is not release authorization.

Run the full pre-release check, release pipeline, and post-release verification. Do these steps:

**Build checks:**
1. Run `go test ./...` for all tests
2. Run `go vet ./...` for static analysis
3. Run `go build -o craft-cli .` to verify the binary builds
3a. Refresh the Craft REST contract pin: run `python3 scripts/craft_contract.py --check`. Exit 0 means no change. Exit 10 (non-breaking) or 1 (breaking): review the printed diff, update fixtures and code for any breaking change, then run `python3 scripts/craft_contract.py` to refresh `docs/contracts/craft-rest-space-openapi.json`, update its capture date in `docs/contracts/README.md`, rebuild, and regenerate `docs/command-reference.json` (`/tmp/craft-cli schema > docs/command-reference.json`). Record what changed in the commit message.
4. Verify version in `cmd/root.go` matches the intended release version. Run `python3 scripts/verify_agent_contract.py /tmp/craft-cli`, the pinned CLI Spec validator, and `scripts/verify_cli_schemas.py` (jsonschema required). Regenerate `docs/command-reference.json` from the release binary whenever command contracts or version change.

**API integration verification:**
5. Test core operations against the live Craft Connect API:
   - `./craft-cli list` : document listing
   - `./craft-cli folders` : folder listing
   - `./craft-cli search "test"` : search functionality
   - `./craft-cli get <doc-id>` : document retrieval
   - `./craft-cli blocks get <doc-id>` : block-level access
   - `./craft-cli collections` : collections listing
   - `./craft-cli tasks` : task listing
6. Verify all output formats: `--format json`, `--format table`, `--format markdown`, `--format compact`

**Dependency check:**
7. Run `go list -m -u -f '{{if and (not .Indirect) .Update}}{{.Path}} {{.Version}} -> {{.Update.Version}}{{end}}' all` to list direct dependency updates
8. Apply every direct update (`go get PKG@latest && go mod tidy`), including `go-selfupdate` (powers `craft upgrade`), then re-run `go vet ./...` and `go test ./...`
8a. Verify the upgrader: build a throwaway binary with an older version via `-ldflags "-X github.com/ashrafali/craft-cli/cmd.version=OLD"`, name it `craft` in a temp dir, run its `upgrade`, and confirm it installs the latest published release
8b. Check pinned GitHub Actions in `.github/workflows/` for newer majors and Node deprecation annotations

**Docs & content sync:**
9. Check `git log --oneline` since the last release tag to see all changes
10. Update `README.md` for any user-facing changes
11. Update `docs/llm/` for any LLM-facing changes
12. Update `AGENTS.md` if process or architecture changed
13. Confirm the release follows agent-DX principles:
    - Contract-first, machine-readable public surfaces
    - Structured JSON I/O, raw payload input, stable errors
    - No newly introduced structured-string corruption

**Release:**
14. Choose the version bump based on compatibility:
    - patch for internal-only fixes
    - minor for additive public behavior (new commands, flags)
    - major for breaking changes to output format or command structure
15. Update version in `cmd/root.go`
16. Commit all release changes together
17. Tag with `vX.Y.Z`
18. Push main first, then push the tag
19. There is no release workflow in this repo. Build with `goreleaser release --clean --skip=publish`, then publish with `gh release create vX.Y.Z dist/*.tar.gz dist/*.zip dist/checksums.txt --notes-file NOTES.md` (uses the `gh` login, so no `GITHUB_TOKEN` is needed). Write the notes by hand in the style of the previous release: capabilities, behavior changes, validation. The goreleaser changelog only lists commit subjects.
20. Monitor the release until all artifacts are published (Linux, macOS, Windows builds)

**Post-release verification:**
21. Install the released binary with `craft upgrade` (not a manual copy); on other devices, run `craft upgrade` over the SSH aliases when asked to roll out
22. Run `craft version` to confirm the new version (on every device updated)
23. Run `craft info` to verify API connectivity
24. Run `craft list` to verify basic functionality
25. Check `gh release view v<VERSION>` to confirm all assets are present

**If re-releasing (workflow failed):**
- First try: `gh run rerun <run-id> --failed`
- If that does not work, stop. Deleting or replacing a published release or tag needs separate explicit approval; do not do it automatically.
- After any re-release: verify assets and checksums do not conflict with the intended version
