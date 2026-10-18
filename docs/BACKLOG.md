# Initial backlog snapshot (from Drive Taiga CSV)

This is the 24-story starting backlog captured from the user's Drive package. Status in the source CSV was `New`. Keep the original estimator and Taiga import file linked from `START_HERE.md`; when scope changes, update the estimator and CSV together.

| ID | Phase | Story |
|---|---|---|
| P0-1 | Foundation | Repo, CI, signed builds, crash reporting |
| P0-2 | Foundation | App shell, role-based routing, initial locales |
| P0-3 | Foundation | OTP login, token refresh, secure storage, FCM token registration |
| P0-4 | Foundation | OpenAPI-generated Dart client and offline outbox |
| P0-5 | Foundation | Play Console/D-U-N-S/location form/foreground-service declarations |
| P1-1 | Booking | Requirement feed and filters |
| P1-2 | Booking | Post-load form, route/cargo/date validation |
| P1-3 | Booking | Available-truck feed with transparent quote |
| P1-4 | Booking | Driver offer inbox, countdown, accept/decline/conflict state |
| P1-5 | Booking | Push handling, notification payloads and accept experience |
| P1-6 | Booking | Trip detail, state timeline and pre-pickup cancellation |
| P1-7 | Booking | POD capture/compression/upload |
| P1-8 | Booking | Invoice PDF view and WhatsApp/email sharing |
| P1-9 | Booking | Driver/truck/device QR onboarding and battery guidance |
| P15-1 | Reliability | Driver foreground location service |
| P15-2 | Reliability | Batched ping outbox, retry/backoff, mock-location guard |
| P15-3 | Reliability | OEM battery-kill/device test matrix |
| P2-1 | Tracking | Shipper live map with simplified polyline and ETA via SSE |
| P2-2 | Tracking | Driver trip HUD and geofence milestone |
| P2-3 | Tracking | Dispute view and location-trace export |
| P3-1 | Money | Payment link/checkout status and retry |
| P3-2 | Money | Offline payment, partial-paid and disputed states |
| P3-3 | Money | Ledger, aging and shipper credit limit |
| P3-4 | Money | Driver earnings and fuel-advance ledger |

The source estimator reports 24 stories. Verify story IDs/points remain aligned before importing changes to Taiga.
