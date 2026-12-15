"""Draft isolation, revision checks and test gate on a disposable deployment."""

from browser import login, origin, sync_playwright

with sync_playwright() as pw:
    p = login(
        pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"]),
        "policy",
        "admin",
    )
    base = origin + "/api/pap-service/"

    def command(action, status=200, **fields):
        response = p.request.post(
            base + "workflow", headers=p.headers, data=dict(action=action, **fields)
        )
        assert response.status == status, (action, response.status, status)
        return response.json()

    def registry():
        return p.request.get(base + "registry", headers=p.headers).json()

    original = registry()
    rule = dict(
        role="reception",
        resource="booking",
        action="read",
        effect="deny",
        condition="always",
    )
    command("draft", 422, rule=dict(rule, validFrom=30, validUntil=20))
    n = command("draft", rule=rule)["version"]
    key = registry()["versions"][n - 1]["rules"][-1]["key"]
    params = dict(rule=rule, editVersion=n, editRevision=1, replaceKey=key)
    command("draft", **params)
    command("draft", 409, **params)
    assert not command("simulate", number=n, rule=rule, expected=True)["passed"]
    command("submit", 409, number=n)
    assert command("simulate", number=n, rule=rule, expected=False)["passed"]
    command("submit", number=n)
    command("draft", 409, **dict(params, editRevision=2))
    assert registry()["active"] == original["active"]
    print("draft isolation, validation, revision and expected case gate passed")
