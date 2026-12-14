# PZ07: upload protection

Issue: https://github.com/MaximB0nd/ai-stylist/issues/152
Personal area: backend_core. Criterion: PLAN.md; threat model: MODEL.md.

## Reproduce the real checks

Prerequisites: Docker Desktop Linux containers, Python 3, repository checkout,
and the local images from the real PZ05 package: stylist-backend-release:1.0.1,
stylist-postgres-release:16, stylist-minio-release:2025-09-07. Load that package's
images with its manage.py load command if necessary. The base runtime comes
from commit 58d6a8958608fc57c7d3c0b7f580c7bdead5ed66 (PZ05, PR150).
The lab Dockerfile overlays the current middleware, settings and main.py only.
An nginx:1.27-alpine image is also required for the proxy check.

From repository root:

```powershell
python src/backend_core/labs/upload_protection/run.py
python src/backend_core/labs/upload_protection/show.py checks
python src/backend_core/labs/upload_protection/show.py events
```

The script uses only project stylist-pz07, port 127.0.0.1:18087 and dedicated
volumes. It creates private .venv/pz07-private/runtime.env automatically; never
publish this file. Repeated runs create fresh test accounts and three albums per
series; no existing data is deleted. PostgreSQL and MinIO are real. AI Core is
not started or emulated: the actual dispatch connection fails transiently, while
the API persists the job for later recovery. The tested outcome ends at 202 and
the persisted album plus two valid PNG objects, not generated AI results.

Three series: direct 24 MiB, direct 2 MiB using the same configurable gate, and
24 MiB through isolated Nginx with a 25 MiB proxy cap. In each series check L-1,
L, advertised L+1, chunked L+1, disconnect and a new valid operation.
The paused disconnect scenario goes directly to backend in all series.
Final backend setting is restored to 24 MiB. The proxy uses request buffering
on, as in the project's main Nginx configuration. Both clear the upstream
Connection header for HTTP/1.1 API requests; otherwise Nginx's default close
header can reset an unfinished upload before the early 413 reaches the client.

Snapshots compare all album IDs/source keys and object names/sizes/ETags before
and after rejection. Successful cases additionally download both source PNGs
and decode them. Temporary files are observed through /proc/1/fd in the backend
PID namespace. The maximum is a sampled single-file size, not process RSS or a
proof of aggregate disk usage. Disconnect observation pauses at 1,310,720 bytes,
then verifies no upload FD remains and no album/object changes occurred.

## Screenshots

1. `python src/backend_core/labs/upload_protection/show.py model`
2. Open the PR diff for app/upload_limit.py: actual-count check, rejection branch,
   scoped temporary file, and version/URL visible. `show.py code` is an alternative.
3. `python src/backend_core/labs/upload_protection/show.py checks`
4. `python src/backend_core/labs/upload_protection/show.py events`

show.py reads saved real protocols, explicitly labelled as saved, and does not
run new requests. For a live rerun use run.py first. Saved request IDs must match
their corresponding event logs. Reruns replace results; retain a new tag for a
new submitted protocol. All report figures should link to the submitted tag.

## Limits

No overall DoS, TLS, distributed rate limiting, live AI generation or complete
log audit is claimed. Checks concern the new gate's diagnostics. The numerical
threshold applies to the whole HTTP body including multipart overhead; the
existing 10 MiB per-photo limit still applies afterwards. The app gate also runs
before authorization; slow/parallel unauthorized bodies remain a separate risk.
