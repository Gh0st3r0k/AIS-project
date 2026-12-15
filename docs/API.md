# Local API

Enable DOCS=true and recreate services. Open http://localhost:8080/developer/ for links. Each service has /developer/{service}/docs and /developer/{service}/schema. Documentation is local developer access, independent of demo controls. Disable it outside development.

For Try it out use Authorize with a short-lived access token from the corresponding signed-in browser request (developer tools, Network, Authorization, omit Bearer). Never share tokens or save them. Use hotel for GET /api/hotel-api/records/booking and admin as policy for GET /api/pap-service/registry. Internal paths cannot be called through the gateway. To check a service-authenticated snapshot from a trusted process run:

```sh
docker compose exec authorization-service python -c "import main; print(main.remote('pap-service','/snapshot','SNAPSHOT')['version'])"
```

AuthZEN core evaluation only. POST /access/v1/evaluation requires X-Service and a live X-Session access token. Subject type user and username ID, resource type and record ID, action name and context.at Unix seconds. A valid rejection is a 200 response with decision false, errors are separate. No certification claim. See [coverage](codex/TESTS.md).

Vendor interfaces: [Keycloak OIDC](https://www.keycloak.org/securing-apps/oidc-layers), [OPA REST](https://www.openpolicyagent.org/docs/rest-api), [PostgreSQL](https://www.postgresql.org/docs/18/), [Nginx](https://nginx.org/en/docs/).
