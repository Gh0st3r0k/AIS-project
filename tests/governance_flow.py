"""Approval, evidence, scoped remediation and read-only findings with real OIDC sessions."""

from browser import login, origin, sync_playwright


def request(p, path, data=None, status=200):
    response = p.request.fetch(
        origin + "/api/pap-service/" + path,
        headers=p.headers,
        method="POST" if data else "GET",
        data=data,
    )
    assert response.status == status, (path, response.status, status)
    return response.json()


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    manager = login(b, "manager", "admin")
    auditor = login(b, "auditor", "admin")
    employee = login(b, "reception", "admin")
    it = login(b, "it", "admin")
    assert request(it, "services")["services"]["hotel-api"]
    request(it, "governance", status=403)
    overview = request(manager, "governance")
    snapshot = request(
        manager, "reviews", dict(subject="housekeeping", resource="cleaning")
    )
    assert "101" in snapshot["assignment"]["ids"]
    request(
        manager,
        "reviews/" + snapshot["id"],
        dict(outcome="keep", justification="Task ownership confirmed"),
    )
    assert any(
        p["username"] == "reception" and "reception" in p["roles"]
        for p in overview["users"]
    )
    request(employee, "governance", status=403)
    scope = dict(subject="reception", resource="booking")
    request(auditor, "reviews", scope, 403)
    rule = dict(
        role="reception",
        resource="booking",
        action="read",
        effect="permit",
        condition="always",
    )
    request(
        employee,
        "workflow",
        dict(action="request", reason="Review exercise", rule=rule, seconds=300),
    )
    n = len(request(manager, "registry")["grants"])
    request(manager, "workflow", dict(action="approve", number=n, kind="grant"))
    for outcome in ["keep", "change", "revoke"]:
        review = request(manager, "reviews", scope)
        assert review["rules"] and review["grants"][-1]["number"] == n
        url = "reviews/" + review["id"]
        decision = dict(outcome=outcome, justification="Validated assignment")
        request(manager, url, dict(decision, justification=" "), 422)
        if outcome == "revoke":
            decision["grant"] = n
        resolved = request(manager, url, decision)
        assert resolved["resolution"]["outcome"] == outcome
        request(manager, url, decision, 409)
    assert request(employee, "workflow")[-1]["status"] == "revoked"
    event = next(e for e in request(auditor, "events") if e["result"] == "deny")
    report = dict(
        decision=event["id"],
        finding="Denied operation",
        recommendation="Inspect scope",
        refer="reviews",
    )
    request(manager, "findings", report, 403)
    finding = request(auditor, "findings", report)
    import hashlib, json

    digest = event["evidence"]["hash"]
    bundle = request(auditor, "bundles/" + digest)
    assert (
        hashlib.sha256(json.dumps(bundle, sort_keys=True).encode()).hexdigest()
        == digest
    )
    request(employee, "bundles/" + digest, status=403)
    assert finding["evidence"]["id"] == event["id"]
    assert request(auditor, "governance")["reports"][-1]["finding"] == report["finding"]
    assert request(manager, "registry")["active"] == overview["version"]
    print("directory, reviews, justification, revocation and evidence referral passed")
