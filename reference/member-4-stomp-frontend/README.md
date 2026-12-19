# Member 4 — Ambulance & Police Interfaces / Real-Time Client

This React + Vite application provides the ambulance and traffic-police role interfaces for ResQCorridor. It builds on the shared frontend starter and adds a Spring Boot STOMP/WebSocket client, device GPS sharing, demo GPS playback, and acknowledgement/status actions.

## What is included

- Ambulance response screen with incident, assignment status, stage updates, and GPS telemetry.
- Police coordination screen with route alerts and acknowledgement → clearing → cleared actions.
- STOMP client using `@stomp/stompjs` for Spring Boot's `/ws` endpoint.
- Browser geolocation for live mode (requires user permission and HTTPS or localhost).
- Deterministic demo location playback along sample route coordinates.
- API adapter for the expected Spring Boot REST endpoints.
- Demo mode so the interfaces can be demonstrated before Member 2 finishes backend integration.

The shared Dispatcher interface remains in the project so the team can run all three roles from one frontend. Member 4's primary ownership is `AmbulancePage.jsx`, `PolicePage.jsx`, `gps.js`, `realtime.js`, and `member4Api.js`.

## Run locally

```bash
cd member-4-realtime-frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173`.

Routes:

- `http://localhost:5173/dispatcher`
- `http://localhost:5173/ambulance`
- `http://localhost:5173/police`

Build check:

```bash
npm run build
```

## Demo mode and live mode

Default `.env.example` sets:

```env
VITE_DEMO_MODE=true
```

In demo mode, actions update the local UI and the ambulance's demo GPS follows the sample route every three seconds. No backend is required.

When Member 2 has implemented the REST endpoints and STOMP broker, set:

```env
VITE_DEMO_MODE=false
VITE_API_BASE_URL=http://localhost:8080/api/v1
VITE_WS_URL=ws://localhost:8080/ws
```

Restart the Vite development server after changing `.env`.

Live mode uses the authenticated browser's geolocation permission. Deploy over HTTPS (localhost is allowed for development). Do not use the simulator as real ambulance telemetry.

## WebSocket contract expected from Spring Boot

Endpoint: `ws://localhost:8080/ws` (STOMP over native WebSocket).

Subscriptions used by the frontend:

- `/topic/ambulances/{ambulanceId}/assignment`
- `/topic/ambulances/{ambulanceId}/location`
- `/topic/ambulances/{ambulanceId}/status`
- `/topic/police/{officerId}/alerts`
- `/topic/police/{officerId}/status`

Application destinations published by the frontend:

- `/app/ambulances/{ambulanceId}/location`
- `/app/ambulances/{ambulanceId}/status`
- `/app/police/{officerId}/alerts/{alertId}/status`

The frontend sends JSON objects. Member 2 should validate the authenticated user against the ambulance/officer identity rather than trusting IDs supplied by the browser. The server should persist state and broadcast accepted changes to the relevant topics.

## REST contract expected from Spring Boot

Base URL: `http://localhost:8080/api/v1`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/ambulances/{ambulanceId}/assignments/active` | Load current assignment |
| POST | `/ambulances/{ambulanceId}/location` | Fallback location update if STOMP is unavailable |
| PATCH | `/ambulances/{ambulanceId}/assignments/{assignmentId}/status` | Fallback response-stage update |
| GET | `/police/{officerId}/alerts` | Load officer's active alerts |
| PATCH | `/police/alerts/{alertId}/status` | Fallback police alert status update |

Example ambulance location body:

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

Expected status values:

- Ambulance: `ASSIGNED`, `EN_ROUTE_TO_SCENE`, `ARRIVED_AT_SCENE`, `PATIENT_ONBOARD`, `EN_ROUTE_TO_HOSPITAL`, `ARRIVED_AT_HOSPITAL`.
- Police alert: `PENDING`, `ACKNOWLEDGED`, `CLEARING`, `CLEARED`, `UNABLE_TO_CLEAR`.

Adapt the adapter and this contract if the team agrees on different paths or payloads. Keep one agreed contract in `docs/api-contract.md` at repository level.

## Files owned by Member 4

```text
src/pages/AmbulancePage.jsx
src/pages/PolicePage.jsx
src/lib/gps.js
src/lib/realtime.js
src/lib/member4Api.js
src/styles.css
```

## Integration checklist

- [ ] Confirm the REST paths and JSON schemas with Member 2.
- [ ] Configure Spring STOMP endpoint `/ws`, application prefix `/app`, and broker prefix `/topic`.
- [ ] Enforce JWT authentication and role/identity authorisation on both REST and STOMP messages.
- [ ] Confirm CORS/origin settings for the frontend.
- [ ] Test GPS permission on a real phone over HTTPS or localhost.
- [ ] Test police acknowledgements from two separate browser sessions.
- [ ] Verify that a route change updates only relevant officers and does not duplicate active alerts.
- [ ] Switch off demo mode only after backend endpoints are available.

## Safety and privacy

Location sharing should be started only for an authorised active response and stopped when the session ends. The prototype must not be presented as connected to live 108/112 or real ambulance dispatch. Police status is an acknowledgement/coordination record; actual traffic control remains with authorised personnel.
