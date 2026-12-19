#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -f .env ]]; then
  cp .env.example .env
  GENERATED_SECRET="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
  if grep -q '^JWT_SECRET_KEY=' .env; then
    sed -i.bak "s/^JWT_SECRET_KEY=.*/JWT_SECRET_KEY=${GENERATED_SECRET}/" .env
    rm -f .env.bak
  else
    printf '\nJWT_SECRET_KEY=%s\n' "$GENERATED_SECRET" >> .env
  fi
  echo "Created .env with a generated JWT signing secret. Keep this file private."
fi
if grep -Eq '^JWT_SECRET_KEY=(replace-with-a-long-random-secret-before-sharing|dev-only-change-me-before-public-testing)$' .env; then
  GENERATED_SECRET="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
  sed -i.bak "s/^JWT_SECRET_KEY=.*/JWT_SECRET_KEY=${GENERATED_SECRET}/" .env
  rm -f .env.bak
  echo "Replaced the sample JWT secret with a generated random secret."
fi
# Load simple KEY=value settings from the root .env for the tunnel port.
set -a
# shellcheck disable=SC1091
. ./.env
set +a
PORT_TO_OPEN="${PUBLIC_PORT:-8080}"
if grep -Eq '^JWT_SECRET_KEY=(replace-with-a-long-random-secret-before-sharing|dev-only-change-me-before-public-testing)?$' .env; then
  echo "WARNING: Set a strong random JWT_SECRET_KEY in .env before sharing this tunnel."
fi
docker compose up --build -d
for attempt in $(seq 1 30); do
  if curl -fsS "http://127.0.0.1:${PORT_TO_OPEN}/api/v1/health" >/dev/null; then break; fi
  sleep 2
done
if ! curl -fsS "http://127.0.0.1:${PORT_TO_OPEN}/api/v1/health" >/dev/null; then
  echo "Application did not become healthy. Check: docker compose logs backend web"
  exit 1
fi
echo "Local app is ready at http://localhost:${PORT_TO_OPEN}"
if command -v cloudflared >/dev/null 2>&1; then
  echo "Starting Cloudflare Quick Tunnel. Share the HTTPS URL printed below. Ctrl+C stops the tunnel."
  exec cloudflared tunnel --url "http://127.0.0.1:${PORT_TO_OPEN}"
elif command -v ngrok >/dev/null 2>&1; then
  echo "Starting ngrok. A configured ngrok account/authtoken may be required."
  exec ngrok http "${PORT_TO_OPEN}"
else
  echo "Install cloudflared or ngrok, then rerun this script."
  echo "Cloudflared: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/"
  echo "ngrok: https://ngrok.com/download"
  exit 2
fi
