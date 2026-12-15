from browser import login, origin, sync_playwright
from openapi_spec_validator import validate

with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path="/usr/bin/chromium", args=["--no-sandbox"]
    )
    p = browser.new_page()
    p.set_default_timeout(10000)
    p.goto(origin + "/developer/")
    assert p.locator("a").count() == 5
    for name in [
        "hotel-api",
        "pap-service",
        "authorization-service",
        "pip-service",
        "audit-service",
    ]:
        base = origin + "/developer/" + name
        schema = p.request.get(base + "/schema").json()
        validate(schema)
        p.goto(base + "/docs")
        p.locator(".opblock").first.wait_for()
        assert p.locator(".opblock").count() == sum(
            len(paths) for paths in schema["paths"].values()
        )
        print(name, "valid")
    for service, user, client, path in [
        ("pap-service", "policy", "admin", "registry"),
        ("hotel-api", "reception", "hotel", "session"),
    ]:
        actor = login(browser, user, client)
        endpoint = f"/api/{service}/{path}"
        p.goto(origin + f"/developer/{service}/docs")
        p.locator(".authorize").first.click()
        p.locator(".auth-container").filter(has_text="HTTPBearer").locator(
            "input"
        ).first.fill(actor.headers["Authorization"].split()[1])
        p.locator(".auth-container").filter(has_text="HTTPBearer").locator(
            "button.authorize"
        ).first.click()
        p.locator(".btn-done").first.click()
        item = p.locator(".opblock").filter(
            has=p.locator(f'.opblock-summary-path[data-path="{endpoint}"]')
        )
        assert item.count() == 1
        item.locator(".opblock-summary").click()
        item.locator(".try-out__btn").click()
        with p.expect_response("**" + endpoint) as response:
            item.locator(".execute").first.click()
        assert response.value.status == 200
        print(service, "Try it out passed")
