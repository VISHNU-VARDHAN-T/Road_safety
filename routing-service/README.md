# Member 3 — Routing & Geospatial Service

Python FastAPI microservice for ResQCorridor. It calculates road routes through OSRM, matches assigned on-duty police checkpoints to route geometry using Shapely, and offers optional ETA delay scenarios with NumPy.

## Responsibilities implemented

- OSRM road-route calculation (distance, duration, GeoJSON geometry, steps).
- Police checkpoint matching against the complete route geometry.
- Ordered checkpoint output by distance along the route.
- ETA multiplier for controlled demo scenarios and optional Monte Carlo-style delay samples.
- Route recalculation endpoint for the latest ambulance origin.

## Run locally

```bash
cd member-3-routing-service
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8001
```

Open `http://localhost:8001/docs` for interactive API documentation.

## Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/v1/routes/calculate` | Calculate OSRM route |
| POST | `/api/v1/routes/match-police` | Match police checkpoints to an existing route |
| POST | `/api/v1/routes/plan` | Calculate route and match checkpoints in one call |
| POST | `/api/v1/routes/reroute` | Recalculate from latest ambulance position |
| POST | `/api/v1/eta/simulate` | Optional delay-scenario ETA distribution |

## Example route plan request

```json
{
  "origin": {"longitude": 80.638, "latitude": 16.519},
  "destination": {"longitude": 80.648, "latitude": 16.5062},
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

Coordinates supplied to OSRM are named `longitude` and `latitude`. Route geometry follows GeoJSON order `[longitude, latitude]`. Leaflet uses `[latitude, longitude]`, so the frontend must reverse the pair when drawing route positions.

## Matching behaviour

The service does **not** notify every police unit within a fixed radius of the ambulance. It uses route geometry to identify relevant on-duty and assigned checkpoints along the confirmed route, then orders them by progress along that route. The corridor width is configurable through `POLICE_ROUTE_CORRIDOR_METERS` or the request field. Validate that tolerance against your checkpoint data and local road network.

## Important routing limitation

The standard public OSRM demo server uses OpenStreetMap road-network data and provides route/distance/duration estimates. It does not provide live traffic-aware routing. `traffic_multiplier` and ETA simulation are illustrative demo controls, not real traffic measurements. For sustained use, host OSRM or select an approved routing provider and review its usage terms.

## Run tests

```bash
pytest -q
```

## Integration boundary

Spring Boot remains the main backend and source of truth. It should call this service server-to-server, persist route/incident state, and publish relevant notifications to the frontend over Spring WebSocket. This Python service should not own user authentication, dispatch assignment, or police notification delivery.
