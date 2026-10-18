# Start here — project handoff

**Last handoff captured:** 2026-10-18 (Asia/Kolkata)

## Origin

This starter was created from the user's Google Drive `Codebase` folder. That folder is a fleet-dispatch design/skill package with a README, project rules, references, docs, SQL/deployment artefacts, estimator, Taiga CSV, and a verifier. It did not include the product's Flutter or FastAPI source implementation.

- Drive folder: https://drive.google.com/drive/folders/12xes1NGCMTVd2nTZbauGJYR6wZXxrMJl
- VPS comparison: https://drive.google.com/file/d/1dB3z3EWQkEbAHCQnVJvGf3plVrTHzpGf/view
- Compose draft: https://drive.google.com/file/d/1coxGoPLL7z2nVkdvJX6e_rt3-ToBZ5PB/view
- SQL schema draft: https://drive.google.com/file/d/1mR5iDKXElbn5QFz0qSXt_hWM91l0w3CH/view
- Estimator: https://drive.google.com/file/d/1fTWjhCJiBdLwB6LcA0wP9apBV_58xdFO/view
- 24-story backlog: https://drive.google.com/file/d/1o3qYTyFOHQqeq1E-VzS_6l5dMhwWHME7/view

## Product in one paragraph

A private dispatch and tracking product for an owner-operated fleet of 40+ trucks in India. Shippers post loads; eligible drivers receive expiring offers with a transparent, truck-specific quote; one driver accepts, the shipper confirms, and the trip proceeds through pickup, transit, proof of delivery (POD), completion, and later settlement. The product is not an open marketplace between strangers.

## Baseline technical decisions

- **Mobile:** one Flutter codebase, two Android/iOS flavours for shipper and driver.
- **API:** FastAPI, async SQLAlchemy, Alembic, Pydantic v2; REST/OpenAPI contract.
- **Database:** Postgres 16 + PostGIS. Postgres owns state transitions, trip/offer race guards, audit events, and quote snapshots.
- **Jobs:** Redis 7 + ARQ for offer expiry and notification work. Redis is not the system of record.
- **Deployment:** Docker Compose on one VPS; Caddy terminates TLS; Cloudflare DNS/proxy; no Kubernetes at this stage.
- **Files:** POD photos and invoices in object storage (R2 or equivalent), never on VPS disk.
- **Notifications:** FCM push plus a paid Indian SMS fallback (e.g. MSG91) where required.
- **Location:** driver-only foreground service during an active trip; no `ACCESS_BACKGROUND_LOCATION`.

## Decisions that must not drift

1. Trip state and settlement state are separate axes.
2. Every mutating API action is idempotent; offer acceptance and truck booking are guarded in the database.
3. Store the quoted price breakdown and rate-card version on the trip at acceptance time.
4. Push is only a hint; the server-side TTL job is authoritative.
5. Geocode once and cache coordinates; do not repeatedly call paid mapping APIs for the same route.
6. Keep Postgres and Redis off the public internet. Expose only Caddy (80/443) and secured SSH.
7. No POD photos, DB backups, or unbounded logs on the VPS disk.

## Current state and first actions

- This repository is a scaffold, not a functioning dispatch product.
- The inherited SQL has only been reported as grammar-validated; it has not been executed against a real Postgres instance.
- Resolve the integration issues in [`KNOWN_ISSUES.md`](KNOWN_ISSUES.md).
- Next: run a real Postgres 16 + PostGIS test; convert reviewed schema changes into Alembic migrations; implement identity/trips/offers; build the concurrent-accept and replay-safety tests before feature UI.
- Set up GitHub CI and the private repo before accepting production secrets or personal data.

## VPS note from the user's plan screenshot

Hostinger KVM 2 shown: 2 vCPU, 8 GB RAM, 100 GB NVMe, 8 TB bandwidth. This is a reasonable single-server starting point for development/pilot, not high availability. The screenshot shows ₹799/month introductory pricing and renewal at ₹1,199/month for two years; re-check the final checkout and region before paying. Keep routing (OSRM), POD files, and backups from consuming the VM's RAM/disk.
