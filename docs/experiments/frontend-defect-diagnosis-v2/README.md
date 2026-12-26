# MDK01.04 PZ06 — new boundary-selection defect

Sofia Simonenko, C324. Issue: https://github.com/MaximB0nd/ai-stylist/issues/160.
Submission tag: `0104-pz06-simonenko-v2`.
Baseline: `2b0a1e8d63fb44310c5644e15690d8eb268be494`.

The new case was found by real browser exploration: the six links passed at
1366x768, but sections 13 and 17 selected section 21 at 1920x1080. This case was
not seeded. Initial discovery, predictions, conditional debugger pauses and the
failing regression are retained separately in results/. Earlier v1 evidence is
unchanged and is not used as the new case's measurements.

## Root cause and correction

At a real updateCurrent pause, hash points to section 17, scrollY=987,
innerHeight=1080 and documentHeight=2067: scrolling has reached its limit.
The target top is 376.5625px, so native scrolling cannot reach the CSS offset
100px. Nevertheless the old end-of-document rule picks the last section 21.
The same wrong state remains at 300, 1000 and 1500 ms.

The correction preserves an explicit anchor target at this clamped boundary.
Manual wheel/touch/scroll-key input releases that target; ordinary viewport
selection still selects the last section at the bottom. Hash navigation and
repeated anchor clicks are handled, and listeners are disposed on reinitialization.
The pure choosePrivacySection helper has six geometry tests derived from the
recorded boundary and normal cases. Actual browser regressions test the DOM.

## Diagnostics

`/privacy?navigation_diagnostics=1` enables local console diagnostics. The new
remainingScroll and targetGap fields distinguish a reached document boundary
from an unfinished target alignment. Existing targetId/selectedId/matched show
the selection outcome. The settled record follows 350ms without scroll/selection
activity. Intermediate records are not a final failure verdict. No page content,
full URLs, credentials or remote telemetry is emitted; the mode is off by default.

The instrumented snapshot keeps layout.js byte-for-byte identical to the baseline
and replaces only the diagnostic module. Its distinct snapshot manifest and
results prevent confusion with an unmodified original. Windows CRLF bytes are
preserved for the baseline layout to match the initial served-byte hash; this
changes no expressions and the before snapshot has the same SHA-256 as discovery.
The exact initially served layout bytes are preserved as baseline-layout.base64
so Git line-ending normalization cannot change that byte-level evidence.

## Reproduce

Requirements: Docker Linux engine, cached `ai-stylist-frontend:latest`, Python
3.11+, Node, Playwright and installed Edge/Chromium. Set PLAYWRIGHT_MODULE to the
installed Playwright package directory and optionally PLAYWRIGHT_CHANNEL.
From a checkout of the submission tag:

```powershell
python src/frontend/labs/defect_diagnosis/stand_v2.py all --after-revision 0104-pz06-simonenko-v2
python src/frontend/labs/defect_diagnosis/run_v2.py
```

Only `stylist-sofia-pz06v2-before`, `stylist-sofia-pz06v2-after`, and
`stylist-sofia-pz06v2-instrumented` are recreated on loopback ports 15115–15117.
Other application and coursework containers remain untouched. No AI/backend
responses are substituted: the public privacy page does not require them.

The before and instrumented browser tests intentionally exit 1 when the natural
defect is reproduced; after must exit 0. Failed infrastructure/checks exit 2.
run_v2.py runs the actual browser checks, CDP trace, extra input scenarios, full
JS unit suite with coverage and frontend Python unittest discovery. Unit fixtures
are separate from the real-browser evidence, which uses no route interception
or replacement DOM/API. See environment.json and runs.json for actual commands.

## Four screenshots

```powershell
python src/frontend/labs/defect_diagnosis/show.py reproduce
python src/frontend/labs/defect_diagnosis/show.py trace
python src/frontend/labs/defect_diagnosis/show.py compare
python src/frontend/labs/defect_diagnosis/show.py diagnostics
```

These commands display saved actual v2 protocols; they do not perform a new
browser run. The report links each view to its raw versioned source.
