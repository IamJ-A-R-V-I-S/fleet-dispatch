# Hostinger KVM 2 — low-cost deployment runbook (draft)

**Target from the user's screenshot:** 2 vCPU, 8 GB RAM, 100 GB NVMe, 8 TB bandwidth. Introductory price shown is ₹799/month; renewal shown is ₹1,199/month for two years. Verify checkout price, term, region, IPv4, and backup inclusions before paying.

This is a reasonable first server for a 40-truck pilot if photos/backups are off-host. It is one machine, not HA. Do not run all-India OSRM on it alongside Postgres without measuring memory; separate routing or upgrade when Phase 2 needs it.

## 1. Provision the VM

1. Select **Ubuntu Server 24.04 LTS (x86_64)** unless the provider gives a specific supported image recommendation.
2. Pick the closest available region and confirm you receive a public IPv4 address. Use an SSH public key at creation time.
3. Enable provider snapshots/weekly backups if included, but still create independent database backups.
4. Record the server IP, region, OS image, renewal date/price, and who owns the account in the private operations record.

## 2. Harden the host before deploying app containers

- Create a named non-root sudo user and test a second SSH session using the key before disabling root/password login.
- Apply OS updates; enable unattended security updates.
- Configure both provider firewall and UFW. Inbound: SSH (preferably restricted to an admin IP/Tailscale), TCP 80 and 443. Do **not** open 5432, 6379, 8080, Docker 2375, or database admin ports.
- Consider 2 GB swap with `vm.swappiness=1` as a short-lived crash buffer only; it is not extra usable RAM.
- Keep system time in UTC; store timestamps as `timestamptz` and display in Asia/Kolkata in the app.
- Install Docker Engine and the Compose v2 plugin from Docker's official Ubuntu instructions. Do not expose the Docker daemon remotely.

Useful first update commands (run after SSH access is confirmed):

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y ca-certificates curl ufw unattended-upgrades
```

Do not enable a restrictive firewall until the SSH allow rule is in place, or you can lock yourself out.

## 3. DNS, HTTPS, and ingress

1. Register/use a domain and manage DNS in Cloudflare's free DNS tier.
2. Create `api.<domain>` and (later) `admin.<domain>` A records to the VPS IPv4. Add AAAA only after IPv6 firewall/routing is tested.
3. Use Caddy on the host-facing edge; it obtains/renews certificates. Use Cloudflare SSL/TLS **Full (strict)** and test renewal after turning on proxying.
4. Publish only 80/443 from Caddy. API, worker, Postgres and Redis have no host-published ports.
5. Protect the admin panel with strong login and preferably Cloudflare Access or a VPN. Restrict CORS to known app/web origins.
6. The feed uses SSE: configure Caddy to flush the stream (`flush_interval -1`) and send periodic heartbeats so idle proxies do not time out.

## 4. Compose services and resource plan

Start with one Compose deployment containing Caddy, API, ARQ worker, Postgres/PostGIS, and Redis. Add the admin web app when it exists. Keep TimescaleDB, Kafka, Kubernetes, and self-hosted OSRM out of the first deployment.

For the 2-vCPU/8-GB plan, use conservative measured limits. A starting point is Postgres `shared_buffers` about 1 GB, `max_connections` around 60, two Uvicorn workers, Redis queue memory around 256 MB with a queue-safe eviction policy, and explicit container memory limits. Load-test and adjust; do not copy a 4-vCPU or OSRM-oriented configuration blindly.

Recommended Docker networks:

- `edge`: Caddy and API; no app port published directly.
- `data` (`internal: true`): API, worker, Postgres and Redis; DB/Redis only.
- `egress`: worker (and any service that needs outbound integrations) to reach FCM, MSG91 and R2; do not publish ports on this network.

Postgres/Redis must not be on an internet-routable host port. Remember: Docker port publishing can bypass assumptions made from UFW alone; do not publish those ports at all.

## 5. Database and migrations

- Use `postgis/postgis:16-3.4` (or a deliberately tested compatible patch tag) for Postgres 16 + PostGIS.
- Persist `/var/lib/postgresql/data` on a named volume. Use strong, unique credentials; the application must not use the bootstrap/superuser role in production.
- Run Alembic migrations as an explicit release step after a backup, not as a hidden API-container boot side effect.
- Test the inherited SQL on a disposable real Postgres 16 + PostGIS instance before using it. A parser check is not an execution test.
- Keep DB connections modest. Set connection pools in the API to match two workers and a `max_connections` budget; add PgBouncer only if measured connection demand warrants it.

## 6. Files, backups, and observability

- Store POD photos/invoices in Cloudflare R2 (or equivalent S3-compatible object storage) using short-lived signed URLs. Never write them to the VPS disk.
- For the first pilot, make encrypted nightly Postgres backups to a separate object-storage bucket/location and retain a rolling window. Add WAL archiving/PITR before the business relies on the service for dispatch/settlement evidence.
- Hostinger snapshots are a second layer, not the only DB backup. Test restoring into a scratch Postgres instance monthly.
- Rotate Docker logs (`json-file`, small max-size and a few files). Monitor external uptime, disk, RAM, Postgres health, backup success, worker backlog, and stale in-transit trips.
- Uptime Kuma on the same VPS is useful for a dashboard, but cannot tell you the VPS itself is down; add an external free-tier probe.

## 7. Deployment workflow

1. Build and test locally with Compose; keep production data out of development.
2. Push code to a private GitHub repo. The starter CI workflow runs lint/tests. Add a separate, reviewed image-publish workflow after choosing a registry and configuring its permissions/secrets.
3. Store secrets only on the VPS or in the CI secret store. Deploy a tagged image over SSH; do not deploy floating `latest` automatically.
4. Take/verify backup, run Alembic, start new containers, check `/healthz`, SSE, notification egress, and logs.
5. Record release commit, migration, rollback plan, and restore status in the runbook.

## 8. Costs to budget separately

VPS renewal, domain registration, paid SMS/OTP (MSG91/Gupshup), map/geocoding API calls, and object storage beyond any free allowance are separate. FCM push, Linux, Docker, Caddy/Let's Encrypt, and Cloudflare DNS can be low-cost/free tiers. Cache geocoding results and set provider quotas/budget alerts to prevent surprise map charges.
