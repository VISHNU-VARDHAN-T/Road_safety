#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/frontend"
npm install
VITE_API_BASE_URL="${VITE_API_BASE_URL:-/api/v1}" VITE_WS_URL="${VITE_WS_URL:-/api/v1}" npm run dev
