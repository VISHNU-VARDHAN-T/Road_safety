# ResQCorridor quick live-demo setup

For the complete explanation, including architecture, setup, Google Maps configuration, exact seeded credentials, two-officer access policy, GPS, end-to-end workflows, reset/preserve instructions, troubleshooting, limitations, and references, read **[`README.md`](README.md)**.

## Quick start (Windows)

1. Extract the ZIP and open PowerShell in the folder containing `docker-compose.yml`.
2. Create `.env` if it does not exist:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Set a private random `JWT_SECRET_KEY` in `.env` before public sharing. Optionally set `VITE_GOOGLE_MAPS_API_KEY` to a restricted Google Maps JavaScript API browser key.
4. Build and start the complete app:

   ```powershell
   docker compose up --build -d
   docker compose ps
   ```

5. Open `http://localhost:8080`; health is at `http://localhost:8080/api/v1/health` and API docs are at `http://localhost:8080/docs`.
6. For mobile HTTPS testing, run in a second terminal:

   ```powershell
   cloudflared tunnel --url http://localhost:8080
   ```

   Keep the tunnel process open. The Quick Tunnel URL is temporary and can change on restart.

## Demo accounts

All seeded accounts use password `ResQ@123`. The active police accounts are only `police_naidu` (P. Naidu, OFF-042 / TP-042, MG Road) and `police_prasad` (K. Prasad, OFF-018 / TP-018, Benz Circle). Four other checkpoint/officer records are off duty and have no active login. The complete account table is in `README.md`.

## Preserve your database

Use `docker compose down` to stop the stack without deleting the database volume. **Do not run `docker compose down -v` unless you deliberately want to delete all saved records.** Rebuild the backend to re-apply the police access reconciliation:

```powershell
docker compose up -d --build backend
```

## Map / GPS note

The ambulance page uses browser GPS via `navigator.geolocation.watchPosition`; HTTPS or `localhost` and user permission are required. Google Maps is enabled when `VITE_GOOGLE_MAPS_API_KEY` is supplied at frontend build time; otherwise the app uses Leaflet/OpenStreetMap. Route simulation is synthetic and must be labelled as such.
