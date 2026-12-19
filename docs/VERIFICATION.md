# Verification checklist and recorded status

This record separates source-level checks performed during packaging from tests that require a complete runtime environment. It must not be read as a production-readiness certification.

## Checks performed for this package

| Check | Result | Notes |
|---|---|---|
| Python syntax compilation | PASS | `python -m compileall -q backend routing-service` completed. |
| Frontend JS/JSX syntax parsing | PASS | TypeScript parser syntax pass completed for all 18 `.js` / `.jsx` source files under `frontend/src`. This is a syntax check, not a Vite production build. |
| Docker Compose YAML structure | PASS | PyYAML parsed `docker-compose.yml`; required `db`, `routing-service`, `backend`, and `web` services were present. |
| Shell script syntax | PASS | `bash -n` completed for all `.sh` files in the repository. |
| Routing-service automated tests | PASS | `routing-service`: 7 tests passed. |
| Backend automated tests | BLOCKED | `backend`: pytest collection stopped because this environment does not have the `bcrypt` dependency installed. Install `backend/requirements.txt` and rerun on the demo machine. |
| Vite production build | NOT RUN | `npm ci --offline` could not complete because the local npm cache lacks a locked package (`yallist`). Run `npm ci && npm run build` where registry access is available. |
| Docker Compose startup | NOT RUN | Docker CLI/Engine is unavailable in the packaging environment. Run the compose health checks on the team's computer. |
| Google Maps live load | NOT RUN | No team-owned Maps JavaScript API key was supplied. The provider is integrated behind `VITE_GOOGLE_MAPS_API_KEY`; blank key deliberately uses Leaflet/OpenStreetMap. |
| Physical mobile GPS | NOT RUN | Requires an actual phone/browser permission test over HTTPS. Browser GPS code exists; simulation must be labelled separately. |
| Final archive integrity | PASS | Both final ZIPs passed `ZipFile.testzip()` with no corrupt entries; expected package contents and `.env.example` were verified. |

## Mandatory local verification commands

From the project root:

```bash
python -m compileall -q backend routing-service

cd backend
pip install -r requirements.txt
pytest -q
cd ..

cd routing-service
pip install -r requirements.txt
pytest -q
cd ..

cd frontend
npm ci
npm run build
cd ..

docker compose config -q
find . -name '*.sh' -type f -print0 | xargs -0 -r -n1 bash -n

docker compose up --build -d
docker compose ps
curl -fsS http://localhost:8080/api/v1/health
```

On Windows, use `docker compose config -q`, `docker compose ps`, and PowerShell `Invoke-RestMethod http://localhost:8080/api/v1/health`. Check all service containers are healthy/running and inspect logs if one restarts.

## Police access assertions

- The only seeded active police demo accounts are `police_naidu` (OFF-042 / TP-042) and `police_prasad` (OFF-018 / TP-018).
- Legacy accounts `police_teja`, `police_varma`, `police_babu`, and `police_devi` are disabled during startup reconciliation if present in an older database.
- Checkpoints without an active linked police account are off duty and cannot generate actionable notifications.
- Police notification endpoints are restricted to active police accounts; a police user sees only their own alerts.
- A police user attempting to acknowledge or update another officer's notification must receive HTTP 403.

## Google Maps and GPS assertions

- Without `VITE_GOOGLE_MAPS_API_KEY`, the frontend uses Leaflet/OpenStreetMap.
- With a valid restricted key, Google Maps JavaScript API should display incidents, ambulances, hospitals, police checkpoints, routes, and selected map locations.
- Invalid key/referrer/billing errors should fall back to Leaflet/OpenStreetMap.
- On HTTPS or `localhost`, an ambulance user with an active assignment can use **Start live GPS** after granting browser location permission.
- Confirm actual phone coordinates appear in the ambulance and dispatcher views. The route simulation is synthetic and is not a real GPS track.

## Safety and operational boundaries

Passing these checks does not establish live 108/112 integration, a police radio connection, live hospital capacity, live traffic prediction, automatic signal control, guaranteed green corridors, or certification of browser GPS. Use illustrative demo data only until the required agency approvals and field validations exist.
