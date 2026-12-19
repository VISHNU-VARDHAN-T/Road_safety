# Member 2 Integration Contract — Spring Boot ↔ Member 3 / Member 4

This document is the proposed interface between the modules. The team should confirm and freeze these paths/payloads before parallel integration. Spring Boot remains the main backend, authentication authority, database owner, dispatch workflow owner, and notification broker.

## Service boundaries

- **Member 2 / Spring Boot:** incidents, ambulance assignments, hospitals, users/roles, persistence, authentication, audit history, WebSocket broker and notification fan-out.
- **Member 3 / Python FastAPI:** OSRM route calculation, route geometry processing, police checkpoint matching, optional ETA scenario simulation. It does not assign ambulances or send notifications.
- **Member 4 / React:** ambulance and police user interfaces, browser GPS collection, REST/STOMP client, and status actions.

## Member 3 Python service

Development URL: `http://localhost:8001`

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Service health |
| POST | `/api/v1/routes/calculate` | Route origin → destination using OSRM |
| POST | `/api/v1/routes/match-police` | Match assigned, on-duty checkpoints against existing route geometry |
| POST | `/api/v1/routes/plan` | Calculate route and return ordered relevant checkpoints |
| POST | `/api/v1/routes/reroute` | Recalculate from ambulance's latest known position |
| POST | `/api/v1/eta/simulate` | Optional delay-scenario distribution |

### Spring Boot → Python example

```http
POST http://routing-service:8001/api/v1/routes/plan
Content-Type: application/json
```

```json
{
  "origin": { "longitude": 80.638, "latitude": 16.519 },
  "destination": { "longitude": 80.648, "latitude": 16.5062 },
  "profile": "driving",
  "include_steps": true,
  "corridor_width_meters": 60,
  "traffic_multiplier": 1.0,
  "checkpoints": [
    {
      "id": "TP-042",
      "officer_name": "Officer P. Naidu",
      "checkpoint_name": "MG Road Checkpoint",
      "longitude": 80.641,
      "latitude": 16.512,
      "on_duty": true,
      "assigned": true
    }
  ]
}
```

The response contains `route.geometry.coordinates` in GeoJSON `[longitude, latitude]` order and `police.checkpoints` ordered by progress along the route. Spring Boot should persist the route/dispatch event and publish notifications only to those relevant officers. Use actual on-duty/assignment data from the database; never populate police targets from arbitrary nearby users.

## Member 4 REST API expected from Spring Boot

Base URL used by the frontend: `http://localhost:8080/api/v1`

| Method | Path | Request / response expectation |
|---|---|---|
| GET | `/ambulances/{ambulanceId}/assignments/active` | Active assignment object or `204`/`404` if none |
| POST | `/ambulances/{ambulanceId}/location` | Accept a location payload; persist and broadcast it |
| PATCH | `/ambulances/{ambulanceId}/assignments/{assignmentId}/status` | Accept `{ "status": "EN_ROUTE_TO_SCENE" }` |
| GET | `/police/{officerId}/alerts` | Return an array or `{ "alerts": [] }` |
| PATCH | `/police/alerts/{alertId}/status` | Accept `{ "status": "ACKNOWLEDGED" }` |

Example active assignment response:

```json
{
  "assignmentId": "ASG-142",
  "incidentId": "RC-2026-0142",
  "incidentType": "Road collision",
  "incidentLocation": "Benz Circle, Vijayawada",
  "etaMinutes": 6,
  "status": "EN_ROUTE_TO_SCENE"
}
```

Example police alert response:

```json
{
  "alerts": [
    {
      "alertId": "ALT-042-001",
      "checkpointName": "Checkpoint 04 · MG Road",
      "officerName": "Officer P. Naidu",
      "ambulanceId": "AP-108-021",
      "routeName": "Route toward Benz Circle",
      "etaLabel": "04 min",
      "status": "PENDING"
    }
  ]
}
```

Location body:

```json
{
  "latitude": 16.5062,
  "longitude": 80.648,
  "accuracyMeters": 8,
  "headingDegrees": 90,
  "speedMetersPerSecond": 8.5,
  "recordedAt": "2026-12-16T09:30:00.000Z",
  "source": "browser-gps"
}
```

## Member 4 STOMP / WebSocket contract

- Native WebSocket/STOMP endpoint: `/ws`
- Application destination prefix: `/app`
- Broker destination prefix: `/topic`

Frontend subscriptions:

- `/topic/ambulances/{ambulanceId}/assignment`
- `/topic/ambulances/{ambulanceId}/location`
- `/topic/ambulances/{ambulanceId}/status`
- `/topic/police/{officerId}/alerts`
- `/topic/police/{officerId}/status`

Frontend application destinations:

- `/app/ambulances/{ambulanceId}/location`
- `/app/ambulances/{ambulanceId}/status`
- `/app/police/{officerId}/alerts/{alertId}/status`

Example status message:

```json
{
  "ambulanceId": "AP-108-021",
  "assignmentId": "ASG-142",
  "status": "PATIENT_ONBOARD",
  "updatedAt": "2026-12-16T09:45:00.000Z"
}
```

Spring Boot should validate that the authenticated principal is authorised for the ambulance/officer ID in the destination, validate status transitions, persist accepted updates, and broadcast the authoritative event. Do not trust browser-supplied role or identity fields.

## Shared status enums

Ambulance:

`ASSIGNED`, `EN_ROUTE_TO_SCENE`, `ARRIVED_AT_SCENE`, `PATIENT_ONBOARD`, `EN_ROUTE_TO_HOSPITAL`, `ARRIVED_AT_HOSPITAL`

Police:

`PENDING`, `ACKNOWLEDGED`, `CLEARING`, `CLEARED`, `UNABLE_TO_CLEAR`

## Coordinate conventions

- APIs and GeoJSON use `[longitude, latitude]` or named `longitude` / `latitude` fields.
- Leaflet map positions use `[latitude, longitude]`.
- Convert explicitly when moving coordinates between Python/GeoJSON and Leaflet.

## Security / privacy requirements

- Require JWT or another approved authentication mechanism for REST and STOMP connections.
- Authorise each ambulance/officer resource against the authenticated principal.
- Use HTTPS/WSS in deployed environments.
- Limit GPS sharing to an authorised active emergency session; stop it when the session ends.
- The Python routing service should be private/server-to-server in deployment, not an unauthenticated public endpoint.
- Do not expose personal/medical details or precise live locations in public logs or GitHub fixtures.
