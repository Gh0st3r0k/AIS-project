# Acceptance plan

Stages 0–5 established the EA mapping, Compose deployment, shared login, authorization path and initial hotel and governance workflows. The checkpoints below supersede the early gap list. See TESTS for commands and STATE for remaining work.

| Stage | Acceptance | Evidence and remaining checks |
|---|---|---|
| 6 | Persist H1–H4 under OPA checks, gate S1 publication and limit S2 grants | Linux workflows passed. Guest portal is limited to the owner's booking view. Conflicting writes, expiry and authorization before pagination tested. |
| 7 | Review IAM, assignments, grants and candidate policies, record justified outcomes and independent findings | S3 and S4 passed, including digest lookup and integration owner separation. Historical rules require an archived digest. Stored history paging, search and historical referrals passed. |
| 8 | Migrate existing stores, isolate services, fail closed, revalidate sessions and recover write outcomes | Existing volumes, outages, retry, live IAM changes and token renewal tested. Cross-service atomicity and read outcome delivery remain limited. |
| 9 | Render both applications and login in three languages, support themes, document all routes | Representative review and schema checks passed. Complete accessibility, dynamic localization and endpoint-specific documentation review remain. |
| 10 | Run deployment, unit, policy, API and browser checks, preserve reproducible demo | Linux evidence in TESTS. Windows Docker Desktop untested. Repeat on Windows before claiming compatibility. |

## Owner acceptance

- [x] Compare H1–H4 and S1–S4 with the EA mapping and original security and acceptance sections. Keep the four systems in a modular hotel backend, read-only H4, and simulated payments.
- [x] Exercise interleaved publication and hotel modification. Record the remaining commit window.
- [x] Remove the 30-row and recent-100 limits. Verify visible counts, paging and historical referrals on isolated data.
- [x] Check UI flows, Swagger examples, scoped sessions, clean Linux startup, Slovak and Russian walkthroughs and real screenshots.
- [ ] Independent teacher and owner sign-off. Windows and comprehensive accessibility testing remain outstanding.

- [x] Refocus the Slovak teacher tests on access changes, with exact accounts, controls, before/after checks, restoration and an empty assessment table.
