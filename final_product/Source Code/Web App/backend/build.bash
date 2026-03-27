#!/usr/bin/env bash
set -e
BACKEND_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$BACKEND_DIR/.." && pwd)"

# Build SvelteKit frontend (outputs to frontend/build for handler.js)
cd "$ROOT/frontend"
if [ -f package-lock.json ]; then
  npm ci
else
  npm install
fi
npm run build

# Install backend dependencies
cd "$BACKEND_DIR"
if [ -f package-lock.json ]; then
  npm ci
else
  npm install
fi
