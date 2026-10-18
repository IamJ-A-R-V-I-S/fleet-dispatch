# First-release architecture

```text
Flutter shipper flavour ─┐
                         ├── HTTPS ── Cloudflare ── Caddy ── FastAPI API
Flutter driver flavour ──┘                                  │
                                                            ├── Postgres 16 + PostGIS
                                                            ├── Redis 7 (ARQ queue)
                                                            └── Object storage (PODs)

FastAPI/ARQ worker ── outbound HTTPS ── FCM / SMS provider / object storage
```

## Deployment shape

- One VPS for the first pilot; it is a single failure domain.
- Caddy is the only public application container. It forwards to the API over a private Docker network and issues/renews TLS certificates.
- Postgres and Redis have no host-published ports and live on a Docker `internal` data network.
- The API and worker need outbound HTTPS to reach FCM, SMS, object-storage, and monitoring APIs. The worker must therefore have a non-published egress network in addition to the private data network.
- Use a separate offsite bucket/location for encrypted DB backups. A local backup volume or VPS snapshot alone is not sufficient.

## Data ownership

- Postgres is authoritative for users, trucks, trips, offers, pricing snapshots, settlement, and audit events.
- Redis carries short-lived jobs/coordination only. Do not rely on Redis as the durable record of a trip or payment.
- POD images and large invoice files go to object storage using short-lived signed URLs.
- Location pings are batched, deduplicated by client-generated UUID, retained only as long as needed, and access-controlled.

## Scaling boundaries

The project estimate is about 40 trucks and 1.3 GPS writes/second at 30-second intervals. Start with plain Postgres and monthly partitioning/retention only when needed. Do not add Kafka, Kubernetes, microservices, or TimescaleDB without a measured bottleneck. Self-hosted India-wide OSRM can compete with Postgres for memory; keep it off the initial 8 GB VPS or upgrade/separate it before enabling.
