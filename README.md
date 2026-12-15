# ResQCorridor

**Real-Time Accident Response Coordination & Ambulance Green-Corridor Support System**

ResQCorridor is a proposed software platform for coordinating accident reports, ambulance response, and traffic-police assistance. It is being developed as a prototype for **Theme 3 – Emergency Care That Saves Crash Victims** of the Road Safety Innovation Challenge and Hackathon.

The central idea is simple: when an accident is reported, the system helps connect the incident, the responding ambulance, nearby or route-assigned traffic police, and an emergency control-room dashboard. While the ambulance is travelling, ResQCorridor monitors its route and alerts assigned police checkpoints when the ambulance is approaching.

> **Project status:** Prototype in planning/development. Features described as planned are not yet production deployments. The hackathon prototype will use simulated or test location data where real emergency-service integrations are unavailable.

---

## Table of contents

- [Problem](#problem)
- [Proposed solution](#proposed-solution)
- [Core features](#core-features)
- [How the 800-metre alert works](#how-the-800-metre-alert-works)
- [System architecture](#system-architecture)
- [Technology stack](#technology-stack)
- [Primary user roles](#primary-user-roles)
- [Typical workflow](#typical-workflow)
- [Monte Carlo ETA estimation](#monte-carlo-eta-estimation)
- [Planned data model](#planned-data-model)
- [Evaluation plan](#evaluation-plan)
- [Proposed repository structure](#proposed-repository-structure)
- [Development roadmap](#development-roadmap)
- [Safety, privacy, and limitations](#safety-privacy-and-limitations)
- [Future enhancements](#future-enhancements)

## Problem

After a road accident, delays can occur because the incident location, ambulance availability, traffic conditions, and nearby first responders may not be coordinated through one shared view. An ambulance can also encounter congested intersections along its route, while traffic officers may not receive timely information that an emergency vehicle is approaching.

ResQCorridor aims to improve the coordination and visibility of this response process. It does not replace emergency dispatch services, police command, professional judgement, or existing emergency numbers.

## Proposed solution

ResQCorridor provides a shared, role-based application with three main interfaces:

1. **Ambulance interface** – report or accept an incident, share the ambulance's location during an active response, view the assigned route, and receive route or status updates.
2. **Traffic-police interface** – receive incident and approaching-ambulance alerts, acknowledge them, and update the status of an assigned intersection or checkpoint.
3. **Emergency control dashboard** – view incidents, ambulances, police checkpoints, routes, estimated arrival times, and response status on a map.

The prototype is designed around **route-aware coordination**. It should alert the police officers assigned to checkpoints ahead of the ambulance, rather than alerting every officer within a simple circular radius.

## Core features

### 1. Accident reporting and incident management

- Allow an authorised user or dispatcher to create an incident using a manual SOS/report form.
- Capture the incident location, report time, description, and available severity information.
- Generate a unique incident reference.
- Track the incident through statuses such as `Reported`, `Assigned`, `Ambulance En Route`, `At Scene`, and `Closed`.
- Treat automatic crash detection from vehicle or phone sensors as a future integration unless a reliable sensor source is available for the prototype.

### 2. Ambulance assignment and live location

- Assign an available ambulance to an incident.
- Share ambulance GPS coordinates during an active response, subject to user permission.
- Display the ambulance's latest known location, direction, speed (when available), and location-update time.
- Display a stale-location warning when updates stop or become too old.
- Show the planned route and estimated arrival time.

### 3. Traffic-police coordination

- Register officers and associate them with an assigned intersection, road segment, or checkpoint.
- Send an in-app alert to relevant officers when an ambulance approaches their assigned checkpoint.
- Allow an officer to acknowledge the alert and update the checkpoint status, for example:
  - `Alert Received`
  - `Preparing`
  - `Coordinating Clearance`
  - `Cleared`
  - `Unable to Clear`
- Show acknowledgement and clearance status to the ambulance interface and control dashboard.

### 4. Route-based 800-metre alert

The initial design uses **800 metres along the planned route** as the alert threshold. This is configurable and must be tuned through testing; it is not assumed to be suitable for every road or traffic condition.

The backend compares the ambulance's progress along its route with the positions of assigned police checkpoints. When the next relevant checkpoint is within the configured alert distance, the system sends an alert to the officer assigned to that checkpoint.

This is preferable to straight-line distance because a nearby officer may be on a road that the ambulance will not use.

### 5. Real-time map and control dashboard

- Display reported incidents, active ambulances, and assigned police checkpoints.
- Update authorised viewers when new location or status events arrive.
- Show ambulance route, next checkpoint, estimated arrival time, and alert status.
- Maintain an incident timeline for review and evaluation.

## How the 800-metre alert works

1. The ambulance is assigned to an incident and receives a route to the destination.
2. The backend obtains the ordered checkpoints associated with that route.
3. The ambulance periodically sends its latest location while the response is active.
4. The backend map-matches or projects the ambulance's position onto the planned route and calculates the remaining route distance to the next assigned checkpoint.
5. When the checkpoint is within the configured threshold (initially 800 m), the backend creates an alert for the officer assigned to it.
6. The officer acknowledges the alert and updates the checkpoint status.
7. The dashboard records the event and the system advances to the next relevant checkpoint.

**Important:** The alert should be idempotent: repeated GPS updates must not create repeated alerts for the same ambulance/checkpoint event. The system should also handle route changes, GPS drift, missed updates, and an officer being unavailable.

## System architecture

```mermaid
flowchart TD
    A[Accident report / SOS] --> B[FastAPI backend]
    B --> C[Incident and dispatch manager]
    C --> D[Ambulance assignment]
    D --> E[Route service]
    E --> F[Route and checkpoint manager]
    G[Ambulance GPS updates] --> H[Location service]
    I[Police GPS or assigned checkpoint] --> F
    H --> F
    F --> J[800 m route-based geofence engine]
    J --> K[Alert and notification service]
    K --> L[Traffic-police interface]
    K --> M[Ambulance interface]
    H --> N[Real-time WebSocket updates]
    F --> N
    N --> O[Emergency control dashboard]
    B --> P[(PostgreSQL + PostGIS)]
    H --> P
    F --> P
    K --> P
    E --> Q[OpenStreetMap-based map / routing]
```

### Main backend services

| Service | Responsibility |
|---|---|
| Authentication and roles | Authenticate users and enforce ambulance, police, and dispatcher permissions |
| Incident service | Create incidents and manage their lifecycle |
| Dispatch service | Assign an available ambulance and manage response state |
| Location service | Validate, timestamp, and store incoming location updates |
| Route service | Obtain route geometry, distance, and estimated travel time |
| Checkpoint manager | Associate police officers with route checkpoints |
| Geofence engine | Detect when an ambulance approaches an assigned checkpoint along its route |
| Notification service | Deliver and record alerts and acknowledgements |
| ETA service | Calculate a baseline ETA and estimate uncertainty using Monte Carlo sampling |
| Dashboard API | Provide incident, route, location, and response data to the user interfaces |

## Technology stack

The following stack is proposed for the prototype. Components may be adjusted during implementation.

| Layer | Proposed technology | Purpose |
|---|---|---|
| Frontend | React + TypeScript | Role-based web interfaces |
| Mobile experience | Progressive Web App (PWA) | Use the application on supported phones without building separate native apps |
| Maps | Leaflet + OpenStreetMap | Map display and route visualisation |
| Backend | Python + FastAPI | REST APIs and application logic |
| Real-time updates | WebSockets | Push location, incident, and alert updates to connected clients |
| Database | PostgreSQL + PostGIS | Store incidents, users, checkpoints, routes, and geographic data |
| Routing | OSRM or another compatible routing service | Route geometry and baseline travel-time estimates |
| Probabilistic estimation | NumPy | Monte Carlo ETA and travel-time uncertainty experiments |
| Charts | Plotly | Response and evaluation visualisations |
| Deployment | Docker Compose (planned) | Repeatable local development and demonstration |

## Primary user roles

### Ambulance driver

- Sign in using an authorised account.
- View assigned emergency incidents.
- Start or end an active response.
- Share location during an active response when permission is granted.
- View route, ETA, approaching checkpoints, and police coordination status.

### Traffic police officer

- Sign in using an authorised account.
- Share on-duty location when enabled, or use an assigned fixed checkpoint.
- Receive alerts for ambulances approaching relevant checkpoints.
- Acknowledge alerts and update clearance status.
- Report when a checkpoint cannot be cleared.

### Dispatcher / control-room operator

- Create and review incidents.
- Assign ambulances and monitor response progress.
- View relevant police checkpoints and acknowledgement status.
- Monitor stale location feeds, route changes, and unresolved alerts.
- Close incidents and review the event timeline.

## Typical workflow

1. An accident is reported through the application or entered by a dispatcher.
2. The incident appears on the control dashboard.
3. An available ambulance is assigned.
4. The ambulance begins its response and shares location updates.
5. The routing component provides a route and identifies assigned police checkpoints along it.
6. As the ambulance approaches a checkpoint, the route-based geofence engine triggers an alert at the configured threshold.
7. The assigned officer acknowledges the alert and updates the clearance status.
8. The ambulance and control dashboard receive the latest status.
9. The incident is closed, and the system stores the response timeline for evaluation.

## Monte Carlo ETA estimation

Monte Carlo simulation is proposed for estimating **uncertainty in ambulance travel time**, not for replacing the routing engine or making dispatch decisions on its own.

A routing service can provide a baseline route and travel-time estimate. The ETA module can then sample plausible delays or speed variations for route segments and intersections to produce a distribution of possible journey times.

For example, the dashboard may show:

- Baseline ETA from the routing service.
- Median simulated ETA.
- A percentile interval, such as the 10th–90th percentile.
- The assumptions used for traffic and intersection-delay sampling.

The values must be calculated from the implemented model and test inputs. Any numbers shown in an early mock-up must be labelled as illustrative, not measured results.

## Planned data model

The prototype is expected to use entities similar to these:

| Entity | Example fields |
|---|---|
| `users` | `id`, `name`, `role`, `status` |
| `ambulances` | `id`, `call_sign`, `availability_status`, `current_location` |
| `police_checkpoints` | `id`, `name`, `location`, `assigned_officer_id`, `availability_status` |
| `incidents` | `id`, `reported_at`, `location`, `description`, `status`, `assigned_ambulance_id` |
| `location_updates` | `id`, `user_or_vehicle_id`, `latitude`, `longitude`, `speed`, `heading`, `recorded_at` |
| `routes` | `id`, `incident_id`, `ambulance_id`, `route_geometry`, `created_at`, `updated_at` |
| `alerts` | `id`, `incident_id`, `ambulance_id`, `checkpoint_id`, `triggered_at`, `status` |
| `checkpoint_events` | `id`, `alert_id`, `officer_id`, `status`, `updated_at` |
| `eta_estimates` | `id`, `route_id`, `baseline_eta`, `median_eta`, `lower_percentile`, `upper_percentile`, `model_version` |

These are logical entities, not a final database migration. The implementation should use appropriate foreign keys, indexes, timestamps, and PostGIS geographic types.

## Evaluation plan

The prototype should be tested with repeatable simulated incidents and location traces. Evaluation should compare a basic workflow with route-aware police coordination enabled.

| Metric | What it measures |
|---|---|
| Incident notification latency | Time from incident creation to alert delivery |
| Ambulance assignment time | Time from incident creation to ambulance assignment |
| Location update latency | Delay between a location being recorded and displayed to authorised clients |
| Police alert lead distance | Route distance remaining when the checkpoint alert is triggered |
| Police acknowledgement time | Time from alert delivery to officer acknowledgement |
| Checkpoint clearance time | Time between acknowledgement and a clearance-status update |
| ETA error | Difference between estimated and observed simulated journey time |
| Stale-location detection | Whether the system identifies missing or outdated location updates |
| Duplicate alert rate | Whether repeated GPS updates generate duplicate alerts |

The prototype can demonstrate workflow and coordination performance. It cannot claim that it reduces real-world mortality or actual ambulance journey times without a suitable real-world study.

## Proposed repository structure

```text
resqcorridor/
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── maps/
│   │   ├── services/
│   │   └── hooks/
│   └── public/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── websocket/
│   │   └── core/
│   └── tests/
│
├── eta_simulation/
│   ├── monte_carlo.py
│   └── experiments/
│
├── docs/
│   ├── architecture.md
│   └── api.md
│
├── screenshots/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

The structure is a suggested starting point and can be changed to match the actual implementation.

## Development roadmap

### Hackathon MVP

- [ ] Role-based ambulance, police, and dispatcher interfaces.
- [ ] Manual accident SOS/report form.
- [ ] Incident creation and ambulance assignment.
- [ ] Map with incident, ambulance, and police checkpoint markers.
- [ ] Live or simulated ambulance location updates.
- [ ] Police checkpoint registration or assignment.
- [ ] Configurable 800-metre route-based alert trigger.
- [ ] Police alert acknowledgement and clearance-status updates.
- [ ] Control-room dashboard with incident timeline.
- [ ] Baseline ETA and Monte Carlo ETA uncertainty demonstration.
- [ ] Tests for route changes, stale locations, and duplicate alerts.

### Future enhancements

- Automatic crash detection using vehicle or smartphone sensors, subject to reliable data and validation.
- Native mobile applications with robust background location support.
- Push notifications when the application is not in the foreground.
- Integration with authorised ambulance dispatch and police systems.
- Traffic-aware routing and dynamic checkpoint selection.
- Hospital capacity and destination coordination.
- CARLA-based traffic-corridor simulation for additional research and testing.

## Safety, privacy, and limitations

ResQCorridor is a coordination prototype, not a certified emergency dispatch or traffic-control system.

- **No automatic traffic-signal control:** The prototype only sends coordination information. It does not change traffic lights or direct road users to take unsafe actions.
- **Authorised users only:** Location and incident information must be available only to authenticated users with the appropriate role.
- **Consent and purpose limitation:** Location should be collected only for an active response or authorised duty period, with clear permission and visible tracking status.
- **Data minimisation:** Store only the location and incident information required for the response and evaluation.
- **Secure transport and access:** Use HTTPS in deployment, protect credentials, validate API inputs, and enforce role-based access controls.
- **Location reliability:** GPS may drift or become unavailable. The UI must display the time of the last update and identify stale or inaccurate locations.
- **No guaranteed clearance:** A police acknowledgement is not proof that a road is clear. Officers retain operational judgement and must follow their procedures.
- **No real emergency integration by default:** Unless formally authorised and implemented, all hackathon demonstrations use test users, simulated incidents, and test location data.
- **Emergency services remain primary:** Users must continue to follow the applicable official emergency procedures and numbers. This application is not a replacement.

## Team

Built by a four-member student team for the Road Safety Innovation Challenge and Hackathon – Theme 3: Emergency Care That Saves Crash Victims.

| Workstream | Main responsibility |
|---|---|
| Incident and backend services | Incident lifecycle, assignment, APIs, database |
| Location and routing | GPS updates, route handling, checkpoint geofencing |
| Real-time coordination | WebSockets, alerts, acknowledgements, status updates |
| ETA, dashboard, and evaluation | Monte Carlo experiments, maps, metrics, demo and documentation |

Responsibilities may overlap during integration and testing.

---

**ResQCorridor's goal:** help emergency responders coordinate faster by giving ambulance teams, traffic police, and dispatchers a shared, route-aware view of an active emergency response.
