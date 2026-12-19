# Data, map, and software attributions

This file identifies external components and data providers used by ResQCorridor. Check the current package manifests and upstream licence terms before any redistribution beyond the hackathon submission.

## Demonstration data

- Vijayawada incident, ambulance, driver, police checkpoint, officer, and hospital records are illustrative demo seed records in `backend/seed_demo_data.py`.
- Hospital capabilities and ICU counts are marked as simulated demo data. They are not sourced from a verified hospital feed.
- No patient-identifying data is included in the seed records.

## Routing and mapping

- **OpenStreetMap contributors:** Leaflet fallback map tiles and map labels. Attribution is displayed in the application. Map data is available under the Open Database Licence (ODbL). https://www.openstreetmap.org/copyright
- **Project OSRM:** road routing requests are sent to the configured OSRM endpoint. The default public endpoint is for demonstration and is not guaranteed for production use. https://project-osrm.org/docs/v5.24.0/api/
- **Google Maps Platform:** optional Google Maps JavaScript API provider. It is activated only when the deployer supplies a properly restricted browser API key. Refer to Google's current terms and branding requirements. https://developers.google.com/maps/documentation/javascript
- **Leaflet:** open-source JavaScript map library used by the fallback provider. https://leafletjs.com/
- **React Leaflet:** React bindings for Leaflet. https://react-leaflet.js.org/

## Main software components

- React, React DOM, Vite, React Router
- Python, FastAPI, Uvicorn, Pydantic, Pydantic Settings
- SQLAlchemy, Alembic, GeoAlchemy2, PostgreSQL, PostGIS
- Shapely, PyProj
- PyJWT, bcrypt
- Docker, Docker Compose, Nginx

The exact dependency versions are listed in `frontend/package-lock.json`, `backend/requirements.txt`, and `routing-service/requirements.txt`. Respect the upstream licences of each dependency.

## Challenge-context source

The selected track and the 2024 crash-severity context in the idea note are from the IIT Madras Centre of Excellence for Road Safety Road Safety Hackathon 2027 page: https://coers.iitm.ac.in/road-safety-hackathon-2027/ . The figures are cited as organiser-provided challenge context, not as ResQCorridor evaluation results.

## Original work and use of AI-assisted development

The repository is the team's hackathon proof-of-concept. Contributors should review generated changes, understand the implementation, and accurately describe their own contributions. External tools and dependencies are credited above; any additional data/model/source added by the team should be recorded here before submission.
