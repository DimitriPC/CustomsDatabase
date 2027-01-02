#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${R6DATABASE_IMAGE:-}" ]]; then
  echo "R6DATABASE_IMAGE is required" >&2
  exit 1
fi

if [[ ! -f .env ]]; then
  echo ".env is missing from $PWD" >&2
  exit 1
fi

export R6DATABASE_IMAGE

docker compose --env-file .env -f docker-compose.prod.yml pull web db
docker compose --env-file .env -f docker-compose.prod.yml up -d --no-build db web
