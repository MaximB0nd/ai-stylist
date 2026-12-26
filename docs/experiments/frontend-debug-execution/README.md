# MDK01.04 PZ05 — FrontendPages, Sofia Simonenko

- Issue: https://github.com/MaximB0nd/ai-stylist/issues/158 (FRONT-33).
- Before: `422997977b02c4298c2d4a6bdd88e17bf3f32bea`.
- Product fix and native helper: `e0db688fcfd16c8fcf8a808b3279580780b76e62`.
- Submission: `0104-pz05-simonenko-v1`.

## Scope and actual discovery

FrontendPages owns the public home/gallery/information pages and common
navigation. The selected defect is the privacy section indicator, not generation,
backend_core, or the previously known missing-IntersectionObserver case.

Real Edge at 1366x768 reproduced a mismatch in three repeats: clicking section 1
or 9 marks section 4 current. Section 21 works. A native anchor should identify
the requested current section at its CSS scroll offset. Link targets exist,
hashes change and scrolling succeeds; no JS exception explains the cause.
Hypotheses were recorded before CDP debugger observation. Actual Debugger.paused
events show the selected frame/stack and observer entries. At the bad update,
section 1 is at 100.375px with scroll-margin-top=100px, outside observer root
168..292px; section 4 at 263.046875px is selected instead. This is a natural
behavior defect; no mutation or artificial DOM/API replacement was used.

The fix uses the CSS offset for section selection, checks the document end,
schedules scroll/resize updates with requestAnimationFrame and releases listeners
on reinitialization. The module query version is updated for browser cache refresh.

## Real checks

`browser_regression.cjs` uses identical actions and expected IDs on both versions;
its version argument changes only the evidence filename. Before: six failed and
three passed checks, exit 1. After: nine passed, exit 0. Additional real browser
checks cover direct hash, scroll-to-top, navigation away/back and 390x844 viewport:
six passed. No request interception, fake server responses or replacement DOM.

Existing JS unit suite with coverage: 70 passed, 0 failed. These unit tests retain
their existing isolated fixtures and are separate from the real browser evidence.
Python frontend suite: 49 passed. The first exported-image run lacked `.git`/git
and `.source-revision`, so three old generation-lab tests failed. Supplying the
real snapshot revision with the `+dirty` marker for the two JS overrides makes
the exported package valid; all 49 then pass. The original environment failure
is retained as `python-tests-unstamped.log`. `stand.py` now writes the actual
selected revision into the exported package automatically.

## Native function and product connection

`native/count_byte.asm` implements
`size_t frontend_count_byte(const unsigned char *buffer, size_t length, unsigned char value)`.
It counts matching bytes, returns 0 for an empty buffer and reads exactly length
accessible bytes. A nonempty buffer must be valid; the C bridge validates NULL
and returns SIZE_MAX on invalid input. Debug also asserts the precondition.

`scripts/inspect_assets.py` reads real frontend CSS/JS and calls the helper through
ctypes and the C bridge. It reports actual byte counts and newline-byte matches,
comparing them with Python bytes.count. It is a frontend resource-inspection
utility, permitted for browser stacks by method section 3; it is not a browser
WebAssembly implementation or an unrelated backend feature. No speed claim is made.

Functional checks: seven inputs per build, 14 passed. Real info.css: 10288 bytes,
524 LF bytes; real corrected layout.js: 3568 bytes, 111 LF bytes on the measured
Windows working tree. Git checkout line endings can alter byte lengths; hashes
and actual lengths are saved in native.json.

GDB shows rdi=the passed buffer, rsi=4, dl=0x0a and rax=2; changing length to 1
returns 0. At entry rsp&15=8, [rsp] is the C caller return address. rbx, rbp,
r12-r15 are unchanged across the call. Actual addresses are process-specific.
Predictions were saved in abi-predictions.md before GDB execution.

Debug: -O0 -g, C locals available=4 and matches=0 before the native call;
invalid NULL+length=1 aborts with SIGABRT (Python returncode -6).
Release: -O2 -DNDEBUG, no C DWARF locals; the same invalid input is rejected by
the explicit guard with SIZE_MAX, and the checking child exits 0. Normal input
returns 2 on both builds. The caller C frame exists in both backtraces.

The original generic toolchain image is reused and its image ID is saved in
environment.json. Dockerfile.tools provides a fresh-build recipe; package
versions may differ on a future rebuild and must be recorded again. Pending
GDB breakpoint warnings before ctypes loads the shared library are expected;
the subsequent resolved breakpoint and completed call are shown in each log.

## Six screenshots — show the saved actual protocol

From the repository root:

```text
python src/frontend/labs/debug_execution/show.py defect
python src/frontend/labs/debug_execution/show.py watch
python src/frontend/labs/debug_execution/show.py modes
python src/frontend/labs/debug_execution/show.py function
python src/frontend/labs/debug_execution/show.py abi
python src/frontend/labs/debug_execution/show.py disassembly debug
python src/frontend/labs/debug_execution/show.py disassembly release
```

The last two views are parts of figure 6. Keep the actual mov/call/cmp/jump
instructions in the shot, not only function labels. These commands display
recorded evidence; live reproduction commands follow below.

## Repeat the actual experiment

Prerequisites: Docker Linux engine, Git history for both revisions, Python,
Node.js and Playwright with installed Edge/Chromium. Install Playwright in a
separate local tooling directory, e.g. `npm install --prefix .venv/pz05-browser playwright`.
Set PLAYWRIGHT_MODULE to that directory's absolute node_modules/playwright path,
or use an already installed package. The recorded experiment used local Edge
159.0.4402.78 and Node 24.19.0. For Chromium set PLAYWRIGHT_CHANNEL appropriately
and install the corresponding browser via Playwright. No test routing mocks.

The local base image ai-stylist-frontend:latest is required by stand.py; it can be
built with `docker build -t ai-stylist-frontend src/frontend`. Its actual image ID
and Python 3.14.9 runtime are recorded. The two exact, stateless coursework
containers are recreated by stand.py; application backend/database containers
are not touched. Only loopback ports 15095/15096 are published.

```text
python src/frontend/labs/debug_execution/stand.py before
node src/frontend/labs/debug_execution/browser_regression.cjs before
node src/frontend/labs/debug_execution/browser_debug.cjs
python src/frontend/labs/debug_execution/stand.py after
```

Set FRONTEND_TEST_URL=http://127.0.0.1:15096 for the after run:

```text
node src/frontend/labs/debug_execution/browser_regression.cjs after
node src/frontend/labs/debug_execution/browser_extra.cjs
```

The before test intentionally returns exit 1. Browser clients use public pages;
AI generation and backend business operations are not part of this experiment.

Native reproduction in PowerShell (from the repository root):

```powershell
docker build -t stylist-frontend-debug-tools -f src/frontend/labs/debug_execution/Dockerfile.tools .
New-Item -ItemType Directory -Force .venv/sofia-pz05-private | Out-Null
docker run --rm --cap-add SYS_PTRACE --security-opt seccomp=unconfined --entrypoint python -v "${PWD}:/work:ro" -v "${PWD}/.venv/sofia-pz05-private:/build" -v "${PWD}/docs/experiments/frontend-debug-execution/results:/results" -w /work stylist-frontend-debug-tools src/frontend/labs/debug_execution/run_native.py /build/native /results
```

run_native.py rebuilds, runs actual checks/GDB/objdump and overwrites the saved
protocols with the new results. Preserve predictions before rerunning. Existing
source/version hashes, tool versions and observations document the submitted
stand; addresses and timing are not promised to repeat exactly.
