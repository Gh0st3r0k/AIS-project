"""Fresh deployment without demo controls or developer docs."""

from browser import login, origin, sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    p = b.new_page()
    for path in [
        "/developer/",
        "/developer/pap-service/docs",
        "/developer/hotel-api/schema",
        "/facts",
        "/auth/admin/realms",
        "/v1/data/ais/result",
        "/snapshot",
        "/access/v1/evaluation",
    ]:
        assert p.request.get(origin + path).status == 404, path
    assert p.request.post(origin + "/api/pap-service/demo/true").status == 404
    for language in ["en", "sk", "ru"]:
        p = b.new_page()
        p.add_init_script(
            'localStorage.locale="' + language + '";localStorage.theme="dark"'
        )
        p.goto(origin + "/admin/")
        p.locator("#username").wait_for()
        p.screenshot(path="/tmp/login-" + language + ".png")
        assert p.locator('link[href*="ais.css"]').count(), p.title()
        assert p.locator("html").get_attribute("lang") == language
    h = login(b, "reception", "hotel")
    assert h.locator("article").count() == 2
    assert "Demo Mode" not in h.locator("main").inner_text()
    print("normal login, disabled docs/demo and internal isolation passed")
