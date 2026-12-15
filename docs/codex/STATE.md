# Runnable checkpoint

Release branch main advances the feature checkpoint c9f4357. Branch teacher is a separate source distribution with the Slovak manual in README.md. Identify the exact checkpoint with `git log -1 --oneline`. The source model, PDF, LICENSE and original brief are unchanged. Keep all existing volumes and the private .env.

The existing owner deployment ais-live was not upgraded during acceptance. It uses the original stack on localhost:8080 with DEMO=true and DOCS=true. Use `docker compose -f compose.yaml -f compose.ca.yaml up --build -d` with the local BUILD_CA_FILE secret here. Without the cloud proxy use `docker compose up --build -d`. Restart gateway after upstream recreation and pdp-opa after changing mounted rules. Use /admin/, /hotel/ and /developer/. See README for normal mode, realm upgrades and test order.

## Current implementation

- H1 bookings, profiles, room occupancy, staffing and housekeeping, H2 invoices and simulated settlements, H3 incidents and H4 read-only own stays use persisted hotel state. Entry and record permissions are separate OPA decisions. Navigation hints are evaluated on session load. Reload after role or policy changes to update menus. Access checks use current IAM data on every request.
- S1 structured drafts, probes, approval, activation and rollback. S2 scoped temporary grants and same-role task coverage. S3 scoped IAM, assignment, shift and rule evidence with justified decisions. S4 correlated traces, archived rule bundles, reports and referrals. The it role has a separate service and catalog view.
- Alembic adopts existing JSONB state. Protected writes queue outcomes transactionally. Audit decisions precede enforcement. Missing outcomes remain unknown. Both browser APIs have authenticated Swagger checks.

## Acceptance handoff

The isolated Linux ais-qa-accept project used port 8092, initially with both switches off, then with both enabled. Do not run mutation, outage or IAM suites on the owner deployment. Follow README for test order. See MANUAL_TESTING_RU.md and DEMONSTRATION_SCENARIOS_SK.md in docs.

The 30-record cap is removed. OPA evaluates a module ownership map once per list request. Search, totals and slicing follow the permitted IDs. The whole module is still processed in memory and IDs use the existing six-digit schema. Audit reads page all matching stored records. Older unarchived policies remain unavailable. Read and demo shift acknowledgements are best effort.

Hotel writes compare the evaluated policy and grant stamp under the hotel lock before persistence. No atomic transaction spans PAP, IAM and hotel. See ARCHITECTURE and TESTS. New walk-in profiles have no automatic Keycloak account. Existing realms preserve their accounts and settings. Windows and exhaustive accessibility, dynamic localization and documentation quality review remain unverified.

Verified application and guide commit on main: 5042cd6165693e704acc8b22828a20a9b0b1d72a. Independent teacher snapshot: 1d2142e47f939a5cea25c8d44fb7355379c0018a. Resolve the release metadata commit with `git log -1 --format=%H -- docs/codex/STATE.md`.

Teacher revision supersedes the initial distribution guide. TC-01–TC-10 in the Slovak manual now test dynamic authorization. The owner guide retains its operational walkthrough. Runtime code and deployment files are unchanged.
