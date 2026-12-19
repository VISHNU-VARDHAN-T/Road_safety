# Source Archive Audit and Consolidation Notes

## Archive findings

### `roadsafety _frontend&backend.zip`

This archive contains the main ResQCorridor app: a FastAPI backend, SQLAlchemy ORM models, Alembic migrations, JWT authentication, REST routers, an in-memory native WebSocket manager, a seed-data script, and a React/Vite application with dispatcher, ambulance and police role pages.

It does **not** contain `pom.xml`, Maven wrapper files, Java source files, a Spring Boot application, or a STOMP message broker. It is not a Spring Boot backend. The app's database migrations are PostgreSQL/PostGIS-oriented; the Compose setup uses a PostGIS container.

### `ResQCorridor_Member3_Member4_Full(1).zip`

This archive contains:

- A Python FastAPI routing microservice using OSRM, Shapely/pyproj geospatial processing, optional NumPy ETA simulation, and tests.
- A separate React frontend written against an assumed Spring Boot REST/STOMP API at `localhost:8080`.
- A proposed Spring Boot integration contract.

The M4 STOMP client does not match the native WebSocket channels already implemented in the main FastAPI backend. Its API assumptions also differ from the main backend's existing resource and status names.

## Important gaps resolved in this archive

| Gap in supplied sources | Consolidation action |
|---|---|
| No actual Spring Boot source despite project description | Retained the existing FastAPI backend as the authoritative application backend; no fake Java service was added |
| M4 frontend expects STOMP `/ws`, `/topic`, `/app` destinations | Preserved M4 STOMP app as reference; deployed one unified role-based React app using authenticated native WebSockets |
| M4 REST contract differs from primary API | Added compatible active-assignment, location, assignment-status, police-alert and police-status aliases |
| Main API had no ambulance location ingestion endpoint | Added authenticated location endpoint, persistence, deviation detection and WebSocket fan-out |
| No automatic route-deviation check in M3 service | Added `/api/v1/routes/check-deviation` and backend cooldown/accuracy-gated rerouting |
| M3 routing and main backend both had route logic | Main backend remains workflow/database/notification owner; M3 is called internally for route planning and deviation geometry |
| Hardcoded runtime frontend API/WS base URLs | Unified frontend uses same-origin `/api/v1` defaults and derives `ws:`/`wss:` from the page origin; Vite development proxy is configurable |
| Separate service host ports in development | Docker Compose exposes only one host port from Nginx; database, backend and routing service are internal |
| Police alerts tied to old route after reroute | Reused checkpoint notification rows for the active route where appropriate and filtered active alert views by active route IDs |
| In-memory GPS audit could grow excessively | High-frequency location points update current ambulance coordinates; audit events are recorded for operational reroutes rather than each GPS sample |

## Existing seeded demo data

`backend/seed_demo_data.py` contains five ambulance units, four hospital demonstration records, six Vijayawada checkpoint locations/officer records (only two officers are provisioned with active police logins; the remainder are off-duty reference points), three incidents, a demo dispatcher/ambulance/two-police-account set of users, and one preloaded active dispatch. Hospital capacity fields and all these entities are marked as demonstration data in the application schema/seed. Do not present them as live operational availability.

The seed uses the same demo password for the seeded demo accounts (`ResQ@123`). Change it or replace demo users before any public or persistent deployment. Do not use those credentials for real emergency data.

## Runtime and port map

| Service | Internal port | Host-published port |
|---|---:|---:|
| Nginx / React static app | 80 | `PUBLIC_PORT` (default 8080) |
| Main FastAPI backend | 8000 | Not published |
| Routing FastAPI service | 8001 | Not published |
| PostgreSQL/PostGIS | 5432 | Not published |

Nginx routes `/api/`, `/docs`, `/openapi.json`, and `/api/v1/ws/` to the main backend. Static React routes are served from the same public origin.

## Verification limitations

- Python compilation (`compileall`) passes for the backend and routing service.
- Routing-service tests pass in the build environment.
- The full backend test suite could not run in the build environment because packages `bcrypt` and `geoalchemy2` are not installed and external package downloads were unavailable.
- The React production build could not be run because npm dependencies were not cached and external package downloads were unavailable.
- Docker Compose could not be built or started in this build environment because Docker Engine/CLI is not available.

Run the full Docker, backend and frontend checks on a machine with Docker and package registry access, using the setup guide.
