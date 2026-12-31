# PZ08: backend handover criteria

Issue BACK-19: https://github.com/MaximB0nd/ai-stylist/issues/165
Recorded before the new package measurements, 2026-12-31.

Personal scope: backend_core ingress protection, album API and the distributable
backend/PostgreSQL/MinIO images. This is the backend component of AI Stylist;
no acceptance of the frontend or real AI generation is implied.

Reuse: PZ05 tag 0302-pz05-shulga-v1 provides packaging and maintenance scripts;
PZ06 tag 0302-pz06-shulga-v2 provides Quality Gate v2 and the HTTP/RSS client;
PZ07 tag 0302-pz07-shulga-v1 provides the upload guard and six actual scenarios.
Only the selected sources are reused; old run results are not new evidence.

Freeze committed sources with a new immutable RC tag. Record source commit,
build ID, manifest image IDs and the SHA-256 of the tested archive. Install from
that archive in project stylist-pz08 with dedicated volumes, backend 18088 and
S3 19008 bound to loopback. Backend limits: 2 CPUs, 512 MiB, temporary tmpfs 64 MiB.
No host application source mounts are permitted on the backend container.

R1: generate image SBOMs including OS and transitive application components;
scan known advisories with recorded tool/database versions; assess significant
findings against actual installed components and usage. Scan Git history from
the initial reachable commit through the source RC tag. Publish only safe
summaries; never raw credentials. A confirmed credential needs owner rotation.
Absent evidence or unresolved applicable significant findings blocks handover.

R2: repeat below/exact/advertised excess/streamed excess/disconnect/valid-after
scenarios with the installed image and real PostgreSQL/MinIO. Working inclusive
limit L=25,165,824 bytes and reduced test limit L=2,097,152 bytes use the same
installed code. Each successful case adds one album and two decoded PNGs; each
rejection/disconnect preserves DB/S3 snapshots and leaves zero temporary upload
FDs. Observe a real paused temporary file after 1,310,720 bytes, then closure.
Backend logs must contain correlated rejection IDs without marker/token/password.
The upstream Nginx path is outside this three-image component package; the
previous proxy experiment is a historical result, not a new installed-RC claim.

R3: functional tests and actual installation must pass. Repeat applicable PZ06
absolute criteria with three series of 200 requests at c=1 and c=4, 20 warm-ups,
fresh backend per series, five real downloadable PNGs and separate server RSS.
All requests correct, no errors/deadlines, health 200; p95 <=250/1000 ms and RSS
<=256/384 MiB for c=1/4. Use same-host fresh reference/candidate measurements for
the 20% relative comparison; equality passes. Above 20% is WARN and requires a
repeat on this shared host; it is not an automatic CI block. Never compare old
host measurements as if they were a controlled new baseline.

Release Gate requires traceable installable package, completed composition and
history assessments, protection confirmed in the installed RC, applicable
quality checks and version-linked personal quality/installation sections.
PASS permits only the stated loopback laboratory backend handover scope.
FAIL holds handover and names the blocker. Any changed package gets a new RC
tag/hash and affected checks; no invented RC1 failure or invented RC2 success.

Residual risks: simultaneous individually valid uploads, slow senders, public
HTTPS/deployment and actual AI results are outside this bounded laboratory
acceptance. A zero scanner result is not proof of absence of vulnerabilities.
