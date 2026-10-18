# Security and operations baseline

## Secrets and access

- Never commit `.env`, SSH private keys, Firebase service-account JSON, MSG91 credentials, R2 keys, JWT signing keys, or payment credentials.
- Store production secrets in a root-owned file with restrictive permissions or Docker secrets; add only the secret *names* to documentation.
- Use separate least-privilege credentials for the API, database migration, POD storage, and backup bucket where practical.
- Disable public Postgres (5432), Redis (6379), API development port (8080), and Docker remote API. Expose only Caddy on 80/443; secure SSH separately.
- Protect the admin panel with strong authentication and preferably Cloudflare Access/VPN. Log administrative actions.

## Database and backups

- Use Postgres named/persistent storage and tested migrations. Avoid running schema upgrades as an app-container startup side effect.
- Nightly encrypted backup to a separate object-storage failure domain; retain a rolling window. Add WAL archiving/PITR before the business depends on the system for money/dispatch evidence.
- Test a restore monthly (or before a significant release); record the command and result in the runbook.
- Keep POD images off the VPS and use signed URLs. Apply a retention policy to GPS/location data and restrict staff access.

## Availability and monitoring

- A single VPS has no automatic failover. Maintain a restore/migration runbook and a tested offsite backup.
- Use an external uptime probe; a monitor running only on the VPS cannot alert if the VPS itself is down.
- Enable Docker log rotation. Do not install a heavy self-hosted logging/metrics suite on this small server.
- Alert on disk, RAM, DB availability, backup failure, worker backlog, and stale in-transit trips.

## Release discipline

- Every change goes through lint/tests and a review. Pin production images/tags; avoid unattended `latest` updates.
- Take/verify a backup before a destructive migration. Run Alembic explicitly and inspect the result.
- Keep a `CHANGELOG.md` or release notes with date, commit, migration, deploy, and rollback notes.
