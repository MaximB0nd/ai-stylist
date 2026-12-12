# PZ06 predeclared measurement plan — 2026-12-12

Issue #151, BACK-15. Approved before measurement by the project owner.
These are educational acceptance criteria, not historical requirements or claimed teacher approval.
Trace: FR-BACK-03 (owner album retrieval) from PZ01, album contract and release maintenance from PZ05.
Quality Gate v1's functional checks remain unchanged; v2 adds performance trend assessment.

PERF-01: GET album, HTTP send to complete JSON, p95 nearest rank, <=250 ms at c=1 and <=1000 ms at c=4.
PERF-02: maximum sampled backend-process RSS during requests, <=256 MiB at c=1 and <=384 MiB at c=4.
Correctness: zero incomplete/incorrect responses; five matching photo IDs in order, same owner/album/title.
Separately download all five actual PNGs from MinIO after each series and compare SHA-256; downloads excluded from GET timing.

Real PostgreSQL and MinIO, no mock transports or repositories. Dedicated project stylist-pz06.
Two existing release images: 1.0.0-rc2 (dc20c28), 1.0.1 (58d6a89); no claim of algorithm optimization.
Same dependencies, 2 CPU / 512 MiB backend limit. Same PostgreSQL and MinIO/data across versions.
One stable client image (1.0.1), separate process/container, backend PID namespace joined for /proc/1/status RSS.
Client resources are not counted in backend RSS. Sample every 20 ms; this is not a guaranteed absolute peak.
Five deterministic 512x512 RGB PNGs, seeded explicitly in real SQL/S3; no AI generation claimed.
Warm caches: 20 warm-up GETs excluded; no OS/page-cache flush; DB stays running. New backend process per series.
Three rounds per version/mode, 200 requests each; reverse version order in round 2. Record all requests including failures/timeouts.
Record p50/p95/min/max, sample RSS, elapsed/success throughput; don't discard outliers or failed requests.
Stress: current version, c=8,16,32; 200 requests per step, <=30 s overall per step, request timeout 5 s.
Stop subsequent steps on server crash, health failure, corrupt result or overall deadline; preserve partial outcomes.
After stress: c=1 / 200 requests and PNG integrity; compare to current baseline.

QG-v2: compare each mode at identical inputs, median of three per-series p95 values, time ratio <=1.20.
RSS ratio <=1.20 is a secondary trend warning, not a new acceptance limit. Equality passes.
20% is a predeclared educational tolerance on a shared workstation, not an empirically established production SLO.
Above tolerance: WARN/repeat under comparable conditions, never silently PASS or automatically block shared CI.
Overlapping observed ranges: mark uncertainty; retain verdict and recommend repeat rather than causal conclusions.
Absolute acceptance and relative regression are separate outputs. No thresholds changed after seeing data.

Deliverables: raw requests/RSS JSON, summary, operational scripts, report with three screenshot placeholders and immutable submission tag.
