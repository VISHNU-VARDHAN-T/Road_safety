#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Created .env from .env.example. Set JWT_SECRET_KEY before public sharing."
fi
docker compose up --build -d
PORT_TO_OPEN="${PUBLIC_PORT:-8080}"
echo "ResQCorridor is starting. UI: http://localhost:${PORT_TO_OPEN}"
echo "API docs: http://localhost:${PORT_TO_OPEN}/docs"
docker compose ps
