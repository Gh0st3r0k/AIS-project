[x] 0 Extract EA and PDF and establish context
[ ] 1 Clean Compose build, migrations, persistent seed, PKCE login, Policies screenshots
[x] 2 AuthZEN H1 allow/deny and audit, IDOR, 401/403/503 and outage tests
[ ] 3 H1-H4 persisted operations and S1-S3 including simulator, rollback, revocation
[ ] 4 S4 trace, protected demo, SSO switching/logout, five Swagger schemas 100% in both modes, EN/SK/RU and theme persistence
[ ] 5 Playwright scenarios, pytest, Rego, typecheck, restart, screenshots and operator docs
Stage 1 login and registry passed, see TESTS for gaps.

Stage 3 partial. Status changes tested for H1-H3, H4 ownership passed. Expand domain fields, assignment and creation workflows. S1 add draft revisions, scoped tests, comparisons and validity. S2 verify live expiry. S3 implement scoped reviews, rights evidence, outcomes and referrals.
Stage 4 partial. Decision timeline and developer docs operational. Add findings, IAM registry, health, full localization and role-aware entry. Improve OpenAPI examples and contracts.
Stage 5 partial. See TESTS for exact coverage. Rerun after changes.

[ ] 6 Hotel creation, editing, reservation occupancy, roster and assignment path tested. S1 rule revisions and S2 expiry covered. Remaining checks include full UI E2E, broader guest self-service, permissions across changed roles and grant scopes.
[ ] 7 IAM, scoped reviews, audit reports, operational views
[ ] 8 Migrations, isolation, reliable outcomes and concurrency
[ ] 9 Localization, documentation quality, branded login and browser evidence
[ ] 10 Final acceptance and portability
7 partial. Scoped IAM review and audit reports verified. Explicit role activation, delegation, full historical snapshot reconstruction and complete service inventory still open.
8 partial. Alembic and outcome retry verified. Remaining risks include cross-service changes during a decision and untested live IAM role reassignment.
9 partial. All routes, typed examples, theme and three languages tested on representative views. Dynamic text, accessibility and endpoint-specific error review remain.
10 regression passed on Linux for implemented flows. See remaining acceptance limitations in STATE.
7 role activation and same-role task coverage verified. Live IAM assignment changes still need an independent check.
