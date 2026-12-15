"""Run inside hotel-api with a disposable demo database, using a real authorized write."""

from unittest.mock import patch
import sys
import time
import main

token = sys.stdin.readline().strip()
actor = (main.identity(token, "hotel")[0], token)
assert actor[0] == "reception"
before = main.load("hotel")["rows"]["room101"]
remote = main.remote
blocked = []


def outage(target, path, *args, **kwargs):
    if path == "/finish":
        blocked.append(args[1]["id"])
        raise main.HTTPException(503, "unavailable")
    return remote(target, path, *args, **kwargs)


def pending():
    with main.db.connect() as c:
        return c.execute(
            main.text("select count(*) from pending_outcomes where id=:id"),
            dict(id=blocked[0]),
        ).scalar()


with patch.object(main, "remote", outage):
    main.update(
        "room",
        "101",
        main.Change(
            status="occupied" if before["status"] == "available" else "available",
            revision=before["revision"],
        ),
        actor,
    )
assert blocked and pending() == 1
assert main.load("hotel")["rows"]["room101"]["revision"] == before["revision"] + 1
for _ in range(15):
    if not pending():
        break
    time.sleep(1)
assert not pending()
main.update(
    "room",
    "101",
    main.Change(status=before["status"], revision=before["revision"] + 1),
    actor,
)
print("delivery retry passed", blocked[0])
