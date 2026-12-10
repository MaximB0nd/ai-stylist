# Backend release laboratory plan

Approved scope: MDK03.02 practical work 5, backend_core only (issue #149).

- [x] Package: locked dependencies, non-root release image, Compose, manifest and checksums; own CI job after tests.
- [x] Install: load package into a new Compose project without source mounts; real PostgreSQL and MinIO.
- [x] Verify: two roles, unrelated Nginx before/after, dependency outages, TTL configuration.
- [x] Maintain: second release, unchanged configuration/data, quiesced backup and verified restore.
- [x] Record: actual logs, environment and limitations, DOCX with seven screenshot placeholders.

The existing development Compose and unrelated local changes are preserved. No AI generation is claimed. Laboratory albums are explicitly seeded via real SQL/S3; normal HTTP reads and authentication use production code. No mocks or patched dependencies are used. Destructive checks target only the dedicated laboratory project and its known fixture.
