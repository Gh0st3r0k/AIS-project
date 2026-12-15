from playwright.sync_api import sync_playwright
from pathlib import Path
import os

password = dict(
    x.split("=", 1) for x in Path(".env").read_text().splitlines() if "=" in x
)["DEMO_PASSWORD"]
origin = "http://localhost:" + os.getenv("PORT", "8080")


def login(browser, user, app):
    p = browser.new_context(viewport=dict(width=1200, height=820)).new_page()
    p.set_default_timeout(12000)
    p.headers = {}
    p.on(
        "request",
        lambda r: (
            p.headers.update(Authorization=r.headers["authorization"])
            if "/api/" in r.url and "authorization" in r.headers
            else None
        ),
    )
    p.on("pageerror", lambda e: print(str(e)[:100]))
    p.on(
        "response",
        lambda r: print(r.status, r.url.split("?")[0]) if r.status >= 400 else None,
    )
    p.goto(origin + "/" + app + "/")
    p.locator("#username").fill(user)
    p.locator("#password").fill(password)
    p.locator("#kc-login").click()
    p.locator("fieldset:enabled").wait_for()
    print(p.locator("body").inner_text()[:170])
    return p


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch(
            executable_path="/usr/bin/chromium", args=["--no-sandbox"]
        )
        p = login(b, "policy", "admin")
        p.screenshot(path="/tmp/light.png")
        p.locator("footer select").last.select_option("dark")
        p.locator("footer select").first.select_option("ru")
        p.screenshot(path="/tmp/dark.png")
        assert p.locator("tbody tr").count() > 0
        h = login(b, "reception", "hotel")
        assert h.locator("article").count() == 2
