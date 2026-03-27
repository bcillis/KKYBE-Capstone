#!/usr/bin/env bash
set -e
BACKEND_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$BACKEND_DIR/.." && pwd)"

# Run from repo root so backend/index.js can resolve ../frontend/build/handler.js
# PORT is set automatically by Render
cd "$ROOT"
exec node backend/index.js
