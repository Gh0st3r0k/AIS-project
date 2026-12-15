"""Run in a disposable QA realm. Leaves one unpublished draft and one synthetic room."""

from browser import login, origin, sync_playwright


def compete(page, url, body):
    statuses = page.evaluate(
        """async ([url, headers, body]) => Promise.all([0,1].map(async () =>
          (await fetch(url, {method: "POST", headers: {...headers, "Content-Type":"application/json"},
                             body: JSON.stringify(body)})).status))""",
        [url, page.headers, body],
    )
    assert sorted(statuses) == [200, 409], statuses


with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path="/usr/bin/chromium", args=["--no-sandbox"]
    )
    author = login(browser, "policy", "admin")
    flow = origin + "/api/pap-service/workflow"
    for invalid in [
        dict(action="unknown"),
        dict(action="draft", subject="manager", context={"shift": True}),
    ]:
        assert (
            author.request.post(flow, headers=author.headers, data=invalid).status
            == 422
        )
    rule = dict(
        role="reception",
        resource="booking",
        action="read",
        condition="always",
        effect="deny",
    )
    draft = dict(action="draft", rule=rule)
    response = author.request.post(flow, headers=author.headers, data=draft)
    assert response.ok
    version = response.json()["version"]
    compete(author, flow, dict(draft, editVersion=version, editRevision=1))
    registry = author.request.get(
        origin + "/api/pap-service/registry", headers=author.headers
    ).json()
    assert (
        registry["versions"][version - 1]["revision"] == 2
        and registry["active"] != version
    )
    employee = login(browser, "reception", "hotel")
    rooms = origin + "/api/hotel-api/records/room/"
    details = dict(kind="room", name="Concurrency test", capacity=1)
    response = employee.request.post(
        rooms + "new", headers=employee.headers, data=dict(details=details)
    )
    assert response.ok
    room = response.json()
    endpoint = rooms + room["id"]
    edit = dict(details=dict(details, capacity=2), revision=room["revision"])
    assert (
        employee.request.post(
            endpoint,
            headers=employee.headers,
            data=dict(edit, roles=["manager"], shift=True),
        ).status
        == 422
    )
    compete(employee, endpoint, edit)
    stored = employee.request.get(endpoint, headers=employee.headers).json()
    assert (
        stored["revision"] == room["revision"] + 1
        and stored["details"]["capacity"] == 2
    )
    print(
        "unknown action and forged fields rejected, concurrent draft and room writes each committed once"
    )
