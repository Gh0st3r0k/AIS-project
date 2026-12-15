# Acceptance plan

Stages 0–5 established the EA mapping, Compose deployment, shared login, authorization path and initial hotel and governance workflows. The checkpoints below supersede the early gap list. See TESTS for commands and STATE for remaining work.

| Stage | Acceptance | Evidence and remaining checks |
|---|---|---|
| 6 | Persist H1–H4 under OPA checks, gate S1 publication and limit S2 grants | Linux workflows passed. Guest portal is limited to the owner's booking view. Further exercise concurrent edits and expired approvals. |
| 7 | Review IAM, assignments, grants and candidate policies, record justified outcomes and independent findings | S3 and S4 passed, including digest lookup and integration owner separation. Historical rules require an archived digest. Review retention and reporting beyond the latest 100 decisions. |
| 8 | Migrate existing stores, isolate services, fail closed, revalidate sessions and recover write outcomes | Existing volumes, outages, retry, live IAM changes and token renewal tested. Cross-service atomicity and read outcome delivery remain limited. |
| 9 | Render both applications and login in three languages, support themes, document all routes | Representative review and schema checks passed. Complete accessibility, dynamic localization and endpoint-specific documentation review remain. |
| 10 | Run deployment, unit, policy, API and browser checks, preserve reproducible demo | Linux evidence in TESTS. Windows Docker Desktop untested. Repeat on Windows before claiming compatibility. |
