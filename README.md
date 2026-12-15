# AIS Access and AIS Hotel

**[Samostatný návod pre vyučujúceho – inštalácia, TC-01 až TC-10 a kontrolný zoznam](docs/DEMONSTRATION_SCENARIOS_SK.md)**

[Руководство для владельца](docs/MANUAL_TESTING_RU.md)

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

Allow Keycloak to finish importing the realm before login. Open http://localhost:8080/admin/ or http://localhost:8080/hotel/. Use DEMO_PASSWORD from your private .env for all local accounts. Username equals role for policy, manager, auditor, demo, reception, housekeeping, maintenance, finance, guest and it. Additional users guest2, housekeeping2 and reception2 have different context. Sign in as it for the integration catalog and health checks. Fresh realms include duty for explicit Reception or Housekeeping activation. An existing realm keeps its users on upgrade. The footer switches clients via Keycloak SSO, selects EN/SK/RU and system/light/dark, and signs out globally. See [walkthrough](docs/DEMO.md).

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

## Upgrading an existing realm from abc277d or 44f3ffe

Add DIRECTORY_SECRET to the existing .env using a new random 48-character hex string. Keep the existing database credentials, port and project name. Fresh installations import the read-only directory client automatically. Existing installations require one maintenance window. Back up the database, make sure no other Keycloak process uses it, then from the repository root run `python infra/upgrade_directory.py` with Python 3 and Docker Compose available. It stops this local Keycloak server, provisions a temporary service account, adds the ais-directory client with view-users only, and removes the temporary client. Confirm the removal message before continuing. If interrupted after bootstrap, remove the named temporary client in the master realm before resuming. Never import over or delete the existing realm. Run the normal build command and verify Users as manager.

Application data and QA are separate. Browser suites require disposable data and DEMO=true. Never run the outage scripts against a shared installation.

## Verification

Run the following on an isolated Linux test project with a clean volume and /usr/bin/chromium. For a different port, export PORT consistently for Compose and Python. Use `python -m pip install -r tests/requirements.txt` in a virtual environment. Host tools are needed only for these developer tests.

1. With DEMO=false DOCS=false run `python tests/normal_flow.py` on a fresh realm.
2. With DEMO=true DOCS=true recreate the stack. Run `docker compose run --rm --no-deps pdp-opa test /rules`, `python -m pytest -q tests`, `python tests/session_flow.py`, `sh tests/coverage.sh` and `python tests/swagger.py`.
3. Run `python tests/scenarios.py` (interrupts OPA and audit) and `python tests/retry_flow.py` (simulated outcome transport failure).
4. Run `python tests/ui_flows.py`, `python tests/governance_flow.py`, `python tests/policy_flow.py` and `python tests/hotel_flow.py` in order. These append fixtures, policy history and review evidence. The UI test writes screenshots under /tmp.
5. On a disposable fresh demo project run `python tests/roles_flow.py` and `python tests/concurrency_flow.py`. Only on an isolated project with COMPOSE_PROJECT_NAME beginning with ais-qa run `python tests/iam_flow.py` separately. It stops Keycloak, provisions a temporary admin client, removes and restores the reception role, and deletes the temporary client. Never run this on a shared realm.

6. In the same disposable ais-qa project run `python tests/publication_race.py` and `python tests/pagination_flow.py` last. These publish and restore a policy and add 31 rooms.

Fresh realms import the AIS login theme and three locales. Keycloak skips imports when a realm already exists. Existing realm administrators must select ais and enable en, sk, ru in realm localization settings if the existing settings differ. See docs/codex/STATE.md for known functional limits.
