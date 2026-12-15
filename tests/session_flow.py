"""Preserve only allowlisted SPA destinations through PKCE and check refresh."""

from datetime import datetime, timedelta, timezone
from browser import login, origin, sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path="/usr/bin/chromium", args=["--no-sandbox"]
    )
    p = login(browser, "reception", "hotel/room")
    p.locator("article").first.wait_for()
    assert p.locator("h1").inner_text() == "Rooms"
    p.goto(origin + "/admin/events")
    p.locator("[role=alert]").wait_for()
    assert p.locator("h1").inner_text() == "Access denied"
    p.goto(origin + "/hotel/booking")
    p.locator("article").first.wait_for()
    old = p.headers["Authorization"]
    p.clock.set_fixed_time(datetime.now(timezone.utc) + timedelta(seconds=165))
    with p.expect_response("**/protocol/openid-connect/token") as response:
        p.get_by_role("button", name="Rooms", exact=True).click()
    assert response.value.ok
    p.locator("article").first.wait_for()
    assert old != p.headers["Authorization"]
    print("deep links, denied destination and browser refresh passed")
