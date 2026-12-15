"""Exercise the pending outcome path without emitting credentials."""

import subprocess
from pathlib import Path
from browser import login, origin, sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path="/usr/bin/chromium", args=["--no-sandbox"]
    )
    p = login(browser, "reception", "hotel")
    code = Path("tests/outbox_check.py").read_text()
    result = subprocess.run(
        ["docker", "compose", "exec", "-T", "hotel-api", "python", "-c", code],
        input=p.headers["Authorization"].split()[1] + "\n",
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr[-220:]
    did = result.stdout.strip().split()[-1]
    a = login(browser, "auditor", "admin")
    evidence = a.request.get(
        origin + "/api/pap-service/events", headers=a.headers
    ).json()
    assert next(e for e in evidence if e["id"] == did)["end"]["outcome"] == "completed"
    print("post-commit failure recovered with audit confirmation")
