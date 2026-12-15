#!/bin/sh
set -eu
for service in hotel-api pap-service pip-service audit-service authorization-service; do
 for mode in false true; do
  docker compose exec -T -e DEMO=$mode "$service" python - <services/coverage_check.py
 done
done
