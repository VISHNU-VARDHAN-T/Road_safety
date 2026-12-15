# ResQCorridor

**Intelligent Emergency Dispatch and Coordinated Green Corridor
Management System**

ResQCorridor is an emergency-response coordination platform connecting
dispatchers, ambulance teams, and on-duty traffic police. It supports
incident registration, ambulance and hospital selection, road-route
calculation, police coordination along confirmed routes, and live
response monitoring.

> **Scope:** ResQCorridor is designed as a coordination layer alongside
> existing emergency services such as India's 108/112 services. It does
> not replace emergency calling services. The hackathon prototype uses
> dispatcher-assisted incident entry and demonstration data. No live
> 108/112 integration is claimed.

## Table of contents

-   [Problem](#problem)
-   [Solution](#solution)
-   [Workflow](#workflow)
-   [User roles](#user-roles)
-   [Features](#features)
-   [Technology stack](#technology-stack)
-   [Architecture](#architecture)
-   [Repository structure](#repository-structure)
-   [Routing and data approach](#routing-and-data-approach)
-   [Getting started](#getting-started)
-   [Configuration](#configuration)
-   [Team workflow](#team-workflow)
-   [Testing and evaluation](#testing-and-evaluation)
-   [Limitations and safety](#limitations-and-safety)
-   [Roadmap](#roadmap)
-   [Team responsibilities](#team-responsibilities)

## Problem

During a road emergency, dispatchers, ambulance teams, hospitals, and
traffic police need to coordinate quickly. When information is spread
across disconnected communication channels, it can be difficult to
identify suitable resources, coordinate traffic assistance along the
route, and monitor the response in one place.

## Solution

ResQCorridor provides three primary interfaces:

1.  **Dispatcher dashboard:** registers incidents, reviews ambulance and
    hospital options, confirms assignments, and monitors the response.
2.  **Ambulance interface:** displays the assigned route and
    destination, shares location during an active response, and updates
    response milestones.
3.  **Traffic police interface:** receives relevant route notifications,
    acknowledges them, and updates coordination/clearance status.

The public continues to use existing emergency services. For the
prototype, an authorised dispatcher manually enters the incident into
ResQCorridor. Any real call-centre integration would require formal
approval, operational agreements, and authorised technical access.

## Workflow

1.  An accident is reported through an existing emergency service.
2.  A dispatcher enters the incident details into ResQCorridor.
3.  The system identifies candidate ambulances using availability,
    capability, location freshness, and estimated road travel time.
4.  The dispatcher reviews and confirms an ambulance assignment.
5.  The routing service calculates a road route from the ambulance to
    the incident.
6.  The system identifies relevant on-duty police officers or assigned
    checkpoints along the confirmed route.
7.  Relevant officers receive the route information and ETA, acknowledge
    the request, and update their coordination status.
8.  Ambulance location and ETA are updated during the active response.
9.  After the patient is onboard, an authorised operator confirms a
    suitable hospital.
10. The system calculates the hospital route and notifies relevant
    officers along that route.
11. The incident is closed and its timeline is retained for evaluation.

``` mermaid
flowchart TD
    A[Incident reported through existing emergency service] --> B[Dispatcher enters incident]
    B --> C[Identify suitable available ambulances]
    C --> D[Dispatcher confirms assignment]
    D --> E[Calculate route to incident]
    E --> F[Match on-duty police along route]
    F --> G[Notify officers and collect acknowledgements]
    G --> H[Track ambulance and update ETA]
    H --> I[Patient onboard]
    I --> J[Select suitable hospital]
    J --> K[Calculate hospital route]
    K --> L[Notify police along hospital route]
    L --> M[Hospital arrival and incident closure]
```

## User roles

  -----------------------------------------------------------------------
  Role                                Responsibilities
  ----------------------------------- -----------------------------------
  Dispatcher                          Register incidents, review
                                      recommendations, confirm
                                      assignments, select hospitals,
                                      monitor response

  Ambulance personnel                 View assigned route, share
                                      active-session location, update
                                      response milestones

  Traffic police                      Receive relevant route alerts,
                                      acknowledge, and update
                                      coordination status

  Administrator                       Manage authorised users and
                                      maintain ambulance, hospital, and
                                      checkpoint records
  -----------------------------------------------------------------------

## Features

### Dispatcher dashboard

-   Incident registration and status tracking.
-   Ambulance availability and capability overview.
-   Ambulance recommendations with estimated road travel time.
-   Hospital selection based on care capability and recorded
    availability.
-   Map view of incidents, ambulances, routes, hospitals, and relevant
    police checkpoints.
-   Central view of acknowledgements and response progress.

### Ambulance interface

-   Assigned incident and destination.
-   Route visualisation.
-   Location sharing during an authorised active response.
-   Status updates such as en route, arrived, and patient onboard.

### Traffic police interface

-   Notifications for relevant assigned route segments or checkpoints.
-   Ambulance identifier, direction, route, and estimated arrival time.
-   Acknowledge, clearing, cleared, or unable-to-clear status updates.
-   Updated information when a route changes or an incident is
    cancelled.

### Routing and coordination

-   Road-network routing through OSRM.
-   Route-geometry-based police checkpoint matching.
-   Separate ambulance-to-incident and incident-to-hospital routes.
-   ETA refresh and route-deviation handling.
-   Notification deduplication and status tracking.

### Demonstration and analytics

-   Simulated ambulance movement for repeatable demos.
-   Incident timeline and response metrics.
-   Estimated versus observed/simulated travel-time comparison.

## Technology stack

  -----------------------------------------------------------------------
  Layer                   Technology              Purpose
  ----------------------- ----------------------- -----------------------
  Frontend                React + Vite            Web interfaces

  Styling                 Tailwind CSS            Responsive UI

  Mapping                 Leaflet + OpenStreetMap Maps and route
                                                  visualisation

  Backend                 Python + FastAPI        APIs and application
                                                  logic

  Database                PostgreSQL + PostGIS    Incident, resource, and
                                                  spatial data

  Routing                 OSRM                    Road routes, distance,
                                                  duration, and geometry

  Geospatial processing   Shapely                 Route and checkpoint
                                                  matching

  Real-time               FastAPI WebSockets      Location and status
                                                  updates

  Authentication          JWT                     Authenticated
                                                  role-based access

  Testing                 Pytest + Postman        Backend and API testing

  Development             Git, GitHub, Docker     Collaboration and
                                                  reproducible
                                                  environments
  -----------------------------------------------------------------------

Optional extensions, only if time and access permit: - Firebase Cloud
Messaging for background push notifications. - A traffic-aware routing
provider for live traffic estimates. - NumPy-based scenario simulation
for ETA uncertainty. - Plotly for additional analytics.

Prioritise the core stack before adding optional infrastructure.

## Architecture

``` mermaid
flowchart LR
    subgraph Clients
      D[Dispatcher Web App]
      A[Ambulance Web App]
      P[Police Web App]
    end
    subgraph Backend
      API[FastAPI REST API]
      WS[WebSocket Manager]
      AUTH[Authentication and Roles]
      SVC[Incident and Dispatch Services]
      ROUTE[Routing and Police Matching]
    end
    DB[(PostgreSQL + PostGIS)]
    OSRM[OSRM Routing Service]
    D --> API
    A --> API
    P --> API
    D <--> WS
    A <--> WS
    P <--> WS
    API --> AUTH
    API --> SVC
    SVC --> DB
    API --> ROUTE
    ROUTE --> DB
    ROUTE --> OSRM
    WS --> SVC
```

### Design decisions

-   Use **one FastAPI backend** for all three interfaces.
-   Keep routing and geospatial matching in a distinct module.
-   Agree on shared API request/response formats and database schemas.
-   Keep a human dispatcher in control of ambulance assignment and
    hospital selection.
-   Use session-based location sharing only during an active, authorised
    response.

## Repository structure

The project uses a monorepo so the team can work in one repository while
owning separate modules.

``` text
ResQCorridor/
├── frontend/
│   ├── dispatcher/src/{components,pages,services,hooks}/
│   ├── ambulance/src/{components,pages,services}/
│   └── police/src/{components,pages,services}/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── websocket/
│   │   ├── core/
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
├── routing-engine/
│   ├── osrm_client.py
│   ├── route_matcher.py
│   ├── police_matcher.py
│   ├── eta_calculator.py
│   └── rerouting.py
├── database/
│   ├── schema.sql
│   ├── seed.sql
│   └── migrations/
├── simulation/
│   ├── ambulance_movement.py
│   └── demo_scenarios.py
├── docs/
│   ├── architecture.md
│   ├── api-contract.md
│   ├── database-design.md
│   ├── setup.md
│   └── screenshots/
├── tests/
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

Adjust the structure as implementation progresses; create files when
their responsibilities are clear.

## Routing and data approach

### Ambulance recommendation

Candidate ambulances can be ranked using: - Availability. - Medical
capability (for example, BLS or ALS, based on maintained records). -
Estimated road travel time to the incident. - Freshness of the last
known location.

The system recommends options; the dispatcher confirms the assignment.

### Hospital recommendation

Consider required care capability, recorded availability/capacity,
estimated road travel time, and data freshness. For the hackathon demo,
hospital capability and capacity may be seeded or manually maintained
sample data. Do not present simulated capacity as live availability.

### Police matching

Police notifications are based on the confirmed route and relevant
on-duty assignments, not a simple fixed-radius rule.

Suggested process: 1. Obtain route geometry from OSRM. 2. Load relevant
on-duty police checkpoints or assigned intersections. 3. Use spatial
operations to identify checkpoints intersecting or near the route
corridor. 4. Order matched checkpoints by their position along the
route. 5. Notify only the relevant officers. 6. Update notifications
when the route changes and prevent duplicate active alerts.

The route-corridor tolerance should be configurable and validated
against the road network and checkpoint data; it is not a universal
fixed-distance threshold.

### Routing limitations

Standard OSRM routing calculates routes using OpenStreetMap road-network
data. It does not, by itself, provide live traffic-aware routing.
Describe the ETA as a routing estimate unless a verified traffic-data
provider is integrated.

## Getting started

The exact commands may be updated as implementation is finalised. This
is the intended local development setup.

### Prerequisites

-   Git
-   Python 3.11 or compatible
-   Node.js and npm
-   Docker and Docker Compose
-   PostgreSQL with PostGIS, or the project's configured PostGIS Docker
    image

### 1. Clone the repository

``` bash
git clone https://github.com/<your-team>/<your-repository>.git
cd ResQCorridor
```

Replace the placeholder URL with the team's actual repository URL.

### 2. Configure environment variables

``` bash
cp .env.example .env
```

Add local database credentials and application settings to `.env`. Never
commit `.env` or real credentials.

### 3. Start the database

If PostgreSQL/PostGIS is configured as the `db` service in Docker
Compose:

``` bash
docker compose up -d db
```

### 4. Start the backend

``` bash
cd backend
python -m venv .venv
```

Activate the environment:

**Linux/macOS**

``` bash
source .venv/bin/activate
```

**Windows PowerShell**

``` powershell
.venv\Scripts\Activate.ps1
```

Install dependencies and run the API:

``` bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

FastAPI interactive documentation should be available at:

``` text
http://localhost:8000/docs
```

### 5. Start the dispatcher frontend

In another terminal:

``` bash
cd frontend/dispatcher
npm install
npm run dev
```

Repeat for the ambulance and police frontends when those applications
are implemented.

### 6. Start the complete environment

Once Docker Compose is configured:

``` bash
docker compose up --build
```

See `docs/setup.md` for current ports, seed-data commands, and
service-specific instructions.

## Configuration

Example `.env.example`:

``` env
APP_ENV=development
DATABASE_URL=postgresql://user:password@localhost:5432/resqcorridor
JWT_SECRET_KEY=replace-with-a-local-development-secret
OSRM_BASE_URL=https://router.project-osrm.org
FRONTEND_ORIGIN=http://localhost:5173
```

These are example values, not production credentials. Use strong
secrets, configure CORS explicitly, and never commit real credentials or
personal data.

## Team workflow

Suggested Git branches:

  Branch       Primary owner   Scope
  ------------ --------------- --------------------------------------------
  `main`       Entire team     Stable integrated version
  `frontend`   Member 1        Dispatcher dashboard
  `backend`    Member 2        FastAPI and database
  `routing`    Member 3        OSRM and geospatial matching
  `realtime`   Member 4        Ambulance/police interfaces and WebSockets

Collaboration rules: - Do not push unfinished work directly to `main`. -
Use pull requests and review changes before merging. - Agree on API
schemas before parallel implementation. - Use mock JSON responses while
backend endpoints are in progress. - Integrate and test at least once
every day. - Keep setup instructions and environment examples updated.

## Testing and evaluation

Test the complete emergency journey, not just individual pages.

### Functional test scenarios

1.  Register an incident and verify it appears on the dispatcher
    dashboard.
2.  Assign an available ambulance and verify its status changes.
3.  Calculate and display the route to the incident.
4.  Match the route to relevant police checkpoints.
5.  Verify only relevant assigned officers receive notifications.
6.  Acknowledge a notification and update its clearance status.
7.  Simulate ambulance movement and verify live location/ETA updates.
8.  Confirm patient onboard and calculate the hospital route.
9.  Notify relevant officers along the hospital route.
10. Close the incident and verify its event history.

### Suggested metrics

  -----------------------------------------------------------------------
  Metric                              Measurement
  ----------------------------------- -----------------------------------
  Incident registration latency       Dispatcher submission to system
                                      confirmation

  Ambulance assignment time           Time to confirm an ambulance

  Police notification latency         Route confirmation to notification
                                      delivery

  Police acknowledgement time         Notification delivery to officer
                                      acknowledgement

  Estimated response time             Routing estimate to the incident

  Arrival-time error                  Difference between estimated and
                                      observed/simulated arrival

  Route deviation events              Number of detected deviations

  Rerouting latency                   Time to calculate and publish a
                                      replacement route

  Notification relevance              Whether alerts reached intended
                                      route officers

  Incident completion time            Recorded incident lifecycle
                                      duration
  -----------------------------------------------------------------------

Label whether each metric comes from real observations, controlled
tests, or simulation.

## Limitations and safety

-   The prototype does not replace 108, 112, ambulance dispatch centres,
    hospitals, or traffic police procedures.
-   No live integration with emergency-service infrastructure is
    claimed.
-   Incident entry is dispatcher-assisted for the demonstration.
-   Ambulance GPS may be simulated. Real location sharing must be
    authorised and limited to an active response.
-   Hospital capacity and availability must be labelled as sample,
    manually entered, or verified data.
-   Standard OSRM routing does not supply live traffic conditions.
-   Police alerts are coordination requests; the system cannot guarantee
    road clearance.
-   Dispatchers and authorised personnel retain operational
    decision-making authority.
-   Use synthetic or appropriately anonymised data. Do not publish
    personal, medical, or precise live-location data in the repository.

## Roadmap

### MVP

-   [ ] Dispatcher incident registration
-   [ ] Ambulance and hospital records
-   [ ] Ambulance recommendation and dispatcher confirmation
-   [ ] OSRM route calculation
-   [ ] Route-based police checkpoint matching
-   [ ] Police notification and acknowledgement
-   [ ] Ambulance location simulation and live map updates
-   [ ] Accident-to-hospital routing
-   [ ] Incident lifecycle and basic analytics
-   [ ] End-to-end demo and documentation

### Future enhancements

-   [ ] Approved integration with emergency-service systems
-   [ ] Verified live traffic-aware routing
-   [ ] Secure background push notifications
-   [ ] Integration with verified hospital capacity systems
-   [ ] Advanced ETA uncertainty modelling
-   [ ] Historical response analysis

## Team responsibilities

  -----------------------------------------------------------------------
  Member                  Module ownership        Main deliverable
  ----------------------- ----------------------- -----------------------
  Member 1                Dispatcher frontend     Incident dashboard,
                                                  map, assignment, and
                                                  monitoring UI

  Member 2                Backend and database    FastAPI services,
                                                  PostgreSQL/PostGIS
                                                  schema, authentication,
                                                  and APIs

  Member 3                Routing and geospatial  OSRM integration, route
                          engine                  matching, police
                                                  matching, ETA, and
                                                  rerouting

  Member 4                Real-time and role      Ambulance/police
                          interfaces              interfaces, GPS
                                                  updates, WebSockets,
                                                  integration, and
                                                  testing
  -----------------------------------------------------------------------

All members share responsibility for integration, testing, and
documentation.

## Contributing

1.  Pick or create a GitHub issue.
2.  Work on the relevant feature branch.
3.  Follow the agreed API and database contracts.
4.  Test the change locally.
5.  Open a pull request to `main` with a clear description and test
    notes.

------------------------------------------------------------------------

**ResQCorridor --- Coordinating emergency response, one route at a
time.**
