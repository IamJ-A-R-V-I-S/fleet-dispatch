# Project log

This file records where the work started and the notable choices made. Add a dated entry for each meaningful architecture, scope, migration, or deployment decision.

## 2026-10-18 — initial handoff into a Git-ready starter

- Started from the user's Drive `Codebase` package, which contains specifications and deployment/database artefacts but no working Flutter/API application source.
- Captured the initial target: private owner-operated Indian fleet, about 40 trucks; planned stack FastAPI, Postgres 16/PostGIS, Redis/ARQ, one Flutter app with driver/shipper flavours, Docker Compose/Caddy, Cloudflare/R2.
- Captured the user's selected Hostinger KVM 2 screenshot: 2 vCPU, 8 GB RAM, 100 GB NVMe, 8 TB bandwidth; ₹799 introductory price and ₹1,199/month renewal for two years. This is a single-server pilot target, not HA.
- Added only starter scaffolding: health endpoint, test, local Compose, mobile placeholder, production Compose example, setup/operations docs, and CI test workflow.
- Logged inherited handoff issues in `KNOWN_ISSUES.md`; none are considered resolved by this scaffold.
- GitHub connector was unavailable in the Arena chat, so no remote repo was created. See `PUBLISH_TO_GITHUB.md` to publish this directory as a private repo.

### Next entry

Record the first real Postgres 16 + PostGIS schema test (exact command, database image/version, result, corrections) and the first CI run. Do not write "works" without the command/output or a linked test.
