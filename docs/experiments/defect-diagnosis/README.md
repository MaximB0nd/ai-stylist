# MDK01.04 PZ06 — feedback validation diagnosis

## Object and evidence

- Issue: https://github.com/MaximB0nd/ai-stylist/issues/156 (`BACK-18`).
- Baseline: `422997977b02c4298c2d4a6bdd88e17bf3f32bea`.
- Product fix and test isolation: `81b0014e79158d97a2409746fb5b70e6f655ce29`.
- Submission tag: `0104-pz06-shulga-v1`.
- Natural boundary defect, not an inserted mutation. The overflow input was selected
  as a suspected boundary case; HTTP reproduction preceded instrumental localization.
- The experiment uses actual HTTP, migrations, JWT authentication and PostgreSQL
  writes. Real MinIO is started and checked by `/health`; feedback does not write
  images or invoke AI Core. Unit tests use their existing isolated fixtures and are
  not presented as evidence of live dependencies.

`comment: 1e400` and `-1e400` cause HTTP 500 on the baseline. Schema validation
correctly raises `string_type`, but the handler reflects the raw float infinity
in `detail`. `JSONResponse.render` then raises `ValueError`. The fix retains only
`loc`, `msg`, `type`. New feedback diagnostics correlate request stages without
recording values, tokens or contact data.

## Screenshots — display the recorded real protocol

Run from the repository root in PowerShell, CMD or Git Bash:

```text
python src/backend_core/labs/defect_diagnosis/show.py reproduce
python src/backend_core/labs/defect_diagnosis/show.py trace
python src/backend_core/labs/defect_diagnosis/show.py compare
python src/backend_core/labs/defect_diagnosis/show.py diagnostics
```

These commands read saved results; they do not represent a new live run.
Figure 1 shows all four inputs and three outcomes each. Figure 2 contains the
original handler location, validation error type, nonfinite flag and serializer
exception. Figure 3 shows both revisions, identical input hashes and outcomes.
Figure 4 shows real product records for normal, finite-invalid and overflow inputs.
Use a sufficiently wide terminal, keep the command and version in view, and do
not include private `.env` or account files in screenshots.

## Repeat live on this stand

Prerequisites: Docker Desktop Linux engine, Git history for both revisions, Python
with backend requirements, and local images from PZ05:
`stylist-backend-release:1.0.1`, `stylist-postgres-release:16`,
`stylist-minio-release:2025-09-07`. Their exact image IDs and runtime versions are
recorded in `results/environment.json`. Images are local prerequisites, not
published container-registry addresses. Rebuilding with newer dependency versions
constitutes a new environment; retain its own new results.

The dedicated Compose project is `stylist-diagnosis-pz06`; ports are loopback-only
`18088` for HTTP and `54388` for PostgreSQL. Independent volumes are used. Generated
credentials and source snapshots are kept under ignored `.venv/pz06-diagnosis-private`.
The test inserts synthetic accounts and feedback only in this project.

```text
python src/backend_core/labs/defect_diagnosis/stand.py prepare
python src/backend_core/labs/defect_diagnosis/stand.py before
python src/backend_core/labs/defect_diagnosis/run.py before
python src/backend_core/labs/defect_diagnosis/stand.py freeze-after
python src/backend_core/labs/defect_diagnosis/stand.py after
python src/backend_core/labs/defect_diagnosis/run.py after
python src/backend_core/labs/defect_diagnosis/collect.py
```

`run.py` overwrites the corresponding protocol with new real measurements and
never substitutes expected outcomes for actual ones. It returns nonzero on any
failed after-case. The same payload bytes are used on both versions. Successful
requests intentionally create another feedback row on every repeat.

To reproduce the baseline trace, run `stand.py trace`, wait for `/health`, then
`run.py before`; `docker logs stylist-diagnosis-pz06-backend-1` contains `TRACE`
events. `trace_server.py` uses `sys.settrace` without changing the product handler.
Save only those lines as a new trace protocol. Restore `stand.py after` afterwards.

## Validation and limits

- Before: A/D each 500 in 3/3 runs, B each 422, C each 201 with exactly one new row.
- After: A/B/D each 422 and no new rows, C each 201 with exactly one new row.
- `collect.py` independently reads the three successful after-records, checks
  stored field values/user linkage, and compares frozen source to Git with
  Windows newline normalization.
- Configured local suite with the CI variable `FEEDBACK_TEST_DATABASE_URL` and real
  PostgreSQL: **332 passed, 2 skipped**. The two optional baseline PostgreSQL tests
  requiring `TEST_DATABASE_URL` are skipped in this configuration.
- Additional run with `TEST_DATABASE_URL` enabled: **333 passed, 1 failed**;
  existing `test_postgres_integration_init_sql_then_alembic_upgrade_head` calls
  `asyncio.run()` inside an active loop. Preserved separately in
  `results/pytest-extended.log`; not claimed as a passing check and not changed here.
- The local interpreter used for pytest is Python 3.12.14; live backend Python is
  3.12.16 inside Docker. The report distinguishes these environments.
- Ruff on changed Python files and `git diff --check` pass.
- No frontend interaction, AI generation, concurrent-load or resource-exhaustion
  claim is made. The hypothesis-driven probe is not presented as an independent
  blinded task from another student.

## Personal change

`app/request_diagnostics.py`, the handler integration in `app/main.py`, regression
tests, contract clarification and this real HTTP experiment belong to BACK-18.
Existing framework, schemas, repository and CI were reused. Unrelated local image
normalization/workflow changes and previous lab work were left untouched.
