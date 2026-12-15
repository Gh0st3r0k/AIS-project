"""Use only against disposable demo data. Restore original row statuses after changes."""

import pytest
from browser import login, origin, sync_playwright


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        yield pw.chromium.launch(
            executable_path="/usr/bin/chromium", args=["--no-sandbox"]
        )


@pytest.mark.parametrize(
    "user,module,status,count",
    [
        ("finance", "invoice", "paid", 2),
        ("maintenance", "incident", "done", 2),
        ("housekeeping", "cleaning", "done", 1),
        ("reception", "room", "occupied", 2),
        ("reception", "booking", "arrived", 2),
    ],
)
def test_mutation(browser, user, module, status, count):
    p = login(browser, user, "hotel")
    url = origin + "/api/hotel-api/records/" + module

    def read():
        result = p.request.get(url, headers=p.headers)
        assert result.ok
        rows = result.json()
        assert len(rows) == count
        return rows[0]

    row = read()

    def change(revision, value):
        return p.request.put(
            url + "/" + row["id"],
            headers=p.headers,
            data=dict(revision=revision, status=value),
        )

    if count == 1:
        assert p.request.get(url + "/102", headers=p.headers).status == 403
    assert change(row["revision"], status).ok
    try:
        assert read()["status"] == status
        assert change(row["revision"], status).status == 409
    finally:
        assert change(row["revision"] + 1, row["status"]).ok
    p.close()


def test_logout(browser):
    p = login(browser, "guest", "hotel")
    url = origin + "/api/hotel-api/records/stay"
    headers = p.headers.copy()
    assert p.request.get(url, headers=headers).ok
    p.locator("footer button").click()
    p.locator("#username").wait_for()
    assert p.request.get(url, headers=headers).status == 401


def test_theme(browser):
    p = login(browser, "policy", "admin")
    p.locator("footer select").first.select_option("sk")
    p.locator("footer select").last.select_option("dark")
    p.reload()
    p.locator("tbody tr").first.wait_for()
    assert p.locator("html").get_attribute("data-theme") == "dark"
    assert p.locator("html").get_attribute("lang") == "sk"
    p.locator(".primary").click()
    assert p.locator("main section").first.locator("select").count() == 5
    p.set_viewport_size(dict(width=375, height=800))
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
