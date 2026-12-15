"""Fresh demo realm only. Verify explicit activation, context re-evaluation and task delegation."""

from browser import login, origin, sync_playwright


def request(page, path, status=200, body=None):
    res = page.request.fetch(
        origin + "/api/" + path,
        data=body,
        headers=page.headers,
        method="POST" if body else "GET",
    )
    assert res.status == status, (path, res.status, status)
    return res.json()


with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path="/usr/bin/chromium", args=["--no-sandbox"]
    )
    p = login(browser, "duty", "hotel")
    booking = "hotel-api/records/booking/101"
    activate = "hotel-api/session/role"
    request(p, booking, 403)
    request(p, activate, 403, dict(role="manager"))
    p.locator("main button").filter(has_text="Reception").click()
    p.locator("article").first.wait_for()
    request(p, booking)
    p.locator("footer label select").select_option("housekeeping")
    p.get_by_role("heading", name="Cleaning").wait_for()
    request(p, booking, 403)
    print("role selection and unauthorized role denial passed")
    h = login(browser, "housekeeping", "hotel")
    task = "hotel-api/records/cleaning/102"
    request(h, task, 403)
    m = login(browser, "manager", "admin")
    a = h.context.new_page()
    a.headers = {}
    a.on(
        "request",
        lambda r: (
            a.headers.update(Authorization=r.headers["authorization"])
            if "/api/" in r.url and "authorization" in r.headers
            else None
        ),
    )
    a.goto(origin + "/admin/")
    a.locator("main input").first.wait_for()
    path = "pap-service/workflow"
    request(
        a,
        path,
        body=dict(
            action="request",
            reason="Cover second floor",
            seconds=120,
            id="102",
            rule=dict(
                resource="cleaning",
                role="housekeeping",
                action="read",
                effect="permit",
                condition="always",
            ),
        ),
    )
    number = len(request(m, "pap-service/registry")["grants"])
    request(m, path, body=dict(action="approve", number=number, kind="grant"))
    request(h, task)
    request(m, path, body=dict(action="revoke", number=number, kind="grant"))
    request(h, task, 403)
    print("same-role temporary delegation and revocation passed")
    guest = login(browser, "guest", "hotel")
    applicant = login(browser, "guest", "admin")
    request(
        applicant,
        path,
        body=dict(
            action="request",
            reason="Verify portal ownership",
            seconds=120,
            id="102",
            rule=dict(
                resource="stay",
                role="guest",
                action="read",
                effect="permit",
                condition="always",
            ),
        ),
    )
    number = len(request(m, "pap-service/registry")["grants"])
    request(m, path, body=dict(action="approve", number=number, kind="grant"))
    try:
        stays = "hotel-api/records/stay"
        request(guest, stays + "/102", 403)
        assert [row["id"] for row in request(guest, stays)] == ["101"]
    finally:
        request(m, path, body=dict(action="revoke", number=number, kind="grant"))
    print("approved grant cannot bypass portal ownership")
