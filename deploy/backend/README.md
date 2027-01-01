# Backend release: MDK03.02 practical work 8

Target: Docker Desktop Linux containers / Linux amd64, Docker Compose v2 and host Python >=3.11.
Install the verified release archive, not a checkout. The package includes three images, migrations inside the backend image,
Compose, manifest and checksums. No compiler, pip installation or application sources are required on the host.
Python is used only for the standard-library maintenance scripts.

```
python manage.py verify
python manage.py init
python manage.py load
python manage.py up
python probe.py initial
```

The dedicated project is `stylist-pz08-rc3`; ports 18089 and 19009 bind to loopback. Existing applications and
volumes are not used. Configure a real AI_CORE_URL and matching tokens in the local `.env` before actual
generation. The laboratory fixture is explicitly a completed seeded album, not an AI-generated result.
No AI server, transport or database is mocked. AI generation is outside this installation experiment.

Release configuration is separate from application files. Secrets are generated locally, never packaged.
Protect `.env` and backup files with OS permissions; on Windows restrict their ACL to the operator.
The loopback-only package uses ENVIRONMENT=staging because production correctly requires secure cookies.
HTTP admin cookies are permitted only on this loopback laboratory installation; TLS and secure cookies
are needed for public deployment. The backend runs as UID 10001, without the Docker socket or host source mounts.
Only the trusted operator may invoke Docker and maintenance commands; application roles receive no host access.

Before fault injection write the prediction: `/health` is 200 with both checks `ok`; stopping MinIO or
PostgreSQL yields 503 and `unavailable` for that dependency, then 200 after restart.
`python probe.py faults` performs these real stops and always attempts to restart the dependency.

Change `MINIO_PRESIGNED_TTL=3600` to `120` in `.env`, then run `python manage.py up` and
`python probe.py ttl`. The real signed URL must contain X-Amz-Expires=120; a download must still match SHA-256.

Update: obtain the next package, verify/load it; copy `.env` and the private laboratory verification
record `fixture.json` from the installed package into its directory. Neither file belongs in Git or the release archive.
Run the new package's `manage.py up` with the same project name. Compare `.env` SHA-256, version from
`docker compose ... exec -T backend cat /app/release.json`, and `python probe.py check` before/after.
Do not run `down -v`. This lab update does not change the database schema.

```
python manage.py backup /absolute/new/backup-directory
python probe.py damage
python manage.py restore /absolute/new/backup-directory --confirm-lab-overwrite
python probe.py check
```

Backup stops application writes and MinIO for a consistent pg_dump + object-volume archive. It contains
credentials and must remain private. Restore overwrites ONLY the dedicated project's database and object volume.
The explicit damage step removes only the recorded laboratory album and PNG. Never apply these commands to
a production installation. Before restore compare the known Compose project/volume names with `docker compose ps`.
All assertions must pass; a created backup without a successful restore is not a verified backup.

Compatibility: start a real separate Nginx on 18081 before installation; record its image ID and HTTP response.
Repeat after installation. Keep its configuration and container unchanged; backend uses 18089 instead of 18081.

Evidence: `python probe.py` emits JSON without credentials, JWTs or presigned URLs. Save output and service logs
under `docs/experiments/backend-release/`. Screenshots: CI; clean install; two-role access;
dependency outage; TTL change; updated version/config; restored IDs and PNG checksum.

## PZ08 personal installation section: Ivan Shulga

Exact source RC tag/commit, package version, build ID and image IDs are in
manifest.json. Compare the outer archive SHA-256 with the build protocol before
extracting; then follow verify -> init -> load -> up -> probe.py initial above.
Check /version against manifest.json and /health=200 with both checks ok.

The backend uses 2 CPUs, 512 MiB RAM and a 64 MiB staging tmpfs. The working
BODY_LIMIT is 25165824 bytes of the complete multipart body, inclusive.
2097152 is only a reduced test setting. After changing BODY_LIMIT run manage.py
up to recreate the same installed image. The separate 10 MiB per-photo check
still applies. This is not an aggregate quota for concurrent requests.

Restrict local .env, fixture.json and backup ACLs to the operator on Windows;
POSIX chmod alone does not establish a Windows ACL. Keep these files private.

The accompanying Release Gate can be FAIL even when installation succeeds.
Public hosting and frontend/AI acceptance are outside this loopback component
check. Unresolved significant applicable findings must be addressed on a new RC
before transfer. Do not overwrite an existing tagged package.

## RC3 runtime and isolated upgrade

The S3 image contains PGSTY Silo 20261226 (a maintained MinIO fork). It keeps the
MinIO SDK and S3 data/API contract. New installations default to PROJECT_NAME=
stylist-pz08-rc3, BACKEND_PORT=18089 and S3_PORT=19009. The maintenance scripts
read these non-secret values from .env. The recorded RC2 upgrade used an
independent private database/object backup restored to new RC3 volumes, leaving
RC2 volumes intact. Check old album IDs, owner/admin access and all five PNG
hashes after the transition. A successful upgrade does not alone establish
Release Gate; use the version-linked quality section and complete protocols.

Restore isolation: manage.py restore rejects backup configuration from another
Compose project, different published ports or different database/S3 credentials
before stopping services or modifying data. This prevents a copied backup .env
from redirecting later Compose calls. Restoring to a different project is a
separate controlled migration, not an invocation of this overwrite command.
