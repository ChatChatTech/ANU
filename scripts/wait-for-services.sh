#!/usr/bin/env bash
# Wait until all docker compose services report healthy / running.
# Useful in CI before running smoke tests.
set -euo pipefail

MAX_WAIT=${MAX_WAIT:-180}
INTERVAL=${INTERVAL:-3}
elapsed=0

echo "Waiting up to ${MAX_WAIT}s for ANU services to become healthy..."
while (( elapsed < MAX_WAIT )); do
  unhealthy=$(docker compose ps --format json | jq -r '. | select(.Health == "unhealthy" or .State != "running") | .Name' || true)
  if [[ -z "$unhealthy" ]]; then
    echo "All services healthy after ${elapsed}s."
    docker compose ps
    exit 0
  fi
  sleep "$INTERVAL"
  elapsed=$((elapsed + INTERVAL))
done

echo "Timeout after ${MAX_WAIT}s. Status:" >&2
docker compose ps
exit 1
