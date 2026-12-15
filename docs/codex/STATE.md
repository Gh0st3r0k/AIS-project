# Runnable checkpoint

Branch feature/dynamic-authorization-prototype, base 680c104. Local changes only. EA, PDF, LICENSE and brief untouched.
Stage 0 complete. Stage 1 partial. Stage 2 vertical slice verified. Stages 3–5 partial, see PLAN and TESTS.
Linux cloud project ais-live uses ignored .env with DEMO=true DOCS=true and BUILD_CA_FILE set. Earlier stopped test project ais-project retained. Never reuse that older realm (missing live role mapping). No credentials in tracked files.
Start from repository root with docker compose -f compose.yaml -f compose.ca.yaml up --build -d in this cloud or docker compose up --build -d without a TLS inspection proxy. Restart gateway after upstream recreation if Nginx retains old addresses. Use localhost:8080/admin/ and /hotel/. See README and docs/DEMO.md.
Confirmed registry and hotel logins, SSO switching and logout, status mutations, guest filtering, outage denial, protected shift, temporary grants, lifecycle, timeline, OpenAPI inventory and Try it out. See TESTS for exact versions and gaps.
Implementation limits:
- One shared FastAPI image with conditional service routes. SQLAlchemy JSONB documents and idempotent initialization, no Alembic migration revisions. Single shared bridge. PEP and PAP state changes can race. Limited outcome recovery.
- Fixed two rows per module, no creation, guest directory, assignment editing, dashboard or full department data. No explicit role activation or delegation. Entry and navigation need role-aware denial handling.
- Editor appends one rule per draft. No in-place editing, dates, comparison or expected-result suite beyond two submit probes. Review is a note only, no IAM directory, base rights, scoped remediation or findings. Trace covers enforcement, not a simulator timeline. No deployable completeness claim.
- Login uses stock Keycloak theme. EN/SK/RU dictionaries and themes present but not exhaustive. Developer schemas cover routes, contract detail unfinished.
Next:
1. Extend hotel data, PIP facts and typed mutations with tests/test_hotel.py. Preserve ownership and bounded per-row checks.
2. Finish S1 builder, S3 review and S4 evidence workflows against PDF pages 13–14. Add scoped IAM read access and policy history links.
3. Complete typed API examples, localized UX, readiness, tests and screenshots. Rerun tests/coverage.sh and tests/scenarios.py only on disposable demo data (stops OPA/audit).
Checkpoint verification: pytest 8/8, Rego 6/6, live scenarios including expiry and Swagger passed. Inventory 22/22 off and 24/24 on. See TESTS for gaps. Identify checkpoint via git log -1.

Stage 6 supersedes the fixed-row and append-only editor limitations above. Hotel uses up to 30 rows/module. Walk-ins lack IAM linkage. Reversible simulated statuses, shifts and reassignment are persisted. Draft editing, comparisons, dates, saved test probes and grant history exist. Next prioritize IAM and scoped review, then S4 reports. abc277d published to origin feature branch.

Stage 7 supersedes review-note limitation. Directory client configured in live and clean QA realms. New governance.py handles scoped evidence and reports. Reviews cover candidate roles/rules and grants, not an inventory of actual task assignments. Staff delegation and explicit multi-role activation remain. Next implement migrations and durable outcomes, then UI/API quality and final checks.
Stage 8 installed migrations, segmented Docker networks, outcome retry and deep-link allowlisting. See ARCHITECTURE and TESTS. Stage 9 next. Use docs API checks and rerun browser suites.
Stage 9 added branded login, typed responses and example checks. Fresh realm tests passed. Existing realm localization settings persist. Next run final integration and acceptance review.
Stage 10 regression passed on Linux including repeated Playwright S1–S4, pytest 15/15. Remaining feature gaps tracked above.
Role checkpoint adds POST session/role to both PEPs. Fresh realm user duty has two roles. Session-scoped selection is checked against live UserInfo. Tests 15 pytest, 11 Rego, route coverage 29/29 and 31/31.
