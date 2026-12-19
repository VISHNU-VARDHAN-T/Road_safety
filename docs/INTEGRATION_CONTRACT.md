# ResQCorridor Unified Integration Contract

This contract describes the implementation in this unified archive. It deliberately reflects the uploaded source code rather than the earlier proposed Spring Boot/STOMP design.

## Actual service ownership

- **Main application:** `backend/` — FastAPI, SQLAlchemy, Alembic, PostgreSQL/PostGIS, JWT authentication, dispatch workflow, audit events and native WebSockets.
- **Routing microservice:** `routing-service/` — FastAPI, OSRM route calculation, route geometry processing, police checkpoint matching and route-deviation measurement.
- **Web application:** `frontend/` — one React/Vite application with dispatcher, ambulance and police role-based screens.
- **Reverse proxy:** Nginx in the frontend container. Only the `web` container publishes a host port.

The provided ZIPs do **not** contain a Java project, `pom.xml`, Spring Boot source, or a Spring STOMP broker. The original `SPRING_BOOT_INTEGRATION_CONTRACT.md` is preserved under `docs/SPRING_BOOT_INTEGRATION_CONTRACT.original.md` as a proposed design, not as an implemented server contract. The M4 STOMP frontend is retained under `reference/member-4-stomp-frontend/` for traceability; it is not deployed because its STOMP protocol and endpoint assumptions do not match the actual backend.

## Main backend REST API

All paths below are prefixed by `/api/v1` and require a bearer JWT unless stated otherwise.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/auth/login` | Obtain JWT and role profile |
| GET | `/auth/me` | Current authenticated profile |
| GET/POST | `/incidents` | List/create incidents |
| GET | `/incidents/{incidentId}` | Incident details |
| PATCH | `/incidents/{incidentId}/status` | Update incident status |
| POST | `/incidents/{incidentId}/ambulance-recommendations` | Recommend available ambulances |
| POST | `/incidents/{incidentId}/assign-ambulance` | Confirm ambulance assignment |
| POST | `/incidents/{incidentId}/hospital-recommendations` | Recommend hospitals |
| POST | `/incidents/{incidentId}/assign-hospital` | Confirm hospital destination |
| GET | `/ambulances` | List ambulance units |
| GET | `/ambulances/{ambulanceId}` | Get ambulance details |
| POST | `/ambulances/{ambulanceId}/location` | Persist location, check deviation and publish updates |
| PATCH | `/ambulances/{ambulanceId}/status` | Update response stage |
| GET | `/ambulances/{ambulanceId}/assignments/active` | M4-compatible active-assignment alias |
| PATCH | `/ambulances/{ambulanceId}/assignments/{assignmentId}/status` | M4-compatible response-stage alias |
| GET | `/hospitals` | List hospital demonstration records |
| GET | `/dispatches` | List dispatches |
| GET | `/dispatches/{dispatchId}` | Dispatch details |
| POST | `/dispatches/{dispatchId}/route` | Calculate the relevant route phase |
| GET | `/police/checkpoints` | List demonstration checkpoint data |
| GET | `/police/notifications` | List active-route police notifications |
| POST | `/police/notifications/{notificationId}/acknowledge` | Acknowledge a police notification |
| PATCH | `/police/notifications/{notificationId}/status` | Update clearance state |
| GET | `/police/{officerId}/alerts` | M4-compatible police-alert alias |
| PATCH | `/police/alerts/{alertId}/status` | M4-compatible police-status alias |
| GET | `/metrics` | Dashboard metrics |

## Main backend native WebSocket contract

The application uses **native WebSockets**, not STOMP. Clients connect with the logged-in JWT as a `token` query parameter. Nginx proxies the path without changing it.

| WebSocket path | Authorised client |
|---|---|
| `/api/v1/ws/dispatcher?token=...` | Dispatcher role |
| `/api/v1/ws/ambulance/{ambulanceId}?token=...` | That ambulance's user or dispatcher |
| `/api/v1/ws/police/{officerId}?token=...` | That officer's user or dispatcher |

Events are JSON envelopes:

```json
{
  "event": "ambulance_location_updated",
  "timestamp": "2026-12-16T10:00:00+00:00",
  "data": {}
}
```

Relevant event names include `ambulance_location_updated`, `route_rerouted`, `police_notified`, `police_acknowledged`, `police_status_updated`, `route_generated`, `hospital_route_generated`, and `incident_completed`.

The server authorises the role/resource pair on connection. Do not trust identity or role values supplied in event payloads. The current in-memory WebSocket manager is intended for the single backend process used by the hackathon demonstration; horizontal scaling requires a shared pub/sub layer such as Redis.

## Routing microservice API

The routing service is internal to the Compose network and is not published to the Internet.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/v1/routes/calculate` | Calculate OSRM route |
| POST | `/api/v1/routes/match-police` | Match checkpoints to supplied route geometry |
| POST | `/api/v1/routes/plan` | Calculate route and ordered checkpoint matches |
| POST | `/api/v1/routes/reroute` | Plan a route from the latest position |
| POST | `/api/v1/routes/check-deviation` | Measure off-route distance and route progress |
| POST | `/api/v1/eta/simulate` | Optional delay scenario simulation |

The main backend calls `/api/v1/routes/plan` when generating a route and `/api/v1/routes/check-deviation` for active ambulance location updates. The main backend persists routes, performs the reroute cooldown check, creates/updates route-linked police notifications, and fans events out to connected clients. The routing microservice does not own authentication, incident records, dispatch records, or notification persistence.

### Coordinate convention

- Named GPS fields are `latitude` and `longitude`.
- OSRM / GeoJSON route coordinates are `[longitude, latitude]`.
- Main backend stored route arrays and Leaflet positions are `[latitude, longitude]`.
- Conversion is explicit in `backend/app/services/routing_client.py`.

## GPS and automatic rerouting

1. The ambulance UI obtains browser GPS only after the user explicitly starts sharing and while an active assignment exists.
2. It posts a location every few seconds to `/ambulances/{ambulanceId}/location`.
3. The backend updates the ambulance's last known location and measures distance to the active route through the routing service (or local projection fallback).
4. If distance exceeds the configured threshold, GPS accuracy is sufficiently reliable, and the cooldown has elapsed, the backend calculates a replacement route from the new point.
5. It updates route-linked checkpoint notifications and publishes `route_rerouted`, `ambulance_location_updated`, and relevant police alert events.
6. Previous route notifications remain linked to inactive routes and are excluded from the current active-alert view.

The deviation threshold and cooldown are configurable. They are demonstration heuristics and should be tuned using real local test runs before any operational use.
