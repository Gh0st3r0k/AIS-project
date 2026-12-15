# Local API

Enable DOCS=true and recreate services. Open http://localhost:8080/developer/ for links. Each service has /developer/{service}/docs and /developer/{service}/schema. Documentation is local developer access, independent of demo controls. Disable it outside development.

For Try it out use Authorize with a short-lived access token from the corresponding signed-in browser request (developer tools, Network, Authorization, omit Bearer). Never share tokens or save them. Use hotel for GET /api/hotel-api/records/booking and admin as policy for GET /api/pap-service/registry. Internal paths cannot be called through the gateway. To check a service-authenticated snapshot from a trusted process run:

```sh
docker compose exec authorization-service python -c "import main; print(main.remote('pap-service','/snapshot','SNAPSHOT')['version'])"
```

AuthZEN core evaluation only. POST /access/v1/evaluation requires X-Service and a live X-Session access token. Subject type user and username ID, resource type and record ID, action name and context.at Unix seconds. A valid rejection is a 200 response with decision false, errors are separate. No certification claim. See [coverage](codex/TESTS.md).

Vendor interfaces: [Keycloak OIDC](https://www.keycloak.org/securing-apps/oidc-layers), [OPA REST](https://www.openpolicyagent.org/docs/rest-api), [PostgreSQL](https://www.postgresql.org/docs/18/), [Nginx](https://nginx.org/en/docs/).

## Contract checks

The documentation flag is explicit local developer mode. It permits schema inspection, not application access. Authenticate separately with a matching client token. Internal calls use X-Service with a caller-specific secret and the PEP also forwards X-Session for evaluation. Gateway drops these headers.

Each included operation has a stable service-prefixed ID, a permission extension, synthetic success example and a request example when applicable. Run `sh tests/coverage.sh` to compare methods and paths and validate examples against response and request models in both modes. Run `python tests/swagger.py` with DOCS enabled to validate rendered schemas and exercise authenticated access. See docs/codex/TESTS.md for counts and remaining gaps.

Hotel records use IDs 101 and above. To create a room POST /api/hotel-api/records/room/new with {"details":{"kind":"room","name":"Garden suite","capacity":2},"revision":0}. Reuse the returned ID and revision on edits. A stale revision yields 409. Booking dates use ISO calendar dates with an exclusive departure. Amounts use integer euro cents. Role-restricted lists contain only authorized rows. Reviews and findings use separate endpoints under /api/pap-service. The audit feed is bounded to the latest 100 decisions. Report evidence persists beyond that window.
