# Backend operating characteristics — MDK03.02 PZ06

Issue #151. Predeclared plan committed before measurement: 9a3b960 (PLAN.md).
The protocol uses actual release images from PZ05 / PR #150, not the current workspace app files.
No application behavior was changed to produce performance differences.

Reference image: 1.0.0-rc2 / dc20c2828ddee99dbe79fb229a7321f63c504d02.
Candidate image: 1.0.1 / 58d6a8958608fc57c7d3c0b7f580c7bdead5ed66.
Exact image IDs are in environment.json. Both images contain the same AlbumService algorithm;
observed differences must not be attributed to an optimization. They are distinct package revisions.

Hardware: Intel Core 7 240H, 10 cores / 16 threads, Windows 11 Home 10.0.26300, visible RAM 16462712 KiB.
Docker Engine 29.7.2, Compose 5.4.0, WSL2 kernel 6.18.33.2-microsoft-standard-WSL2.
Docker VM exposes 16 CPUs / 8165945344 bytes RAM. Only the three experiment services plus transient client
were running during observation. Background host applications were not disabled; CPU frequency and temperature
were not continuously monitored. These are shared-workstation measurements, not dedicated-runner benchmarks.

The backend and separate client each have a 2 CPU / 512 MiB limit, without CPU affinity.
Backend /proc/1/status VmRSS is sampled by the client using the shared PID namespace, every 20 ms.
This metric excludes client, PostgreSQL, MinIO, Docker VM and host memory; it is a sampled maximum,
not an absolute peak or a measurement of one Python function's allocations.

The JSON response includes five ordered photo IDs. Signing URLs does not download the image bytes;
the SDK uses the configured region. Actual MinIO downloads and SHA-256 checks follow each timed series,
outside GET timing and outside the RSS sampling interval. Input hashes/sizes are in input.json.
Each PNG is 512x512 RGB, deterministic noise, about 769.6 KiB (actual sizes about 788,084 bytes).
Authentication, SQL fixture creation, process startup, 20 warm-up GETs and downloads are excluded from request timing.
The timer includes receipt/JSON parsing/correctness validation. OS/PostgreSQL caches are warm, never flushed.
Backend is recreated for each of the 12 work series. No recreation between stress and recovery.

Run (from repository root, Docker images from PZ05 must already be loaded):

```
python src/backend_core/labs/operating_characteristics/run.py
python src/backend_core/labs/operating_characteristics/summarize.py docs/experiments/backend-performance
```

Private random credentials are created under .venv/pz06-private, never committed.
The dedicated project stylist-pz06 has its own network and volumes; PZ05 data are not used or deleted.
The script reuses the saved fixture when rerun; archive old raw results before collecting a new series.
Do not run two experiments concurrently. Images must remain available, including both historical versions.

Saved request records: raw/*.json. Each contains revision, c, exact times, failures/deadline, ordered requests,
RSS timestamps, independent S3-integrity flag and health outcome. summary.json is derived, not hand-entered.
200 requests per series, three rounds per version/mode, then 3 stress steps and one recovery: 3200 measured
requests total; warm-up/control/download traffic is additional. No failures or timeouts were discarded.

Quality Gate v2 adds to the functional gate from PZ03/PZ05. PLAN.md records educational absolute thresholds
and a predeclared 20% regression tolerance. Teacher approval is not claimed. Source for these new limits is
the project owner's approved experiment plan, not old FR-BACK-03. Both p95 and RSS have limits at c=1 and c=4.
Time regression compares medians of the three per-series p95 values, not the p95 of three observations.
Maximum RSS compares the three series maxima. Equality passes; above tolerance warns on this shared host.
All time ranges overlap; descriptive reductions do not establish causal improvement or statistical significance.

For screenshots of the ACTUAL SAVED protocol (no new measurements):

```
python src/backend_core/labs/operating_characteristics/show.py series
python src/backend_core/labs/operating_characteristics/show.py stress
python src/backend_core/labs/operating_characteristics/show.py gate
```

Include the relevant raw/summary path and submission tag below each screenshot in the report.
For fresh reproduction use run.py, then summarize.py; saved display is not a new experiment.
Pure statistics checks: `python -m pytest src/backend_core/labs/operating_characteristics/test_statistics.py -q`.
They check nearest-rank p95 and equality/above-threshold cases, without service mocks.

Limits: only short bursts of 200 requests; no AI generation, no long-term leak test, no production capacity claim.
Stress below the selected limit may complete without failure; this does not establish a general maximum throughput.
