# MDK01.04 PZ06 — Sofia Simonenko, C324

Issue: https://github.com/MaximB0nd/ai-stylist/issues/160 (FRONT-34).
Historical defect and fix: PZ05, PR https://github.com/MaximB0nd/ai-stylist/pull/159.
Before: `422997977b02c4298c2d4a6bdd88e17bf3f32bea`.
Historical fix: `e0db688fcfd16c8fcf8a808b3279580780b76e62`.
Submission tag: `0104-pz06-simonenko-v1`.

The initial discovery belongs to PZ05. PZ06 repeats real browser checks and CDP
localization on the original version and adds new opt-in product diagnostics.
It does not claim a new unknown-cause discovery. The historical fix is reused
without the unrelated native helper from PZ05.

## Product diagnostics

Open `/privacy?navigation_diagnostics=1`. The console emits `[privacy-navigation]`
records after a native anchor click. Without the query flag, no records or
diagnostic listeners/timers are created. No navigation behavior is overridden.
Fields: operation ID, stage (anchor / selection / settled), targetId, selectedId,
targetTop, selectedTop, CSS offset, scrollY and matched.

The settled record is emitted after 350 ms without observed scroll/selection
activity. It describes the last requested anchor operation; intermediate mismatch
during smooth scrolling is not a defect verdict. The operation is then closed,
so later manual scrolling is not attributed to the old target. Reinitialization
disposes listeners and pending output. There is no remote telemetry endpoint,
durable log, page-content capture, email, token, query string or full-URL output.

`instrumented` is explicitly a laboratory copy of the original algorithm with
only the diagnostics import, construction and selection hook added. Removing
these additions reproduces the normalized original source exactly (asserted by
stand.py). This copy is not represented as an unmodified original or a new fix.

## Repeat live checks

Requirements: Docker Desktop Linux containers, cached `ai-stylist-frontend:latest`,
Git history, Python 3.11+, Node and Playwright with Edge installed. If necessary,
build the base image using `docker build -t ai-stylist-frontend src/frontend`.
Install Playwright in a private tooling directory and set PLAYWRIGHT_MODULE to
its `node_modules/playwright` directory; optionally set PLAYWRIGHT_CHANNEL.

From a checkout of the submission branch:

```powershell
python src/frontend/labs/defect_diagnosis/stand.py all
python src/frontend/labs/defect_diagnosis/run.py
```

Only exact stateless container names `stylist-sofia-pz06-before`,
`stylist-sofia-pz06-after` and `stylist-sofia-pz06-instrumented` are recreated.
Ports 15105, 15106 and 15107 are bound to loopback. Existing coursework and
application containers are not changed. No backend/AI service is mocked:
the selected public privacy page needs neither service.

run.py preserves expected before/instrumented exit 1 (historical defect), requires
after exit 0, verifies actual DOM against diagnostic outcomes, captures a fresh
CDP trace and runs the existing JS and Python frontend checks. Unit fixtures are
separate from the real-browser evidence. No request interception or replacement
DOM/API is used in the browser scenarios. Source and served-byte hashes are saved.

## Recorded results

Fresh PZ06 runs on 2026-12-26 UTC:

- Original: 3/9 pass; first and third anchor fail in all three repeats; exit 1.
- Corrected, diagnostics off: 9/9 pass; exit 0; zero diagnostic records.
- Historical instrumented: 9 settled records, 3 matches; exit 1 as expected.
- Corrected, diagnostics on: 9 settled records, 9 matches; exit 0.
- The settled diagnostic agrees with the actual DOM in all 18 recorded cases.
- Three mobile regression cases and six extra browser cases pass (direct hash,
  scroll to top, navigation away/back and three further mobile anchor checks).
- Actual debugger pause: target section 1 at 100.375px (CSS offset 100px),
  selected section 4 at 263.046875px, observer root 168..292px.
- JS suite: 76 pass, 0 fail, with six new diagnostic tests. Python: 49 tests, OK.

All browser protocols contain zero pageerror events. No new GitHub Actions
success is claimed; the suite results above are local recorded runs.

## Screenshots — saved protocol, not fresh runs

```powershell
python src/frontend/labs/defect_diagnosis/show.py reproduce
python src/frontend/labs/defect_diagnosis/show.py trace
python src/frontend/labs/defect_diagnosis/show.py compare
python src/frontend/labs/defect_diagnosis/show.py diagnostics
```

The views correspond to figures 1–4. They display preserved measurements and
cannot replace personally repeating actions at the defense. See PLAN.md for
the contract, historical alternatives and the intended scope of the conclusion.
