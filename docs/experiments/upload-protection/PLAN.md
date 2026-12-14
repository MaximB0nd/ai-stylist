# PZ07: predeclared protection criterion

Recorded before implementation, 2026-12-14. Issue BACK-16 (#152).

Operation: POST /api/v1/generations (including a trailing slash).
Assets: backend upload staging, PostgreSQL albums and MinIO objects.
Trust boundary: client-controlled HTTP body -> application multipart parser.

The production default is 24 MiB for the complete multipart body, inclusive.
The existing 10 MiB per-photo validation remains independent. Before invoking
the multipart parser, stage no more than the configured body limit. Use at most
1 MiB of in-memory staging, then a temporary file. Reject an advertised excess
without reading the body. Independently count actual bytes, including requests
without Content-Length. Do not write the chunk that would exceed the limit.
Close staging on success, rejection, disconnect and downstream exceptions.
Return 413 with code UPLOAD_BODY_LIMIT and a server-generated request ID.
Diagnostics contain only the ID, event code, configured limit and byte counts.

Real isolated Docker stack: PostgreSQL, MinIO and backend; AI Core is not
required for this ingress property. Successful uploads persist sources and an
album; unreachable AI dispatch remains a real transient failure, not a mock.

Checks: valid body L-1, L and L+1; streamed excess without Content-Length;
advertised excess; interrupted upload; valid request after rejection. Query real
DB and object store before/after each rejection. Observe temporary directory
during a paused upload exceeding the 1 MiB spill threshold and after cleanup.
Check working 24 MiB limit as well as a reduced 2 MiB limit using the same code.
Use a harmless marker in form padding to check diagnostic non-disclosure.

Residual risks: concurrent individually valid requests, slow clients, proxy
buffering, and bytes already delivered by the ASGI server are not bounded by
this per-request staging criterion. No claim of complete DoS protection.
