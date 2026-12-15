"""Append synthetic rooms in a disposable QA deployment. Check filtering and historic evidence."""

import os
from uuid import uuid4
from browser import login, origin, sync_playwright

assert os.environ.get("COMPOSE_PROJECT_NAME", "").startswith("ais-qa")
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    g = login(b, "guest2", "hotel")
    h = login(b, "reception", "hotel")
    a = login(b, "auditor", "admin")
    rooms = origin + "/api/hotel-api/records/room"
    stays = origin + "/api/hotel-api/records/stay"
    events = origin + "/api/pap-service/events"

    def page(p, url, total=None):
        r = p.request.get(url, headers=p.headers)
        assert r.ok, r.status
        count = int(r.headers["x-total-count"])
        if total is not None:
            assert count == total, (url, count)
        return r.json(), count

    visible, _ = page(g, stays + "?size=1", 1)
    assert visible[0]["id"] == "102"
    assert not page(g, stays + "?size=1&page=2", 1)[0]
    assert not page(g, stays + "?q=101", 0)[0]
    assert g.request.get(stays + "?size=101", headers=g.headers).status == 422
    prefix = uuid4().hex[:8]
    count = page(h, rooms)[1]
    for i in range(31):
        r = h.request.post(
            rooms + "/new",
            headers=h.headers,
            data={
                "details": {
                    "kind": "room",
                    "name": f"{prefix} room {i:02}",
                    "capacity": 2,
                }
            },
        )
        assert r.ok, (i, r.status)
    first, total = page(h, rooms + "?q=" + prefix, 31)
    last, _ = page(h, rooms + "?q=" + prefix + "&page=2", 31)
    assert (
        len(first) == 25
        and len(last) == 6
        and len({r["id"] for r in first + last}) == 31
    )
    assert page(h, rooms)[1] == count + 31
    h.get_by_role("button", name="Rooms", exact=True).click()
    h.get_by_role("searchbox").fill(prefix)
    h.get_by_role("button", name="Search", exact=True).click()
    h.get_by_text("Total matches 31", exact=False).wait_for()
    h.get_by_role("button", name="Next", exact=True).click()
    h.locator("fieldset:enabled").wait_for()
    assert h.locator("article").count() == 6
    old, total = page(a, events + "?page=6&size=20")
    assert total > 100 and old
    item = old[0]
    found, _ = page(
        a,
        events
        + "?q="
        + item["id"]
        + "&user="
        + item["user"]
        + "&result="
        + item["result"],
        1,
    )
    assert found[0]["id"] == item["id"]
    assert page(a, events + "?decision=" + item["id"] + "&until=1", 0)[0] == []
    assert a.request.get(events + "?size=101", headers=a.headers).status == 422
    assert a.request.post(
        origin + "/api/pap-service/findings",
        headers=a.headers,
        data=dict(
            decision=item["id"],
            finding="Historic test",
            recommendation="Review historic evidence",
            refer="reviews",
        ),
    ).ok
    print(
        "31 rooms, UI pagination, guest-only count, history beyond 100, filters and historic referral passed"
    )
