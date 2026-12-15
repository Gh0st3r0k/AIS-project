"""Append synthetic records in an isolated test project only."""

from browser import login, origin, sync_playwright
from uuid import uuid4


def send(p, module, key, body=None, status=200, method="POST"):
    response = p.request.fetch(
        origin + "/api/hotel-api/records/" + module + "/" + key,
        headers=p.headers,
        method=method if body else "GET",
        data=body,
    )
    assert response.status == status, (module, key, response.status, status)
    return response.json()


def create(p, module, status=200, **fields):
    return send(p, module, "new", dict(details=dict(kind=module, **fields)), status)


with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path="/usr/bin/chromium", args=["--no-sandbox"]
    )
    reception = login(browser, "reception", "hotel")
    worker = login(browser, "housekeeping", "hotel")
    manager = login(browser, "manager", "hotel")
    uniq = uuid4().hex[:8]
    profile = create(
        reception, "profile", name="Lara River", email=uniq + "@example.org"
    )
    room = create(reception, "room", name="Suite " + uniq, capacity=2)
    fields = dict(
        profileId=profile["id"],
        roomId=room["id"],
        arrival="2032-05-01",
        departure="2032-05-02",
    )
    reservation = create(reception, "booking", **fields)
    create(reception, "booking", 409, **fields)
    create(worker, "booking", 403, **fields)
    send(
        reception,
        "booking",
        reservation["id"],
        dict(status="arrived", revision=1),
        method="PUT",
    )
    assert send(reception, "room", room["id"])["status"] == "occupied"
    send(
        reception,
        "booking",
        reservation["id"],
        dict(status="departed", revision=2),
        method="PUT",
    )
    assert send(reception, "room", room["id"])["status"] == "available"
    task = create(
        manager,
        "cleaning",
        roomId=room["id"],
        description="Towels",
        employee="housekeeping",
    )
    send(worker, "cleaning", task["id"])
    task["details"]["employee"] = "housekeeping2"
    send(worker, "cleaning", task["id"], dict(details=task["details"], revision=1), 403)
    send(manager, "cleaning", task["id"], dict(details=task["details"], revision=1))
    send(worker, "cleaning", task["id"], status=403)
    shift = send(manager, "roster", "101")
    send(
        manager,
        "roster",
        "101",
        dict(status="off", revision=shift["revision"]),
        method="PUT",
    )
    try:
        send(reception, "booking", reservation["id"], status=403)
    finally:
        send(
            manager,
            "roster",
            "101",
            dict(status="shift", revision=shift["revision"] + 1),
            method="PUT",
        )
    send(reception, "booking", reservation["id"])
    print("reservation, occupancy, reassignment, shift and denial passed")
