0 passed on Linux: file AIS_DA.qea, Python sqlite3 immutable read-only inventory, pdftotext and pdftoppm page 36 inspected. H1-H4 S1-S4 and stages 1–5 untested.
1 Linux docker compose build/up (cloud CA secret), python tests/browser.py passed. Inspected English light and Russian dark registry, 1200x820. Missing migration tooling and full navigation.
2 Linux python tests/scenarios.py passed on demo instance including 401, guest IDOR, SSO switching, 503 unchanged revision under stopped audit and OPA, context deny, grant activation/revoke, publication, rollback and correlated blocked trace. docker compose run --rm --no-deps pdp-opa test /rules passed 6/6.

## HTTP route inventory

Run sh tests/coverage.sh in a running Compose project. Imports the application per mode, compares APIRoute methods and paths to OpenAPI, checks IDs, metadata, success schema, security and common errors. Fails on unknown mounts. Excludes schema, Swagger viewer and developer index only. No custom HEAD or OPTIONS.

| Service | DEMO=false | DEMO=true |
|---|---|---|
| hotel-api | 8/8 100% | 9/9 100% |
| pap-service | 12/12 100% | 13/13 100% |
| pip-service | 2/2 100% | 2/2 100% |
| audit-service | 4/4 100% | 4/4 100% |
| authorization-service | 3/3 100% | 3/3 100% |
| Total | 29/29 100% | 31/31 100% |

Counts measure route inclusion only. The checker separately validates permission metadata and examples against Pydantic contracts. Nested evidence and some command results still use open dictionaries.

## Stage 3 and 4 partial verification

On Linux with DEMO=true DOCS=true, Python 3.12, Playwright and /usr/bin/chromium:

- python -m pytest -q tests/test_hotel.py passed 7/7 including H1 room, booking and assigned cleaning, H2 invoice and H3 incident mutations, stale revisions, H4 session logout invalidation, Slovak theme persistence and narrow editor viewport. One dependency deprecation warning.
- python tests/scenarios.py passed H4 ownership and S1/S2/S4 integration plus S3 review note. This test interrupts OPA and audit and appends synthetic history. Only use disposable data. Expiry initially tested in Rego and then with live services below.
- python tests/swagger.py with openapi-spec-validator passed five live schemas and Swagger pages plus authenticated PAP Try it out. Inventory details above.
- Missing acceptance evidence: role change during live session, forced refresh, protected deep links, complete workflow screenshots, complete locale and accessibility assertions, full S3 review and S4 reports, Windows.

Final Linux checkpoint rerun after credential separation: docker compose config --quiet and docker compose -f compose.yaml -f compose.ca.yaml up --build -d succeeded. All 11 services running, all seven configured health checks healthy. Previous policy version 3 survived recreation. Rego 6/6 and both inventories unchanged. tests/scenarios.py additionally proved manager cannot control demo shift and approved 12-second grant expires on next read. tests/swagger.py validated all five enabled schemas, rendered operations and executed authenticated registry read again. Source documents unchanged.

For browser tests install Python Playwright, pytest and openapi-spec-validator and supply Chromium at /usr/bin/chromium. Run from repository root with .env present. This cloud uses PYTHONPATH=/tmp/oas for the additional test dependencies. Do not retain tokens or browser recordings.
Final python -m pytest -q tests passed 8/8 (seven browser checks and dictionary completeness for declared keys and literal calls), one pytest plugin deprecation warning.

## Stage 6
Linux Compose upgrade on ais-live, pytest 8 passed, one dependency warning. Route comparison 23/23 normal and 25/25 demo. Rego 8/8 including revocation and rule validity. Clean ais-qa6 (PORT=8081) tested with python tests/hotel_flow.py and python tests/policy_flow.py. Passed persisted creation, conflicting bookings, room occupancy, reassigned tasks, same-session shift denial, draft isolation, edit conflict, invalid interval and expected-result gate. The additional flows append data. Run fixed-count fixture tests first.

## Stage 7
Fresh ais-qa7, port 8082. python tests/governance_flow.py passed directory lookup, unauthorized denial, three review outcomes, blank justification rejection, duplicate closure rejection, scoped revocation and auditor-only referral with unchanged active version. sh tests/coverage.sh passed 27/27 and 29/29. python tests/swagger.py passed all five schemas and authenticated PAP execution. Existing realms upgraded using infra/upgrade_directory.py, temporary provisioning clients removed. QA migration initially failed due to script truncation, corrected and cleaned up.
python tests/ui_flows.py passed S1 publish/restore, S2 request/approval, S3 keep and S4 report creation via Playwright. Reviewed 30 screenshots of five screens across light/dark and EN/SK/RU at 1200x820. Transient notice retained old locale after switch. No horizontal overflow observed.

## Stage 8
Linux existing-volume upgrade to 002_outcomes confirmed with SELECT version_num FROM alembic_version in all three custom databases. The live audit DB retained 512 documents. tests/retry_flow.py on ais-qa7 simulated failure of the post-commit PEP finish call, observed the queued outcome, verified background drain and matched completed audit result. tests/session_flow.py passed live deep link to Rooms, denied reception access to audit and successful refresh with Playwright's browser clock advanced by 165 seconds. Server time and JWT verification unchanged.

## Stage 9
On ais-qa7 the inventory checked all 27 normal and 29 demo operations including body and response example validation. Live schema validation, Swagger rendering and authenticated PAP Try it out passed. Repeated tests/scenarios.py passed outages, SSO, IDOR, shift, grant expiry and revocation, publication and restoration. On fresh ais-qa9 (port 8083, both flags false), tests/normal_flow.py checked internal path isolation, absent developer docs and demo control, localized branded login and a real booking list. Three dark login screenshots reviewed. Contrast of the locale control was subsequently increased.

## Stage 10 regression checkpoint
Linux updated main instance pytest 15/15, including seven domain cases, seven browser cases and dictionary check across Vue files. One third-party deprecation warning. Repeated UI S1-S4, governance, policy and hotel scripts passed on the upgraded QA project with the new response schemas. Windows Docker Desktop was unavailable. No claim of platform verification outside Linux.
Fresh ais-qa10 demo realm. python tests/roles_flow.py verified duty must activate a role, manager impersonation denied, switching to housekeeping removes booking access, and same-role coverage ends on revocation. Explicit Playwright contexts allow two tabs in one session. pytest 15/15, opa test 11/11, live Swagger Try it out and route inventory passed.
