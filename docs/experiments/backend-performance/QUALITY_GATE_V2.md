# Quality Gate v2 — backend album retrieval

Extends the PZ03/PZ05 functional policy (pytest and image validation remain applicable).
Measured operation: complete authenticated GET album JSON including parsing/correctness validation.
Requirements trace: FR-BACK-03 plus educational PERF-01/02 approved in the measurement plan before runs.
No accepted historical performance SLO or instructor approval is invented.

Absolute acceptance: every one of three series must have all 200 correct responses, no timeout/deadline,
five downloadable PNGs with original hashes, health 200; p95 <=250 ms / RSS <=256 MiB at c=1,
p95 <=1000 ms / RSS <=384 MiB at c=4. RSS is maximum sampled backend-process RSS only.

Relative comparison: reference 1.0.0-rc2 (dc20c28), candidate 1.0.1 (58d6a89), same input/state/limits.
Time metric = median of three per-series nearest-rank p95 values; resource metric = largest of three sampled RSS maxima.
Threshold = reference * 1.20; equality passes. Above threshold yields WARN on this shared host.
Rationale: predeclared educational 20% tolerance for a noisy workstation, not calibrated production reliability.
Inspect observed series ranges; overlap means no causal or statistical improvement claim.
On WARN, retain all raw data and repeat in comparable conditions before concluding reproducible regression.
No automatic CI block is introduced on shared runners. A dedicated-runner blocking rule requires separate validation.

Gate implementation: src/backend_core/labs/operating_characteristics/summarize.py.
Tests cover nearest rank, equality, above threshold and improvement (4 passed).
Results: summary.json; individual request and RSS data: raw/*.json. Stress does not use c=1/c=4 acceptance limits.
