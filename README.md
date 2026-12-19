# ResQCorridor - Final Hackathon Project

**Intelligent Emergency Dispatch and Coordinated Green Corridor Management**  
**IIT Madras Road Safety Innovation Challenge and Hackathon 2027 - Theme 03: Emergency Care that Saves Crash Victims**

ResQCorridor is a dispatcher-assisted coordination prototype for the period after a road crash has been reported. It connects an emergency dispatcher, ambulance crew, route-matched traffic-police officers, and receiving hospitals through one live operations workspace. It is designed to work **alongside existing 108/112 call services**: it does not replace emergency calling, decide that an emergency call is genuine, control traffic signals, or claim an official integration with government systems.

> **Prototype and data notice:** The supplied Vijayawada incidents, ambulances, checkpoint locations, officer details, and hospital-capacity labels are illustrative demonstration records. Hospital beds and readiness are not connected to live hospital systems. The current system is not connected to live 108/112 dispatch services or police networks. Do not use it to dispatch a real emergency or enter real patient information.

---

## 1. Theme selection, problem statement, and idea

### Selected theme

**Theme 03 - Emergency Care that Saves Crash Victims.** This theme includes emergency alerts, ambulance routing, first-responder tools, trauma-care readiness, and the coordination needed to get crash victims to care.

### Specific problem

After a crash is reported, response quality depends on several groups acting in sequence: a dispatcher must record and triage the incident, an appropriate ambulance must be assigned, a receiving hospital must be selected, and road obstructions along the ambulance's route may need to be cleared. These steps are often handled by separate people and channels. A route may also change between the trip to the crash scene and the onward trip to a hospital, so the relevant police checkpoints can change too.

### Who and where

The solution is intended to support crash victims, ambulance crews, dispatchers, traffic-police personnel, and receiving hospitals. The proof-of-concept uses **illustrative Vijayawada, Andhra Pradesh coordinates** and synthetic operational records. It has not yet been validated in a live city deployment or field trial.

### Proposed solution

1. A citizen continues to call the existing **108 or 112** service. For the demonstration, the dispatcher enters the incident into ResQCorridor.
2. The dispatcher reviews the incident, assigns a suitable ambulance, and confirms a receiving hospital using the available demonstration capability information.
3. The routing service calculates the road route and ETA. Route geometry is checked against mapped police checkpoints rather than using a simple straight-line radius.
4. An actionable alert is created only for an on-duty checkpoint whose officer is linked to an active, registered police login. The alert includes incident/ambulance context, route direction, ETA, and clearance state.
5. The relevant officer signs in, acknowledges the alert, and updates the clearance state. Police accounts can update only their own assigned notifications; the dispatcher can monitor the workflow.
6. Ambulance location can be shared from the device browser using its GPS permission. Updates are sent to the backend and reflected in the operations dashboards through the live API/WebSocket flow. A clearly labelled route simulation is also provided for demonstrations.
7. When the patient is onboard and the ambulance proceeds to a hospital, a separate hospital-bound route is created and police checkpoints are matched again for that route phase. If the route is rerouted, the corridor alerts are refreshed for the new route.

### What is novel in this prototype

The central idea is **route-phase-aware, account-linked emergency corridor coordination**. It combines incident-to-scene and scene-to-hospital route phases with checkpoint matching, officer acknowledgement, ambulance location updates, and route-change handling. Unlike a generic map or traffic dashboard, an actionable police alert is tied to a specific active route and an officer account that is actually enabled in the system. In this demo, only the two explicitly provisioned police accounts are active.

### Intended road-safety outcome and how to evaluate it

The prototype is intended to reduce coordination delay and make the ambulance corridor more visible to the people responsible for clearing it. No reduction in mortality, injury severity, or travel time has yet been measured. A supervised pilot should compare a baseline workflow with the coordinated workflow and record:

- incident entry to ambulance assignment time;
- assignment to ambulance movement / scene arrival time;
- time from alert creation to police acknowledgement;
- time from acknowledgement to clearance update;
- route distance and ETA for the accident and hospital phases;
- number of relevant checkpoints identified, notified, acknowledged, and cleared;
- GPS freshness, missed updates, route-deviation events, and reroute response;
- system availability and failure rates, including poor connectivity and inaccurate GPS fixes.

Results should be reported with the test location, sample size, road and weather conditions, and known failure cases. The supplied records are a demonstration dataset, not empirical evidence of safety impact.

### Evidence from the challenge brief

The IIT Madras Centre of Excellence for Road Safety (CoERS) hackathon page identifies Theme 03 as emergency care after crashes and states that crash severity reached 36.3 deaths per 100 accidents in 2024, compared with 21.6 in 2005. This is challenge-context evidence, not a ResQCorridor performance result. See the official [CoERS Road Safety Hackathon 2027 page](https://coers.iitm.ac.in/road-safety-hackathon-2027/) and the [Unstop event page](https://unstop.com/hackathons/road-safety-innovation-challenge-and-hackathon-2027-iit-madras-1849206).

---

## 2. Technology stack

| Layer | Technology | Purpose |
|---|---|---|
| Dispatcher, ambulance, and police interfaces | React 18, Vite, React Router | Role-specific responsive dashboards |
| Map display | Google Maps JavaScript API (optional, configured by key); Leaflet + OpenStreetMap fallback | Map, markers, route geometry, and location selection |
| Browser location | W3C Geolocation API (`watchPosition`) | Permission-based live device GPS updates |
| Main API | Python 3.12, FastAPI, Pydantic | Authenticated REST API and workflow logic |
| Database | PostgreSQL 16 + PostGIS | Persistent incident, resource, route, and notification data |
| ORM and migrations | SQLAlchemy, GeoAlchemy2, Alembic | Database access, spatial types, schema migrations |
| Geospatial logic | Shapely and PostGIS | Route/checkpoint proximity matching and geometry operations |
| Road routing | OSRM public routing endpoint with a local routing microservice and explicit fallback estimates | Road route, distance, duration, and ETA estimate |
| Live updates | Native WebSockets | Dispatcher/ambulance/police event updates |
| Serving | Docker Compose, Nginx | Reproducible multi-service startup and same-origin REST/WebSocket proxy |
| Optional public demo access | Cloudflare Quick Tunnel or ngrok | Temporary HTTPS access for mobile GPS testing |

### Google Maps and GPS configuration

The frontend supports Google Maps when `VITE_GOOGLE_MAPS_API_KEY` is configured at **frontend build time**. If no key is provided, or Google Maps fails to load, the application continues with the included Leaflet/OpenStreetMap map. The ZIP intentionally contains no API key.

The ambulance interface already implements browser GPS collection through `navigator.geolocation.watchPosition`. When a signed-in ambulance user starts GPS sharing, the browser requests location permission and posts location samples to the backend. The map provider (Google Maps or OpenStreetMap) only changes how the map is rendered; it does not supply the device GPS signal.

To activate Google Maps, create and secure your own Google Maps JavaScript API key by following the instructions in Section 4. Google Maps requires the relevant Google Cloud project setup, API enablement, and billing configuration. The live API key is an external dependency and must be supplied by the team; the package cannot contain or verify a key that has not been provided.

---

## 3. System architecture

```text
Dispatcher browser       Ambulance browser/phone       Police browser
       |                           |                           |
       +---------------------------+---------------------------+
                                   |
                         Nginx / same-origin UI
                                   |
                    React role-based frontend
                 Google Maps (optional) / Leaflet
                                   |
                    REST API + authenticated WS
                                   |
                         FastAPI main backend
                         /        |         \
                        /         |          \
             PostgreSQL +     Routing       WebSocket
                PostGIS       microservice    manager
                                |
                           OSRM route source
```

### Main workflow components

- **Authentication and roles:** JWT-based login with Dispatcher, Ambulance, and Police roles.
- **Incident management:** dispatcher creates and updates a synthetic incident record.
- **Resource recommendation and dispatch:** dispatcher reviews an ambulance recommendation and assigns a unit.
- **Hospital selection:** the prototype uses capability labels and illustrative capacity fields; they are not live availability checks.
- **Routing:** route geometry and estimated duration are generated through the routing microservice / OSRM integration, with a clearly identified fallback estimate if routing is unavailable.
- **Checkpoint matching:** checkpoints are checked against route geometry. Only an on-duty checkpoint linked to an active registered officer account may produce an actionable notification.
- **Police acknowledgement and clearance:** police users can access their own notifications and update those notifications. Dispatcher accounts can oversee the workflow.
- **GPS telemetry:** the ambulance browser posts actual device coordinates when GPS sharing is enabled. The demo can instead move along route coordinates using a separately labelled simulation.
- **Route deviation and rerouting:** backend guards consider the configured distance threshold, GPS confidence, and reroute cooldown before recalculating a route and its alerts.
- **Audit and live events:** key actions are recorded and updates are pushed to connected workspaces.

### Repository folder structure

```text
ResQCorridor_FINAL_Project/
├── README.md                         # This guide
├── .env.example                      # Safe configuration template; no secrets
├── docker-compose.yml                # Database, routing, backend, and web services
├── start_local.bat / start_local.sh  # Local Docker launch
├── start_public.bat / start_public.sh# Tunnel-assisted launch
├── backend/
│   ├── app/                          # FastAPI application, models, APIs, services
│   ├── migrations/                   # Alembic migrations
│   ├── seed_demo_data.py             # Illustrative Vijayawada accounts and records
│   ├── tests/                        # Auth, workflow, routing, WebSocket tests
│   ├── Dockerfile
│   └── requirements.txt
├── routing-service/
│   ├── app/                          # Routing and checkpoint-matching endpoints
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/components/               # Shared map and UI components
│   ├── src/context/                  # Authentication state
│   ├── src/pages/                    # Dispatcher, ambulance, police pages
│   ├── src/lib/                      # REST, WebSocket, demo reference data
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json / package-lock.json
├── docs/                             # Architecture, contracts, audit, verification
├── scripts/                          # Optional individual-service launch scripts
└── reference/                        # Inactive Member 4 STOMP frontend reference
```

The active application uses the FastAPI backend and native authenticated WebSockets. The archived `reference/member-4-stomp-frontend` is retained only as a reference; it is not part of the active runtime path. The supplied source archives did not contain a Java Spring Boot backend or a Maven `pom.xml`, so this final package does not claim to include Spring Boot.

---

## 4. Complete setup and run instructions

### 4.1 Requirements

Install the following on the computer that will run the demo:

- Docker Desktop (Windows/macOS) or Docker Engine + Docker Compose plugin (Linux);
- at least 8 GB RAM recommended for comfortable local use;
- a modern browser (Chrome, Edge, Firefox, or Safari);
- internet access for image tiles / Google Maps, OSRM route requests, and optional Cloudflare tunnel;
- optional: `cloudflared` for a temporary HTTPS link;
- optional: a Google Cloud project with Maps JavaScript API enabled and a restricted API key.

### 4.2 Extract the ZIP

Extract `ResQCorridor_FINAL_Project.zip`. Open a terminal in the extracted project root - the folder containing `docker-compose.yml`.

### 4.3 Configure environment variables

Create `.env` from the template.

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Linux/macOS:**

```bash
cp .env.example .env
```

Open `.env`. At minimum, set a unique `JWT_SECRET_KEY` before exposing the application publicly. Generate one with Python:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Paste the generated value into the `JWT_SECRET_KEY` line. Keep `.env` private and never upload it to GitHub or a public ZIP. The supplied `.env.example` is safe to share and contains no real secret.

### 4.4 Optional Google Maps JavaScript API setup

1. Open the [Google Cloud Console](https://console.cloud.google.com/).
2. Create/select a project and configure billing as required by Google Maps Platform.
3. Enable **Maps JavaScript API** for that project.
4. Create an API key. Apply both restrictions:
   - **Application restriction:** HTTP referrers. Add the exact demo origins you will use, such as `http://localhost:8080/*` and your current HTTPS tunnel hostname.
   - **API restriction:** restrict the key to Maps JavaScript API.
5. Add this line to the project-root `.env`:

```dotenv
VITE_GOOGLE_MAPS_API_KEY=YOUR_RESTRICTED_BROWSER_KEY
```

6. Rebuild the frontend so Vite embeds the configured browser key:

```powershell
# Windows PowerShell, or use the same command in a shell

docker compose up -d --build web
```

7. Refresh the browser. The map header should identify Google Maps. If the key is absent or Google Maps fails, the UI falls back to Leaflet/OpenStreetMap.

**Key safety:** A `VITE_` key is visible to users in the browser bundle. It is not a server secret. Restrict it by HTTP referrer and API; do not use an unrestricted key. If using a new random Cloudflare Quick Tunnel hostname, add that actual hostname to the allowed referrers. A stable named tunnel/domain is more convenient for repeated demos.

For direct Vite development, create `frontend/.env.local` from `frontend/.env.example`, add the same restricted browser key, and run the frontend as described in Section 4.9.

### 4.5 Start the complete application with Docker

**Windows:** double-click `start_local.bat`, or run:

```powershell
docker compose up --build -d
docker compose ps
```

**Linux/macOS:**

```bash
chmod +x start_local.sh start_public.sh scripts/*.sh
./start_local.sh
```

The first build can take several minutes because Docker downloads base images and dependencies.

Open:

- **Application:** `http://localhost:8080`
- **Backend health:** `http://localhost:8080/api/v1/health`
- **API documentation:** `http://localhost:8080/docs`

If you changed `PUBLIC_PORT` in `.env`, replace `8080` with your configured port.

### 4.6 Confirm service health

```powershell
docker compose ps
docker compose logs --tail 100 backend
docker compose logs --tail 100 routing-service
docker compose logs --tail 100 web
```

Wait until the database, routing service, and backend health checks are healthy and the web container is running. The health endpoint should report `status: ok` and `database_connected: true`.

### 4.7 Share a temporary HTTPS link using Cloudflare

Use HTTPS when testing phone GPS from outside the computer. Start Docker first, then open a **second terminal** in the project root:

```powershell
cloudflared tunnel --url http://localhost:8080
```

Or use `start_public.bat` on Windows / `./start_public.sh` on Linux or macOS; those scripts start the Compose stack and then the tunnel when `cloudflared` is installed. Open the `https://...trycloudflare.com` address printed by Cloudflare. Keep the Cloudflare terminal running while the link is in use. A Quick Tunnel hostname is temporary and normally changes after restarting the tunnel. Anyone who has the link can reach the sign-in page; share it only with the team/evaluators and use demo data.

### 4.8 Live browser GPS tracking

1. Start the complete stack and open the app over `localhost` or its HTTPS Cloudflare URL.
2. Sign in as `amb21` for the preloaded active ambulance dispatch.
3. Open the ambulance workspace and select **Start live GPS**.
4. Accept the browser location permission. On a phone, enable location services and choose precise/high-accuracy location if the operating system offers that option.
5. The browser sends device coordinates with the `browser-gps` source to the backend. The backend updates the ambulance position and publishes workspace events; dispatcher and assigned police dashboards refresh from the live API/WebSocket flow.
6. To stop sharing, press **Stop GPS sharing**. GPS sharing is only available while that ambulance has an active dispatch.
7. To demonstrate movement without physically travelling along the Vijayawada sample route, use **Simulate route**. This is synthetic route movement, not real GPS. **Simulate off-route** is a controlled test input for the deviation/rerouting workflow.

GPS reliability depends on the device, browser permission, network connectivity, and foreground/background behaviour. Mobile browsers may throttle a background tab. Never treat a browser location estimate as a certified emergency vehicle tracking device.

### 4.9 Run services individually (developer mode)

Docker Compose is recommended. Individual launch scripts are provided for development and require dependencies to be installed manually:

- `scripts/run_backend.bat` / `scripts/run_backend.sh` - FastAPI backend on port 8000;
- `scripts/run_routing.bat` / `scripts/run_routing.sh` - routing microservice on port 8001;
- `scripts/run_frontend.bat` / `scripts/run_frontend.sh` - Vite on port 5173.

The backend requires an available PostgreSQL/PostGIS database and a correct `DATABASE_URL`. For direct frontend development, use `frontend/.env.local` and set `VITE_DEV_API_TARGET` to the local FastAPI backend.

### 4.10 Preserve or reset the database

The PostgreSQL database is stored in the named Docker volume `resq_pgdata`.

**Stop/restart containers but preserve all incidents, accounts, and records:**

```powershell
docker compose down
docker compose up -d
```

**Rebuild application code but preserve the database:**

```powershell
docker compose up -d --build
```

**Destructively reset the demo database and reseed everything (only when intentionally required):**

```powershell
docker compose down -v
docker compose up -d --build
```

`docker compose down -v` deletes the Postgres volume and all persisted records. Do not use it just to restart the app or apply the police access fix. For the existing database police-account reconciliation, rebuilding the backend is sufficient:

```powershell
docker compose up -d --build backend
docker compose logs -f backend
```

---

## 5. Demo login credentials and seeded personnel

The fresh demo database seeds the following application accounts. **Every seeded login uses the demo password `ResQ@123`.** These are public demonstration credentials, not secure production accounts.

### 5.1 User accounts

| Username | Password | Role | Name / linked resource | Status |
|---|---|---|---|---|
| `dispatcher` | `ResQ@123` | DISPATCHER | Admin Desk (108/112 Coordinator) | Active |
| `amb21` | `ResQ@123` | AMBULANCE | R. Kumar - AP-108-021, ALS Unit 21 | Active; preloaded active dispatch |
| `amb34` | `ResQ@123` | AMBULANCE | S. Reddy - AP-108-034, BLS Unit 34 | Active; available unit |
| `amb16` | `ResQ@123` | AMBULANCE | M. Rao - AP-108-016, ALS Unit 16 | Active; available unit |
| `amb45` | `ResQ@123` | AMBULANCE | K. Srinivas - AP-108-045, ALS Unit 45 | Active; available unit |
| `amb52` | `ResQ@123` | AMBULANCE | V. Naidu - AP-108-052, BLS Unit 52 | Active; available unit |
| `police_naidu` | `ResQ@123` | POLICE | Officer P. Naidu - OFF-042 - TP-042, MG Road | **Active police account** |
| `police_prasad` | `ResQ@123` | POLICE | Officer K. Prasad - OFF-018 - TP-018, Benz Circle | **Active police account** |

The login screen shows representative demo accounts for quick access; the other seeded ambulance accounts can be entered manually.

### 5.2 Other seeded police personnel / checkpoint records

The fresh seed includes six illustrative checkpoint/officer records, but only the two accounts above are enabled for police login and actionable alerts.

| Officer record | Checkpoint | Badge | Login account | Operational status in the demo |
|---|---|---|---|---|
| OFF-042 - P. Naidu | TP-042 - MG Road Corridor | VJA-TP-042 | `police_naidu` | On duty when checkpoint is active; can receive and update own alerts |
| OFF-018 - K. Prasad | TP-018 - Benz Circle Junction | VJA-TP-018 | `police_prasad` | On duty when checkpoint is active; can receive and update own alerts |
| OFF-031 - A. Teja | TP-031 - NTR Circle Corridor | VJA-TP-031 | None | Off duty; no login and no actionable alert |
| OFF-055 - R. Varma | TP-055 - NH-16 Ring Junction | VJA-TP-055 | None | Off duty; no login and no actionable alert |
| OFF-063 - S. Babu | TP-063 - Eluru Road Arterial | VJA-TP-063 | None | Off duty; no login and no actionable alert |
| OFF-071 - M. Devi | TP-071 - Auto Nagar Industrial Road | VJA-TP-071 | None | Off duty; no login and no actionable alert |

On an older database volume created by an earlier version, the legacy user rows for `police_teja`, `police_varma`, `police_babu`, and `police_devi` may remain in the database for audit/history continuity. Startup reconciliation sets those accounts inactive, marks those officers/checkpoints off duty, and removes their stale actionable alerts. The usernames cannot log in. Do not manually reactivate them unless the team intentionally provisions authorised officer accounts and updates the access policy.

### 5.3 Ambulance fleet reference

| Unit ID | Login | Driver | Type | Initial seeded status |
|---|---|---|---|---|
| AP-108-021 | `amb21` | R. Kumar | ALS | En route to accident; preloaded assignment |
| AP-108-034 | `amb34` | S. Reddy | BLS | Available |
| AP-108-016 | `amb16` | M. Rao | ALS | Available |
| AP-108-045 | `amb45` | K. Srinivas | ALS | Available |
| AP-108-052 | `amb52` | V. Naidu | BLS | Available |

### 5.4 Seeded hospitals

Hospital names, capabilities and ICU-bed counts are demonstration placeholders. The fields are not live capacity feeds and must not be presented as verified hospital availability.

| ID | Demonstration hospital | Area | Illustrative capability / bed label |
|---|---|---|---|
| H-01 | Government General Hospital | Gunadala | Trauma Bay, Emergency, ICU, Blood Bank; DEMO: 6 ICU beds |
| H-02 | City Care Medical Centre | NTR Circle | Emergency, ICU, Cardiac Care; DEMO: 4 ICU beds |
| H-03 | Andhra Hospital | Governorpet | Emergency, Surgery, Ortho Trauma; DEMO: 3 ICU beds |
| H-04 | Pinnamaneni Polyclinic Demo Centre | MG Road | Primary Emergency, Stabilization; DEMO: 2 ICU beds |

---

## 6. How to use and test the features end to end

For the clearest demonstration, use separate browser profiles/devices for Dispatcher, Ambulance, and Police. Use synthetic records only.

### A. Dispatcher workflow

1. Sign in as `dispatcher`.
2. Review the preloaded Vijayawada dashboard and active incident `RC-2026-0142`.
3. Open **Incidents** to inspect the active and waiting demonstration incidents, or create a new incident using the map/location picker.
4. Request ambulance recommendations and assign an available unit.
5. Confirm/select a receiving hospital using the sample capability information.
6. Monitor the active route, ETA, ambulance marker, route phase, and corridor alerts.
7. Review police acknowledgement/clearance progress in **Police coordination**.

### B. Ambulance workflow

1. Sign in as `amb21` for the preloaded active dispatch, or use another ambulance account after the dispatcher assigns it.
2. Review the incident, assigned hospital, route, route distance and ETA.
3. For a real device-location test, press **Start live GPS** and grant permission. The browser should send live samples while the page remains active.
4. For a controlled no-travel demo, press **Simulate route** and watch the ambulance marker progress along the route.
5. Use **Simulate off-route** only to demonstrate the deviation check and reroute logic.
6. Advance response stages in order: Assigned -> En route to accident -> Arrived at accident -> Patient onboard -> En route to hospital -> Arrived at hospital -> Completed.
7. Confirm the route changes to the hospital phase after Patient onboard / En route to hospital and that route checkpoint alerts are recalculated.
8. Stop GPS sharing after the demo.

### C. Police workflow

1. Sign in as `police_naidu` or `police_prasad` in a separate browser/device.
2. The officer page should show only notifications assigned to that officer ID and linked to the active route.
3. Acknowledge an alert.
4. Update the status to **Clearing**, then **Cleared**, or **Unable to clear** to represent a realistic status report.
5. Open the dispatcher page in another session and confirm that the status change is reflected.
6. Try signing in with `police_teja`, `police_varma`, `police_babu`, or `police_devi` on an older database. Each must be rejected. These records do not appear as active officers in checkpoint lists and cannot be assigned actionable alerts.

### D. Realtime and access-control checks

- Keep the dispatcher, ambulance, and police pages open simultaneously.
- Confirm the UI reports real-time WebSocket connection status.
- Trigger an ambulance GPS update or a simulated route update and verify that dashboards refresh.
- Confirm a police officer can acknowledge/update only their own alert. A request from the other officer account for that alert should return HTTP 403.
- Confirm a police user cannot create dispatcher incidents or update another ambulance's status.
- Disconnect/reconnect a browser network and verify the WebSocket reconnect status returns to connected when connectivity resumes.

### E. Suggested demo sequence (for a future 2-minute video)

- **0:00-0:20:** Explain the gap: dispatch, ambulance route, police checkpoint clearance and hospital handover are separate coordination steps.
- **0:20-1:30:** Show dispatcher incident/ambulance assignment, ambulance route + live/simulated location, police alert acknowledgement and a route-phase change toward hospital.
- **1:30-2:00:** Show the updated corridor status, the active-officer restriction, the key measurable metrics to evaluate in a pilot, and the current prototype boundary (sample Vijayawada data; no 108/112 connection).

Do not show a demo operation that is not reproducible from the supplied repository. Clearly label simulated GPS and hospital data.

---

## 7. Troubleshooting

| Symptom | Checks / remedy |
|---|---|
| `docker compose` command not found | Install Docker Desktop or Docker Engine + Compose plugin; restart the terminal. |
| Docker daemon is unavailable | Start Docker Desktop / Docker service, then run `docker info`. |
| Backend is restarting or unhealthy | Run `docker compose logs --tail 200 backend`; check database health and Alembic migration errors. |
| PostGIS spatial-index migration error | Ensure this final package's `backend/app/models/types.py` and migration `0001_initial_schema.py` are intact. Rebuild the backend: `docker compose up -d --build backend`. |
| Web UI is unavailable | Run `docker compose ps` and `docker compose logs --tail 100 web`; confirm port 8080 is free or update `PUBLIC_PORT`. |
| UI loads but API requests fail | Open `/api/v1/health`; inspect backend logs and Nginx logs. Confirm web and backend services are on the same Compose project. |
| Google Maps shows a blank/error map | Check `VITE_GOOGLE_MAPS_API_KEY`, Maps JavaScript API enablement, billing, HTTP-referrer restriction, and rebuild the `web` service. The app should fall back to Leaflet/OpenStreetMap if Maps fails. |
| Phone GPS permission is unavailable | Use the HTTPS Cloudflare URL or `localhost`; direct `http://<LAN-IP>` is generally not a secure browser context. Allow precise location and keep the page active. |
| GPS button is disabled | The selected ambulance needs an active dispatch. Create/assign a dispatch first. |
| No police alerts appear | Only TP-042 / P. Naidu and TP-018 / K. Prasad are active. Alerts are created only if those checkpoints match the active road route. No match can correctly produce zero alerts. |
| Police page has zero records but Overview shows a checkpoint | Confirm both pages are using the same active route and API. Refresh, inspect backend logs, and check `/api/v1/police/notifications` while signed in as dispatcher. |
| Officer cannot log in | Use exactly `police_naidu` or `police_prasad`, password `ResQ@123`. Legacy officer accounts are deliberately inactive. |
| Cloudflare link is unreachable | Keep `cloudflared` running, verify `http://localhost:8080` works locally, and copy the current `trycloudflare.com` URL from the tunnel terminal. |
| Route service cannot reach OSRM | Check internet connectivity and routing-service logs. A fallback route estimate may be used and is labelled; it is not a live traffic route. |
| Data unexpectedly disappeared | Check whether `docker compose down -v` was run. That removes the persistent Postgres volume. Restore from a backup if one exists; the demo seed cannot restore user-created records. |

Useful commands:

```powershell
docker compose ps
docker compose logs -f backend
docker compose logs -f routing-service
docker compose logs -f web
docker compose down
```

---

## 8. Limitations, responsible use, and next steps

### Current prototype boundaries

- No actual 108/112 call-centre API or live emergency dispatch integration.
- No police radio/network/traffic-signal integration; officers use the web interface and simulated demonstration accounts.
- No live hospital bed, ICU, trauma-team, or emergency department feed.
- OSRM route estimates are not live traffic predictions and the public OSRM endpoint is not a production SLA.
- Browser GPS is permission-based and depends on device/browser/network accuracy; it is not certified AVL hardware.
- Google Maps requires a team-supplied restricted API key; without it, Leaflet/OpenStreetMap remains the fallback.
- All supplied locations and sample operational records are illustrative. The project has not completed a supervised real-world safety pilot.
- The WebSocket event manager is intended for this single-backend demo architecture, not a horizontally scaled production deployment.

### Practical deployment path

1. Conduct workflow discovery with authorised 108/112 dispatch centres, traffic police, ambulance operators, and receiving hospitals.
2. Obtain legal, security, privacy, and operational approvals before using real incident, location, or patient data.
3. Replace seed data with verified, access-controlled operational master data and authorised system integrations.
4. Validate GPS freshness, route quality, poor-network behaviour, night/rain performance, and officer acknowledgement procedures in a supervised pilot.
5. Run an outcome evaluation against a clearly defined baseline and publish failure cases as well as successes.
6. Add high availability, centralised WebSocket/pub-sub, observability, incident response, access reviews, backups, and an operational support model before any real deployment.

---

## 9. Team contributions

Use the official registered team members' names in the Unstop submission. The source package covers these work areas; replace/augment the role labels with the actual contributors before final external publication:

- **Backend and integration:** authentication, incident/ambulance/hospital workflow, persistence, APIs, migrations, audit logging, and Docker orchestration.
- **Routing and geospatial:** OSRM route calculation, route geometry, checkpoint matching, ETA, deviation detection, rerouting, and route-phase re-matching.
- **Realtime frontend:** dispatcher, ambulance, and police workspaces; browser GPS; REST/WebSocket integration; acknowledgement and clearance interactions.
- **Testing and submission:** end-to-end workflow checks, role/access tests, documentation, demonstration preparation, and evidence/limitations reporting.

---

## 10. Verification and references

### Verification status for this package

Checks performed while preparing this archive:

- **Passed:** Python syntax compilation for backend and routing-service source.
- **Passed:** JavaScript/JSX syntax parsing for all 18 active frontend source files.
- **Passed:** Docker Compose YAML structure and service-name validation.
- **Passed:** Bash syntax checks for the shell launch scripts.
- **Passed:** Routing-service automated tests (7 passed).
- **Not run successfully:** Backend pytest suite; this packaging environment lacks the `bcrypt` dependency required when importing the application test fixture.
- **Not run:** Vite production build; npm dependencies are not installed and the offline npm cache does not contain the complete lockfile dependency set.
- **Not run:** Docker Compose startup; Docker Engine/CLI is unavailable in this packaging environment.
- **Requires team configuration/testing:** Google Maps load (a team-owned restricted API key was not provided) and physical-phone GPS operation over HTTPS.

These source checks do not establish production readiness. Before a live pilot, run the backend/frontend/Docker checks on the team's computer, test a real phone, and complete security, privacy, field, and operational validation. See `docs/VERIFICATION.md` for the recorded detail.

### References and acknowledgements

- IIT Madras Centre of Excellence for Road Safety, [Road Safety Hackathon 2027](https://coers.iitm.ac.in/road-safety-hackathon-2027/).
- Unstop, [Road Safety Innovation Challenge and Hackathon 2027](https://unstop.com/hackathons/road-safety-innovation-challenge-and-hackathon-2027-iit-madras-1849206).
- OpenStreetMap contributors, [copyright and attribution](https://www.openstreetmap.org/copyright).
- Project OSRM, [documentation](https://project-osrm.org/docs/v5.24.0/api/).
- Google Maps Platform, [Maps JavaScript API documentation](https://developers.google.com/maps/documentation/javascript).
- Full software and map-data attribution details: [`docs/ATTRIBUTIONS_AND_DATA_SOURCES.md`](docs/ATTRIBUTIONS_AND_DATA_SOURCES.md).

---

**ResQCorridor - dispatcher-assisted emergency coordination prototype.** The system supports human decision-makers; it does not replace emergency services or guarantee an ambulance green corridor.
