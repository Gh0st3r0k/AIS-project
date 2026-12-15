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

from pydantic import TypeAdapter

for route in app.routes:
    if route.name in ("docs", "schema", "docs_index"):
        continue
    for method in route.methods:
        spec = schema["paths"][route.path_format][method.lower()]
        assert spec["x-permission"] and "Required permission" in spec["description"]
        assert spec["operationId"] == route.operation_id
        response = spec["responses"]["200"]["content"]["application/json"]
        TypeAdapter(route.response_model).validate_python(response["example"])
        if route.body_field:
            body = spec["requestBody"]["content"]["application/json"]
            TypeAdapter(route.body_field.type_).validate_python(body["example"])
        assert all(
            spec["responses"][code]["description"]
            for code in ("401", "403", "404", "409", "503")
        )
print(service, env["DEMO"], len(actual), len(expected))
