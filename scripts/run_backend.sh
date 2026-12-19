#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend"
if [[ ! -d .venv ]]; then python -m venv .venv; fi
source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL="${DATABASE_URL:-postgresql+psycopg2://resq:resqpass@localhost:5432/resqcorridor}"
export ROUTING_SERVICE_URL="${ROUTING_SERVICE_URL:-http://127.0.0.1:8001}"
alembic upgrade head
python seed_demo_data.py
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
