0 passed on Linux: file AIS_DA.qea, Python sqlite3 immutable read-only inventory, pdftotext and pdftoppm page 36 inspected. H1-H4 S1-S4 and stages 1–5 untested.
1 Linux docker compose build/up (cloud CA secret), python tests/browser.py passed. Inspected English light and Russian dark registry, 1200x820. Missing migration tooling and full navigation.
2 Linux python tests/scenarios.py passed on demo instance including 401, guest IDOR, SSO switching, 503 unchanged revision under stopped audit and OPA, context deny, grant activation/revoke, publication, rollback and correlated blocked trace. docker compose run --rm --no-deps pdp-opa test /rules passed 6/6.

## HTTP route inventory

Run sh tests/coverage.sh in a running Compose project. Imports the application per mode, compares APIRoute methods and paths to OpenAPI, checks IDs, metadata, success schema, security and common errors. Fails on unknown mounts. Excludes schema, Swagger viewer and developer index only. No custom HEAD or OPTIONS.

| Service | DEMO=false | DEMO=true |
|---|---|---|
| hotel-api | 9/9 100% | 10/10 100% |
| pap-service | 15/15 100% | 16/16 100% |
| pip-service | 2/2 100% | 2/2 100% |
| audit-service | 4/4 100% | 4/4 100% |
| authorization-service | 3/3 100% | 3/3 100% |
| Total | 33/33 100% | 35/35 100% |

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

## Linux verification before stabilization

Use the README test order and separate QA projects. The route inventory above supersedes historical counts.

| Area | Result | Evidence |
|---|---|---|
| Compose and runtime | Pass | ais-live config --quiet, rebuild with compose.ca.yaml, both Vue type checks and production builds, 11 running services, seven healthy checks, only 127.0.0.1:8080 published |
| H1–H4 and translations | Pass for tested cases | python -m pytest -q tests on ais-live, 15 passed and one dependency warning. hotel_flow.py on ais-qa10 exercised occupancy, assignment and shifts. |
| OPA, role activation and delegation | Pass | docker compose run --rm --no-deps pdp-opa test /rules, 13/13. roles_flow.py on ais-qa10 confirmed activation, same-role coverage and revocation. An approved grant on stay 102 still yielded 403 for guest and the list contained only 101. |
| IAM and SSO | Pass | iam_flow.py on ais-qa10 removed then restored the last assigned role. Same bearer returned 200, 403, 200. Temporary provisioning client removed. session_flow.py passed deep links, denial and renewal. |
| S1–S4 browser | Pass | ui_flows.py on ais-qa7 and ais-qa10. Repeated 30 screenshots of five screens across en/sk/ru and both themes. Rechecked a six-screen sample. policy_flow.py confirmed expected-result gate and invalid interval rejection. |
| S3 and S4 evidence | Pass | governance_flow.py exercised scoped assignment IDs, three resolution paths, audit referral, unchanged active policy, SHA-256 match of historical bundle, unauthorized access and IT separation. |
| Recovery and concurrency | Pass for tested cases | retry_flow.py recovered a committed write. concurrency_flow.py on ais-qa10 rejected forged fields and an unknown action with 422. Simultaneous draft edits and room edits each returned 200 and 409 with one revision increment. |
| Swagger | Pass | tests/coverage.sh compared both modes on five services. tests/swagger.py validated five live schemas and rendered all operations. Authenticated Try it out returned 200 for PAP registry and hotel session. |
| Normal mode | Pass | Rebuilt ais-qa9 with DEMO=false DOCS=false. normal_flow.py verified localized login, real bookings, disabled controls and internal isolation. Both flags must be set explicitly if the local .env enables them. |
| Portability and accessibility | Partial | Linux only. Windows and exhaustive accessibility and dynamic text checks remain unverified. |
| Dependency failures and trace | Pass | scenarios.py on ais-qa10 returned 503 without mutation during OPA and audit outages. The error trace recorded the failed OPA step followed by the audit write and a null outcome. A subsequent permit had a completed outcome. Deny had a blocked outcome. SSO, expiry, revocation, publication and rollback passed. |

## Final stabilization on ais-qa-accept

Fresh isolated Linux project on localhost:8092 with the CA overlay. The owner project and volumes were not used for tests. The guide credential generator was run in a separate empty directory. Both Vue builds and type checks passed.

| Check | Evidence |
|---|---|
| Baseline and sessions | normal_flow.py passed with DEMO and DOCS false. With both enabled, pytest 15/15 (one dependency warning), OPA 14/14. session_flow.py, roles_flow.py, retry_flow.py and iam_flow.py passed. Same-token access 200 → 403 → 200, temporary administrator removed. |
| Publication while writing | publication_race.py paused the actual hotel command after its remote permit. PAP published v2. Room 101 remained at revision 5, v1 permit ended in conflict (409), v2 deny ended blocked (403). Verified both audit UUIDs and restored the original rules. concurrency_flow.py passed simultaneous draft and room writes. |
| History and visibility | pagination_flow.py created 31 rooms and verified 25+6 distinct matches, browser paging, guest2 receiving only #102 with visible total 1, hidden search total 0 and size 101 rejected. Filtered an event beyond the first 100 and attached a finding by UUID. |
| H1–H4 and S1–S4 | hotel_flow.py, policy_flow.py, governance_flow.py and ui_flows.py passed. An initial scenarios.py run encountered a still-valid grant from ui_flows.py. Added targeted cleanup to ui_flows.py and reran both in order. All four UI scenarios and subsequent outage, trace, SSO, expiry, revocation and rollback checks passed. |
| Contracts | sh tests/coverage.sh passed current inventory above in both modes. swagger.py passed five schemas, rendering and authenticated hotel session and PAP registry. Browser Swagger guest GET stay/101 returned 200, stay/102 returned 403. Trace stages, evidence and outcomes now have dedicated schemas. |
| Manuals | Chromium walkthroughs exercised profile, room, booking, simulated settlement, incident, policy expectation, publication and restoration, shift change, approval, revocation, delegation, review, trace, finding and Swagger. Captured and inspected 13 numbered screenshots. Audit at 375×800 passed EN/SK/RU × light/dark/system overflow checks and Tab focus. No Windows host, exhaustive WCAG audit or independent teacher assessment. |

Release 5042cd6 matches teacher 1d2142e for runtime, tests, configuration and images. Exported teacher to an empty folder, ran the credential command and docker compose config --quiet, verified 11 services and all 13 README image references. Teacher contains one Markdown document and no EA or internal planning files.

## Teacher scenario revision

On isolated ais-qa-accept, Chromium and API checks confirmed duty booking/101 with a fixed token (200, 403, 200, then 401 on logout), reception2 shift (403, 200, 403), stale finance and technician updates (403 and unchanged records, successful writes after restoration), and transfer of stay 101 (guest 200/403/200 and guest2 403/200/403). Approved off-shift booking/101 read returned 200 before publication, 403 under explicit deny, 200 after restoration. Review revocation produced 403/200/403/200 through the final shift restoration. The finance audit pair shared version 13 and digest with shift false/true and blocked/completed outcomes. Finding and task 102 reassignment checks passed. Prior expiry and delegation evidence remains applicable. Both Slovak copies have ten account-specific cases, ten empty assessment rows and 17 linked images. No independent teacher verdict recorded.
