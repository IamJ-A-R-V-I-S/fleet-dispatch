# Fleet Dispatch API — Manual Testing Guide

- **Local base URL:** `http://127.0.0.1:8080` *(Swagger: `/docs`, OpenAPI JSON: `/openapi.json`)*
- **Prod base URL:** `https://api.sradical.tech` *(Swagger: `/docs`, OpenAPI JSON: `/openapi.json`)*
- **Auth header (protected routes):** `Authorization: Bearer <access_token>`
- **Optional idempotency header (mutating dispatch routes):** `Idempotency-Key: <8-128 char unique key>`

> **Prod note:** `APP_ENV=production` returns `debug_code: null` on `/v1/auth/request-otp`. Use **Phone + Password** (`/v1/auth/signup` + `/v1/auth/login`) for testing on prod without SMS.

---

## 1. Health & Readiness

### `GET /healthz` *(public)*
Liveness check.
- Expected `200`: `{"status":"ok","service":"fleet-dispatch-api"}`

### `GET /readyz` *(public)*
Checks Postgres and Redis connectivity.
- Expected `200`: `{"status":"ready","checks":{"database":"ok","redis":"ok"}}`

---

## 2. Auth (`/v1/auth`)

### `POST /v1/auth/signup` *(public, `201`)*
Create a `shipper` or `driver` account with a password (`admin` self-registration returns `403`).
```json
{
  "phone": "+919876543210",
  "password": "StrongPassword123",
  "role": "shipper",
  "full_name": "Test Shipper"
}
```
Response returns `access_token`, `refresh_token`, `token_type`, `user_id`, `role`.

### `POST /v1/auth/login` *(public, `200`)*
```json
{
  "phone": "+919876543210",
  "password": "StrongPassword123"
}
```

### `POST /v1/auth/request-otp` *(public, `200`)*
```json
{
  "phone": "+919876543211"
}
```
Returns `{"status":"sent","expires_in_seconds":300,"debug_code":"123456"}` in local dev (`null` in prod).

### `POST /v1/auth/verify-otp` *(public, `200`)*
```json
{
  "phone": "+919876543211",
  "code": "123456",
  "role": "driver",
  "full_name": "Test Driver"
}
```

### `POST /v1/auth/refresh` *(public, `200`)*
```json
{
  "refresh_token": "<refresh_token>"
}
```

### `GET /v1/auth/me` *(authenticated, `200`)*
No body. Returns current user profile.

### `POST /v1/auth/fcm-token` *(authenticated, `200`)*
```json
{
  "fcm_token": "sample_fcm_device_token_123456"
}
```

---

## 3. Trucks & Rate Cards *(admin writes)*

### `POST /v1/trucks` *(admin, `201`, supports `Idempotency-Key`)*
```json
{
  "registration_number": "WB01AB1234",
  "vehicle_type": "32ft_container",
  "capacity_tons": 15.0,
  "owner_id": null,
  "assigned_driver_id": "<driver_user_id>"
}
```

### `GET /v1/trucks?vehicle_type=32ft_container` *(authenticated, `200`)*
No body (`vehicle_type` query param optional).

### `POST /v1/rate-cards` *(admin, `201`, supports `Idempotency-Key`)*
```json
{
  "version": "v1",
  "vehicle_type": "32ft_container",
  "base_fare_inr": 2500.00,
  "per_km_inr": 42.50,
  "loading_charge_inr": 800.00,
  "effective_from": "2026-12-22T00:00:00Z"
}
```

### `GET /v1/rate-cards` *(authenticated, `200`)*
No body.

---

## 4. Loads

### `POST /v1/loads` *(shipper or admin, `201`, supports `Idempotency-Key`)*
```json
{
  "pickup_address": "Kolkata Hub",
  "pickup_lat": 22.5726,
  "pickup_lng": 88.3639,
  "drop_address": "Durgapur Plant",
  "drop_lat": 23.5204,
  "drop_lng": 87.3119,
  "distance_km": 170.0,
  "vehicle_type": "32ft_container",
  "cargo_description": "Steel coils",
  "weight_tons": 12.5,
  "scheduled_pickup_at": "2026-12-25T10:00:00Z"
}
```

### `GET /v1/loads` *(authenticated, `200`)*
No body. Shippers see own loads; drivers see `open`/`offered`; admins see all.

---

## 5. Offers *(server-side quote snapshot)*

### `POST /v1/offers` *(shipper or admin, `201`, supports `Idempotency-Key`)*
Price is calculated server-side from the active `RateCard` for `load.vehicle_type`.
```json
{
  "load_id": "<load_id>",
  "truck_id": "<truck_id>",
  "driver_id": "<driver_user_id>",
  "ttl_seconds": 300
}
```

### `POST /v1/offers/{offer_id}/accept` *(driver, `200`, supports `Idempotency-Key`)*
No body. Atomically accepts offer, supersedes sibling pending offers on the load, marks load `booked`, and creates a `Trip` (`trip_status: confirmed`, `settlement_status: unpaid`). Returns `409` on expired offer or concurrent race.

### `POST /v1/offers/{offer_id}/decline` *(driver, `200`)*
No body. Marks pending offer `declined`.

---

## 6. Trips *(separate trip & settlement statuses)*

### `GET /v1/trips` *(authenticated, `200`)*
No body. Scoped by role (shipper own / driver own / admin all).

### `GET /v1/trips/{trip_id}` *(participant or admin, `200`)*
No body.

### `PATCH /v1/trips/{trip_id}/status` *(driver/admin; shipper may only cancel pre-transit)*
Allowed transitions:
- `confirmed` → `pickup_arrived` | `cancelled`
- `pickup_arrived` → `in_transit` | `cancelled`
- `in_transit` → `delivered`
- `delivered` → `completed`
```json
{
  "trip_status": "pickup_arrived"
}
```

### `PATCH /v1/trips/{trip_id}/settlement` *(admin only, `200`)*
Values: `unpaid` | `partial` | `paid` | `disputed`. Does **not** alter `trip_status`.
```json
{
  "settlement_status": "paid"
}
```

---

## 7. Tracking & Live Feed

### `POST /v1/trips/{trip_id}/pings` *(assigned driver or admin, `200`)*
Batch of `1–200` pings, deduplicated by `client_uuid`.
```json
{
  "pings": [
    {
      "client_uuid": "11111111-1111-4111-8111-111111111111",
      "lat": 22.5726,
      "lng": 88.3639,
      "speed_kmh": 48.5,
      "accuracy_m": 6.2,
      "is_mocked": false,
      "recorded_at": "2026-12-22T12:00:00Z"
    }
  ]
}
```
Response: `{"accepted":1,"duplicates":0}`

### `GET /v1/trips/{trip_id}/pings?limit=100` *(participant or admin, `200`)*
No body.

### `GET /v1/feeds/stream?interval_seconds=15&max_events=1` *(authenticated, `200`)*
Server-Sent Events stream (`text/event-stream`). Omit `max_events` for a live continuous stream; pass `max_events=1` for a quick Postman test.
