"""Integration suite for a disposable demo instance. Creates history and interrupts two services."""

from browser import login, origin, sync_playwright
import subprocess, time


def call(page, path, status=200, body=None, method=None):
    url = (
        origin
        + "/api/"
        + ("hotel-api/" if path.startswith("records") else "pap-service/")
        + path
    )
    res = page.request.fetch(
        url,
        method=method or ("POST" if body else "GET"),
        headers=page.headers,
        data=body,
    )
    assert res.status == status, (path, res.status, status)
    return res.json()


with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path="/usr/bin/chromium", args=["--no-sandbox"]
    )
    h = login(browser, "reception", "hotel")
    booking = "records/booking/101"
    row = call(h, booking)
    assert h.request.get(origin + "/api/hotel-api/" + booking).status == 401
    assert h.request.get(origin + "/snapshot").status == 404
    assert h.request.get(origin + "/api/pap-service/snapshot").status == 404
    outage_start = time.time()
    for dependency in ("pdp-opa", "audit-service"):
        subprocess.run(["docker", "compose", "stop", dependency], check=True)
        try:
            call(
                h, booking, 503, dict(status="arrived", revision=row["revision"]), "PUT"
            )
        finally:
            subprocess.run(["docker", "compose", "start", dependency], check=True)
            time.sleep(3)
        assert call(h, booking) == row
    print("outages passed")
    guest = login(browser, "guest", "hotel")
    assert len(call(guest, "records/stay")) == 1
    call(guest, "records/stay/102", 403)
    h.locator("a").click()
    h.locator("aside").wait_for()
    h.wait_for_timeout(800)
    req = h.headers.copy()
    h.locator("a").click()
    h.locator("article").first.wait_for()
    hotel = h.headers.copy()
    print("SSO passed")
    manager = login(browser, "manager", "admin")
    traces = [
        e
        for e in call(manager, "events")
        if e["timestamp"] >= outage_start
        and e["resource"] == "booking/101"
        and e["user"] == "reception"
    ]
    error = next(
        e for e in traces if e["result"] == "error" and e["action"] == "update"
    )
    assert error["end"] is None
    assert error["stages"][-2]["name"] == "opa" and error["stages"][-2]["failed"]
    assert error["stages"][-1]["name"] == "audit"
    assert any(
        e["result"] == "permit" and e["end"]["outcome"] == "completed" for e in traces
    )
    print("error trace, unknown outcome and completed permit passed")
    policy = login(browser, "policy", "admin")
    demo = login(browser, "demo", "admin")
    call(manager, "demo/false", 403, {"active": False})
    demo.locator("main button").last.click()
    demo.locator("main p").filter(has_text="Completed").wait_for()
    try:
        call(h, booking, 403)
        assert call(h, "records/booking") == []
        h.headers = req
        rule = dict(
            role="reception",
            resource="booking",
            action="read",
            effect="deny",
            condition="always",
        )
        call(
            h,
            "workflow",
            body=dict(action="request", reason="Coverage", seconds=60, rule=rule),
        )
        h.headers = hotel
        n = len(call(manager, "registry")["grants"])
        grant = dict(kind="grant", number=n)
        call(manager, "workflow", body=dict(action="approve", **grant))
        call(h, booking)
        call(manager, "workflow", body=dict(action="revoke", **grant))
        call(h, booking, 403)
        h.headers = req
        call(
            h,
            "workflow",
            body=dict(action="request", reason="Expiry", seconds=12, rule=rule),
        )
        h.headers = hotel
        grant["number"] += 1
        call(manager, "workflow", body=dict(action="approve", **grant))
        call(h, booking)
        time.sleep(13)
        call(h, booking, 403)
    finally:
        call(demo, "demo/true", body={"active": True})
    print("context and grants passed")
    initial = call(policy, "registry")["active"]
    call(policy, "workflow", body=dict(action="draft", rule=rule))
    n = len(call(policy, "registry")["versions"])
    call(h, booking)
    call(policy, "workflow", body=dict(action="submit", number=n))
    call(policy, "workflow", 403, dict(action="approve", number=n))
    call(manager, "workflow", body=dict(action="approve", number=n))
    call(policy, "workflow", body=dict(action="publish", number=n))
    try:
        did = call(h, booking, 403)["detail"]
    finally:
        call(policy, "workflow", body=dict(action="rollback", number=initial))
    call(h, booking)
    call(
        manager, "workflow", body=dict(action="review", reason="Review reception shift")
    )
    trace = next(e for e in call(manager, "events") if e["id"] == did)
    assert trace["end"]["outcome"] == "blocked" and trace["evidence"]["matched"]
    print("publication rollback trace passed")
