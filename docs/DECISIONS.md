# Architecture decisions

| ID | Decision | Status | Reason / guardrail |
|---|---|---|---|
| ADR-001 | Start as one monorepo | Accepted | API, worker, mobile, infra and runbooks must evolve together; split only for a demonstrated team/release need. |
| ADR-002 | One Flutter app, shipper and driver flavours | Accepted | One codebase/release train; role is authorized by a server-issued token, never a UI toggle. |
| ADR-003 | FastAPI + async SQLAlchemy + Alembic + Pydantic v2 | Accepted | This is the handoff's chosen backend stack. |
| ADR-004 | Postgres 16 + PostGIS is the system of record | Accepted | Enforce trip/offer invariants and record audit events in the database. |
| ADR-005 | Redis 7 + ARQ for jobs; no BullMQ | Accepted | The handoff selected Python/ARQ. Reconcile the inherited Compose comments before deploying. Do not let an eviction policy silently evict queued work. |
| ADR-006 | Docker Compose on one VPS for the pilot | Accepted | Lowest-operational-cost first deployment. It is not HA; document restore and outage procedures. No Kubernetes yet. |
| ADR-007 | Caddy + Cloudflare for ingress/DNS | Accepted | Keep app and database ports private; SSE responses must flush and send heartbeats. |
| ADR-008 | POD media and DB backups are off-host | Accepted | Use R2 or equivalent object storage; the 100 GB VPS disk is not a media/archive bucket. |
| ADR-009 | No background-location permission | Accepted | Driver-only foreground service while a trip is active; no `ACCESS_BACKGROUND_LOCATION`. |
| ADR-010 | OSRM is a later, separately sized component | Accepted | Avoid crowding Postgres/API on the initial 8 GB / 2 vCPU VPS. |
| ADR-011 | Trip and settlement states remain orthogonal | Accepted | A completed trip can remain unpaid; offline payment needs evidence/confirmation. |

## Revisit process

If changing an accepted decision, add a dated ADR with the reason, evidence, migration plan, cost impact, and which files/tests must change. Update this table and `docs/START_HERE.md` in the same change.
