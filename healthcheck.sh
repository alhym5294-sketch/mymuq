#!/bin/bash
# Healthcheck: verify the application is responding on /health/
# Called by Docker HEALTHCHECK and Railway healthcheck probe.
set -euo pipefail

PORT="${PORT:-8000}"

curl --silent --fail --max-time 10 "http://localhost:${PORT}/health/" \
    && exit 0 \
    || exit 1
