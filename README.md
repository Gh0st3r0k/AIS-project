# AIS Access and AIS Hotel

Local educational prototype in progress. See [status](docs/codex/STATE.md) before use. Synthetic data only. Requires Linux Docker Engine with Compose v2 or Docker Desktop with Linux containers. Tested on Linux only.

## First run

Copy .env.example to .env and fill each empty field with a distinct random 32-character hexadecimal string. The following cross-platform command generates the file using a container. Run only if .env does not exist.

```sh
docker run --rm -v "./:/repo" python:3.12-slim python -c "import secrets,pathlib; p=pathlib.Path('/repo'); (p/'.env').open('x').writelines(line.rstrip()+secrets.token_hex(16)+'\n' if line.rstrip().endswith('=') else line for line in (p/'.env.example').read_text().splitlines(True))"
```

Set DEMO=true for shift controls and DOCS=true for [local developer documentation](docs/API.md). Both default off. Set PORT before first boot only. Realm import runs once. Keep the same .env with its database. Use unmodified localhost as the browser host.

```sh
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

Allow Keycloak to finish importing the realm before login. Open http://localhost:8080/admin/ or http://localhost:8080/hotel/. Use DEMO_PASSWORD from your private .env for all local accounts. Username equals role for policy, manager, auditor, demo, reception, housekeeping, maintenance, finance, guest and it. Additional users guest2, housekeeping2 and reception2 have different context. IT has no privileged permissions at this checkpoint. The footer switches clients via Keycloak SSO, selects EN/SK/RU and system/light/dark, and signs out globally. See [walkthrough](docs/DEMO.md).

```mermaid
flowchart LR
 Browser --> gateway
 gateway --> hotel-web
 gateway --> admin-web
 gateway --> keycloak
 gateway --> hotel-api
 gateway --> pap-service
 hotel-api --> authorization-service
 pap-service --> authorization-service
 authorization-service --> pip-service
 authorization-service --> pap-service
 authorization-service --> pdp-opa
 authorization-service --> audit-service
 pip-service --> hotel-api
 pip-service --> keycloak
 hotel-api --> postgres
 pap-service --> postgres
 audit-service --> postgres
 keycloak --> postgres
```

See [boundaries](docs/codex/ARCHITECTURE.md) and [checks](docs/codex/TESTS.md). HTTP and Keycloak development mode are for local use only. No production TLS or distributed transaction guarantees. Never expose the gateway to a network.

Stop with `docker compose down`. **Destructive reset** only after confirming that all local records, users and evidence can be discarded. Run `docker compose down -v` then repeat startup. Never reset on routine restarts.

For builds behind a trusted TLS inspection proxy, set BUILD_CA_FILE to the local PEM CA bundle in .env and run `docker compose -f compose.yaml -f compose.ca.yaml up --build -d`. The bundle is mounted only during dependency installation.
