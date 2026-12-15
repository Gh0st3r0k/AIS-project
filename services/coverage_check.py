"""Run inside each API image. Only the two documentation handlers are excluded."""

from main import app, service, env
from fastapi.routing import APIRoute

schema = app.openapi()
expected = set()
for r in app.routes:
    if r.name in ("docs", "schema", "docs_index"):
        continue
    assert isinstance(r, APIRoute), r
    expected.update((r.path_format, m.lower()) for m in r.methods)
actual = set()
ids = set()
for path, methods in schema["paths"].items():
    for method, operation in methods.items():
        actual.add((path, method))
        assert operation["operationId"] not in ids
        ids.add(operation["operationId"])
        assert operation["summary"] and operation["description"] and operation["tags"]
        assert operation["responses"]["200"]["content"]["application/json"]["schema"]
        if path != "/health":
            assert operation["security"]
            assert {"401", "403", "503"} <= operation["responses"].keys()
assert actual == expected and actual, actual ^ expected
print(service, env["DEMO"], len(actual), len(expected))
