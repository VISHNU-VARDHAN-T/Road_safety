# ResQCorridor Frontend

React + Vite frontend for the ResQCorridor emergency response coordination prototype, connected to the FastAPI + PostgreSQL/PostGIS backend.

See the root [README.md](../README.md) for full-stack setup, Docker Compose instructions, demo credentials, and end-to-end demonstration steps.

## Local Development

```bash
npm install
cp .env.example .env
npm run dev
```

Default backend endpoints expected in `.env`:
- `VITE_API_BASE_URL=http://localhost:8000/api/v1`
- `VITE_WS_BASE_URL=ws://localhost:8000/api/v1`

## Build

```bash
npm run build
npm run preview
```
