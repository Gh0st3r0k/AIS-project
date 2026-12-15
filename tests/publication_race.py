"""Interleave a real PAP publication with a permitted hotel write on disposable QA only."""

import os
import subprocess
from browser import login, origin, sync_playwright

# Stop inside the PEP after the actual remote decision, before taking the hotel lock.
# No production hook. The subprocess never prints the token.
WRITER = """
import main,sys
token=input()
actor=(main.identity(token,"hotel")[0],token)
before=main.load("hotel")["rows"]["room101"]
check=main.check
def barrier(*args):
    meta=check(*args)
    print(meta["id"],flush=True)
    assert input()=="resume"
    return meta
main.check=barrier
try:
    main.update("room","101",main.Change(status="occupied",revision=before["revision"]),actor)
except main.HTTPException as e:
    assert e.status_code==409,e.status_code
else:
    raise AssertionError("stale authorization committed")
"""


def call(p, route, body=None, status=200, method="POST"):
    r = p.request.fetch(
        origin + "/api/" + route,
        headers=p.headers,
        method=method if body else "GET",
        data=body,
    )
    assert r.status == status, (route, r.status)
    return r.json()


assert os.environ.get("COMPOSE_PROJECT_NAME", "").startswith("ais-qa")
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    author = login(b, "policy", "admin")
    manager = login(b, "manager", "admin")
    employee = login(b, "reception", "hotel")
    room = "hotel-api/records/room/101"
    before = call(employee, room)
    workflow = "pap-service/workflow"
    base = call(author, "pap-service/registry")["active"]
    rule = dict(
        role="reception",
        resource="room",
        action="update",
        condition="always",
        effect="deny",
    )
    n = call(author, workflow, dict(action="draft", rule=rule))["version"]
    call(author, workflow, dict(action="submit", number=n))
    call(manager, workflow, dict(action="approve", number=n))
    with subprocess.Popen(
        ["docker", "compose", "exec", "-T", "hotel-api", "python", "-c", WRITER],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as writer:
        writer.stdin.write(employee.headers["Authorization"].split()[1] + "\n")
        writer.stdin.flush()
        did = writer.stdout.readline().strip()
        assert len(did) == 36
        try:
            call(author, workflow, dict(action="publish", number=n))
        finally:
            writer.stdin.write("resume\n")
            writer.stdin.close()
        try:
            assert writer.wait(timeout=20) == 0
            assert call(employee, room) == before
            denied = call(
                employee,
                room,
                dict(status="occupied", revision=before["revision"]),
                403,
                "PUT",
            )["detail"]
            for id_, version, result, end in [
                (did, base, "permit", "conflict"),
                (denied, n, "deny", "blocked"),
            ]:
                (event,) = call(manager, "pap-service/events?decision=" + id_)
                assert (
                    event["id"] == id_
                    and event["result"] == result
                    and event["end"]["outcome"] == end
                )
                assert (
                    event["evidence"]["version"] == version
                    and event["evidence"]["rowRevision"] == before["revision"]
                )
                assert event["resource"] == "room/101" and event["action"] == "update"
                print(version, result, end, before["revision"])
        finally:
            call(author, workflow, dict(action="rollback", number=base))
    assert call(employee, room) == before
