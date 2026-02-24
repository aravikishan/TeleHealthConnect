#!/usr/bin/env bash
# TeleHealthConnect -- start script
set -euo pipefail

PORT="${TELEHEALTH_PORT:-8012}"
HOST="${TELEHEALTH_HOST:-0.0.0.0}"

echo "========================================================"
echo "  TeleHealthConnect - Telemedicine Platform"
echo "  Starting on http://${HOST}:${PORT}"
echo "========================================================"

# Create instance directory for SQLite
mkdir -p instance

# Run with uvicorn
exec uvicorn app:app --host "$HOST" --port "$PORT" --reload
