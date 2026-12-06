#!/bin/sh
# Start BidPilot on a hosting platform (Railway): listen on 0.0.0.0:$PORT,
# keep the database and private files on the mounted volume, and seed the
# database from deploy/hosted_seed.sql.gz the first time.
set -eu
HERE="$(cd "$(dirname "$0")/.." && pwd)"
DATA="${BIDPILOT_DATA_DIR:-/data}"
mkdir -p "$DATA"
export BIDPILOT_HOST="${BIDPILOT_HOST:-0.0.0.0}"
export BIDPILOT_HOSTED="${BIDPILOT_HOSTED:-1}"
export BIDPILOT_DB="${BIDPILOT_DB:-$DATA/bidpilot.db}"
export BIDPILOT_OWNER_TOKEN_FILE="${BIDPILOT_OWNER_TOKEN_FILE:-$DATA/owner_token}"
export BIDPILOT_QWENWORK_TOKEN_FILE="${BIDPILOT_QWENWORK_TOKEN_FILE:-$DATA/qwenwork_oauth.json}"
export BIDPILOT_QWENWORK_EVENT_RUNTIME="${BIDPILOT_QWENWORK_EVENT_RUNTIME:-1}"
export BIDPILOT_QWENWORK_CURL="${BIDPILOT_QWENWORK_CURL:-1}"
export BIDPILOT_STUDIO_ASSISTANT="${BIDPILOT_STUDIO_ASSISTANT:-gemini}"
export BIDPILOT_EMBED_ORIGIN="${BIDPILOT_EMBED_ORIGIN:-https://alex-studio.geo.hashmeta.tech}"
# Railway gives the service's own address; use it unless one is set.
if [ -z "${BIDPILOT_PUBLIC_ORIGIN:-}" ] && [ -n "${RAILWAY_PUBLIC_DOMAIN:-}" ]; then
  export BIDPILOT_PUBLIC_ORIGIN="https://$RAILWAY_PUBLIC_DOMAIN"
fi
# QwenWork returns only to its registered redirect address. Unless
# BIDPILOT_QWENWORK_REDIRECT_URI names this server, /qwenwork/connect shows a
# page where the owner pastes the address QwenWork returned to.
cd "$HERE"
python -B deploy/seed_hosted_db.py "$BIDPILOT_DB"
exec python -u -B server.py
