"""Drive all four business scenarios on an isolated demo Compose project."""

from browser import login, sync_playwright
from pathlib import Path
from uuid import uuid4


def button(page, label):
    return page.get_by_role("button", name=label, exact=True).last


def click(p, label):
    button(p, label).click()
    p.locator("fieldset:enabled").wait_for()
    assert not p.locator("[role=alert]").count(), label


def capture(p, name):
    for lang in ["en", "sk", "ru"]:
        p.locator("footer select").first.select_option(lang)
        for theme in ["light", "dark"]:
            p.locator("footer select").last.select_option(theme)
            p.screenshot(path=str(Path("/tmp") / f"ais-{name}-{lang}-{theme}.png"))
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    p.locator("footer select").first.select_option("en")


with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path="/usr/bin/chromium", args=["--no-sandbox"]
    )
    p = login(browser, "policy", "admin")
    m = login(browser, "manager", "admin")
    h = login(browser, "reception", "hotel")
    a = login(browser, "auditor", "admin")
    capture(h, "hotel")
    capture(p, "registry")
    active = (
        p.locator("article").filter(has_text="Active").last.inner_text().split(" · ")[0]
    )
    p.locator("button.primary").click()
    p.locator("main select").first.select_option("reception")
    p.locator("main select").nth(4).select_option("deny")
    capture(p, "builder")
    click(p, "Save")
    click(p, "Simulate")
    p.locator("ol .deny").wait_for()
    click(p, "Submit")
    click(m, "Policies")
    click(m, "Approve")
    click(p, "Policies")
    click(p, "Publish")
    try:
        click(h, "Bookings")
        assert h.locator("article").count() == 0
    finally:
        p.locator("article").filter(has_text=active + " ·").first.get_by_role(
            "button", name="Restore"
        ).click()
        p.locator("fieldset:enabled").wait_for()
    click(h, "Bookings")
    assert h.locator("article").count() >= 2
    print("S1 passed")
    h.locator("aside a").click()
    reason = "Review " + uuid4().hex[:8]
    h.get_by_placeholder("Justification").first.fill(reason)
    click(h, "Request access")
    click(m, "Requests")
    click(m, "Approve")
    # Close only this run’s grant so later off-shift checks start without a permit.
    request = m.locator("article").filter(has_text=reason)
    request.get_by_role("button", name="Revoke", exact=True).click()
    m.locator("fieldset:enabled").wait_for()
    assert "Revoked" in request.inner_text()
    print("S2 passed")
    click(m, "Access reviews")
    click(m, "Create")
    m.locator("details summary").first.click()
    capture(m, "review")
    click(m, "Record review")
    m.get_by_placeholder("Justification").fill(reason)
    click(m, "Save")
    m.locator("details summary").first.click()
    m.get_by_text(reason, exact=False).first.wait_for()
    print("S3 passed")
    click(a, "Audit logs")
    a.locator("details summary").first.click()
    capture(a, "trace")
    form = a.locator("details[open] form").first
    form.locator("input").first.fill(reason)
    form.locator("input").last.fill("Review current assignment")
    click(a, "Save")
    click(a, "Audit reports")
    a.get_by_text(reason, exact=True).first.wait_for()
    print("S4 passed")
