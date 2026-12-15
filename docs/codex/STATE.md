# Runnable checkpoint

Use branch feature/dynamic-authorization-prototype. Identify the exact checkpoint with `git log -1 --oneline`. The source model, PDF, LICENSE and original brief are unchanged. Keep all existing volumes and the private .env.

This cloud runs ais-live on localhost:8080 with DEMO=true and DOCS=true. Use `docker compose -f compose.yaml -f compose.ca.yaml up --build -d` with the local BUILD_CA_FILE secret here. Without the cloud proxy use `docker compose up --build -d`. Restart gateway after upstream recreation and pdp-opa after changing mounted rules. Use /admin/, /hotel/ and /developer/. See README for normal mode, realm upgrades and test order.

## Current implementation

- H1 bookings, profiles, room occupancy, staffing and housekeeping, H2 invoices and simulated settlements, H3 incidents and H4 read-only own stays use persisted hotel state. Entry and record permissions are separate OPA decisions. Navigation hints are evaluated on session load. Reload after role or policy changes to update menus. Access checks use current IAM data on every request.
- S1 structured drafts, probes, approval, activation and rollback. S2 scoped temporary grants and same-role task coverage. S3 scoped IAM, assignment, shift and rule evidence with justified decisions. S4 correlated traces, archived rule bundles, reports and referrals. The it role has a separate service and catalog view.
- Alembic adopts existing JSONB state. Protected writes queue outcomes transactionally. Audit decisions precede enforcement. Missing outcomes remain unknown. Both browser APIs have authenticated Swagger checks.

## Continuation

1. Use a separate fresh Compose project for destructive or fixture-changing tests. Follow README and TESTS. New realm imports add duty and localized login defaults. Existing realms are preserved. Walk-in profiles have no automatic Keycloak account. The prototype bounds each module to 30 records.
2. Next test a publication racing a hotel edit across services. tests/concurrency_flow.py covers competing drafts, competing room edits, unknown workflow actions and forged fields. Hotel revision checks and database locks do not serialize changes in IAM or PAP with a hotel commit. Read and demo shift acknowledgements are best effort.
3. Review audit pagination in services/main.py and web/App.vue. The UI filters the latest 100 decisions. Archives start with digest capture. Never reconstruct missing history from today's policies.
4. Finish dynamic value and accessibility review, especially credential errors and mobile forms. Inspect nested evidence contracts and status codes in services/documentation.py. Rerun tests/coverage.sh and tests/swagger.py, then check Windows Docker Desktop. No Windows verification yet.
