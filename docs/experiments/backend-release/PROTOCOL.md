# Backend release laboratory, 2026-12-10

Issue #149, PR #150. Code: 58d6a8958608fc57c7d3c0b7f580c7bdead5ed66.
Results are actual executions, not a simulated terminal transcript. Credentials and presigned URLs are excluded.

## Before installation

Docker Engine 29.7.2, Compose 5.4.0, Windows 11 Home 10.0.26300. No application containers were running.
Created independent `stylist-pz05-compat` Nginx on 127.0.0.1:18081: HTTP 200.
Image ID before and after: 65645c7bb6a0661892a8b03b89d0743208a18dd2f3f17a54ef4b76fb8e2f2a10.
The installation created `stylist-pz05_database`, `stylist-pz05_objects`, `stylist-pz05_default`.
No existing application volumes were used or deleted.

## Clean-install finding

Candidate 1.0.0 (171b2ea) was rejected before migrations: production requires ADMIN_COOKIE_SECURE.
Corrected the dedicated loopback package to staging; public production still requires TLS/secure cookies.
Successful candidate 1.0.0-rc2 (dc20c28): package SHA-256 verified, images loaded from archive,
Alembic upgrade head completed, health 200, backend UID=10001:10001, mounts=[].
Host Python 3.13.15; container Python 3.12.16; PostgreSQL 16.15; MinIO RELEASE.2025-09-07T16-13-09Z.

## Real infrastructure operations

`probe.py initial`: created two users through registration API, granted admin via local management CLI,
seeded a clearly labelled completed album using actual SQLAlchemy and S3 writes. Five PNG files 32x32.
No AI task was submitted; no dependency was mocked.

Album: 8f1711e9-0641-403e-88b3-a98943fd074e.
Initial HTTP checks: owner album=200, admin snapshot=200, admin foreign album=403.
Final hardened role check also uses the normal user's correct username/password against admin sign-in: 401.

`probe.py faults`:

```
minio stopped: HTTP 503; postgresql=ok, minio=unavailable
minio restarted: HTTP 200
db stopped: HTTP 503; postgresql=unavailable, minio=ok
db restarted: HTTP 200
```

TTL changed in private .env from 3600 to 120; after recreate, actual signed URL query X-Amz-Expires=120.
Five PNG downloads matched their original SHA-256.

## Update and restore

Loaded package 1.0.1 (58d6a89), preserving .env and fixture.json; same project and named volumes.
`GET /version`: version=1.0.1, revision=58d6a8958608fc57c7d3c0b7f580c7bdead5ed66.
Configuration SHA-256 before/after/restore: 92ed720a2f6a02a3ebb8a66bdae1ce3992287fee0d494814c592feaa811425e6.

`manage.py backup dist/pz05-backup`: stopped backend writes, pg_dump -Fc, stopped MinIO,
archived its volume, restarted services. Backup is private, ignored, and contains credentials.
`probe.py damage`: deleted only recorded fixture album/objects, verified API=404.
`manage.py restore ... --confirm-lab-overwrite`: pg_restore plus volume/config restoration, health ready.
`probe.py check` after restoration, exit 0:

```
album_id: 8f1711e9-0641-403e-88b3-a98943fd074e
photos: 5
image_hashes_equal: true
owner_read: 200
owner_admin_denied: 401
owner_admin_login_denied: 401
admin_snapshot: 200
admin_foreign_album_denied: 403
expires: 120
```

Actual PNG SHA-256 (order 0..4):

```
2d2fcf3027db994322c7c7a8e226a6fd2d66c6965072e484d51377c0303f838a
b8bbc10d631dcad2e2eb785db10e04c56e091b3662f1ecb1c7eb60134e00e912
6aac1cb00f6ed5a0d362e548d86cdfd038db4be559052fdf3dee488db67033fb
5fac4e7e63ee3ae0b6d905f9c5f713190840ff06b9f6da0086d5c47a76b596ca
d5bcf8f94f03a0f20e53806d5cb201e583859b831332467b2d70ab60a2dfa8a5
```

## Automated checks

Windows existing Python environment: 322 passed, 5 skipped (21.95s).
Linux release dependencies with project pytest configuration: 322 passed, 5 skipped (14.52s).
Ruff 0.11.13, scoped F rules on new Python scripts/main.py: passed. pip check inside release build: passed.
Early manual Linux invocations lacked project pytest configuration and had invalid Docker dotenv syntax;
those invocation errors were corrected before the successful full run.
An overlapping check was interrupted by maintenance; the final sequential post-restore check above passed.

GitHub Actions Backend Release Package run 48632426843: completed/success on 58d6a89.
All stages passed, including loading images.tar, actual installation/role probes and dependency stops.
Artifact ID: 16451155802. CI and tags are recorded in results.json. No review from another student is fabricated.

Downloaded the actual CI artifact to dist/pz05-ci-artifact.zip, extracted its backend-release.tar.gz,
verified SHA256SUMS, loaded images.tar and updated the local installation from that package.
The final probe again passed: same album, five image hashes, role denial and expires=120.
Backend Tests run 48632427202 and Docker Check run 48632426879 also completed successfully.
