# Local verification

## M01 specification gate

The application is not implemented. These commands validate contracts and
declared scenarios, not HTTP/storage/security behavior in a running system.
Use an existing development environment, or create `.venv` if needed:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r specs/review-requirements.txt
.\.venv\Scripts\python.exe scripts/check_contracts.py
node scripts/generate_vectors.mjs --check
git diff --check
```

Direct Python paths avoid depending on activation. Node is needed only for
the independent reference calculation; M01.05 observed v24.20.0. The pinned
review tools are not M02's complete transitive/platform lock.

Expected results: schemas/references and OpenAPI 3.1 pass; declared role,
lifecycle, five walkthroughs, regression cases and root-document examples
match; all 14 requirement case families bind to actual specification check
entry points; independent Python/Node vector calculations match without writing
expected values. Runtime test names remain NOT_IMPLEMENTED in
`specs/coverage-map.json`.

See [the review](specs/review-m01.md) for corrections and scope, and
[PROGRESS.md](PROGRESS.md) for actual commands/results. Do not use the Node
generator's `--write` mode to replace expected output after a failure; review
format/compatibility first.

## Runtime gates

M02 will add the isolated Compose test image, actual suites and milestone
runner. Later `scripts/check.ps1`/demo/Compose commands in PLANS.md are contracts
to implement, not commands proven to work in this checkout. M03–M15 must
produce actual tenant-isolation, transaction, replay, archive/provider,
browser/CSV, load, restore and selected deployment results separately.
