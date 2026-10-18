# Roadmap and gates

This is a sequencing guide, not a promise that work is complete. Keep the 24-story Taiga CSV and `artefacts/estimate.py` from the source Drive package in sync when importing the backlog.

## P0 — Foundation

- Private GitHub repository, CI, signed Android build setup, error reporting.
- FastAPI service shell, configuration, OpenAPI contract, DB migrations, health/readiness checks.
- Execute and review the initial schema on Postgres 16 + PostGIS.
- Login/role model, generated Dart API client, idempotency foundation.
- Exit gate: login → list → detail works against real API on two physical devices; CI builds; race guards are integration-tested.

## P1 — Booking

- Shipper posts requirement; driver sees an offer with expiry and transparent quote; driver accepts; shipper confirms; manual dispatch override exists.
- Trip timeline, cancellation before pickup, POD upload to object storage, invoice PDF, offline settlement entry.
- Exit gate: 10 real shippers book real loads with no automation failure; concurrent accept test yields one winner; idempotency replay creates one effect.

## P1.5 — Reliability (not optional before relying on tracking)

- Driver foreground location service, batched/outbox uploads, retry and mock-location checks.
- OEM battery-whitelist onboarding and device test matrix.
- Exit gate: 72-hour test on a low-end OEM phone, screen off, with the agreed maximum ping gap; alert when an in-transit trip goes stale.

## P2 — Tracking

- Shipper sees simplified route and ETA; geofence arrival; location trace/dispute export.
- Use quota-controlled/cached geocoding; consider separate OSRM capacity or a paid routing API with budgets.

## P3 — Money

- Payment links/webhooks, offline and partial payment, disputes, credit limit/aging report, ledger.
- Verify all provider payment state server-side; never treat a client callback as settlement proof.
