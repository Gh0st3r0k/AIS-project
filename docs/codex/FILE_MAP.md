compose.yaml orchestrates infra/, services/, policies/ and shared web/ builds. tests/ holds verification.

- services/main.py selects one service from SERVICE. Search by route decorator or function name. seed.py defines fixture records, rule catalog and immutable control permissions.
- services/coverage_check.py runs via tests/coverage.sh. tests/browser.py handles direct Chromium login. tests/scenarios.py changes live policy history.
- web/App.vue holds navigation, tables, editor and trace. web/main.ts initializes SSO and translations from words.txt. style.css defines theme tokens.
- infra/realm.json provisions clients and current_roles UserInfo mapping. infra/init.sh owns database initialization. gateway.conf limits routes.
- compose.ca.yaml optionally mounts a trusted CA bundle for dependency installation.

services/hotel.py owns field contracts, occupancy, scheduling and assignment invariants. web/HotelRecords.vue renders hotel records, status counts and typed forms. tests/hotel_flow.py and tests/policy_flow.py append records in isolated projects.
