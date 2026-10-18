# Inherited artifact issues to resolve before production

These were found by reviewing the Google Drive handoff on 2026-10-18. They are not assertions that a live service is broken; the artifacts have not been deployed from this starter.

1. **No product implementation in the Drive package.** It contains specifications, starter SQL, config, estimate/backlog, and a verifier, but no actual Flutter app or API source. This repo adds only a minimal scaffold.
2. **Worker-stack mismatch.** The handoff chooses FastAPI + ARQ, while the Drive Compose draft mentions BullMQ and sets `NODE_ENV`. Choose ARQ and make the worker image/command/env consistent, or record a deliberate change.
3. **Worker egress.** In the Drive Compose draft, the worker is attached only to a network marked `internal: true`. That can block outbound FCM/MSG91/R2 calls. Keep DB/Redis private and give the worker a non-published egress network.
4. **Redis eviction.** The draft uses `allkeys-lru` even though Redis is also a queue/broker. That may evict queued work under memory pressure. Use a queue-safe policy (for example `noeviction` with monitoring) or isolate cache from the job queue.
5. **Schema is unproven on a real DB.** The handoff says the SQL was grammar-parsed but not executed. The `gps_ping` table is commented out while `stale_trips()` refers to it. Test with a real Postgres 16 + PostGIS instance and fix before migration.
6. **Offer function semantics need review.** `accept_offer()` writes `DRIVER_ACCEPTED` but returns `CONFIRMED`. Confirm whether that return value is a sentinel or a state bug, then add an integration test.
7. **Compose sizing must be measured.** The plan is 2 vCPU / 8 GB. Do not blindly copy settings for a different size; set explicit per-service memory limits, keep DB connections modest, and monitor memory/disk before increasing load.
8. **Backups must leave the VM.** A local `./backups` mount or provider snapshot is not a tested offsite DB backup. Upload encrypted backups to separate object storage and run restore drills.

## Resolution rule

Do not erase an issue silently. Either fix it and link the PR/test here, or record why it is not applicable and who accepted the risk.
