import os
import threading
from pathlib import Path

import pytest
import serve
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / "target/browsers"))


@pytest.fixture(scope="session")
def site():
    server = serve.server()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="session")
def playwright():
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session", params=["chromium", "firefox"])
def browser(playwright, request):
    browser = getattr(playwright, request.param).launch()
    yield browser
    browser.close()


@pytest.fixture
def visit(browser, site):
    """Opens the site as a visitor with these browser settings. Whatever they do there, the page
    reports no error, breaks no security rule and asks no other host for anything."""
    contexts, problems = [], []

    def visit(path="/", script=None, **settings):
        context = browser.new_context(**settings)
        contexts.append(context)
        if script:
            context.add_init_script(script)
        page = context.new_page()
        page.on("pageerror", lambda error: problems.append(f"error: {error}"))
        page.on("console", lambda m: m.type == "error" and problems.append(f"console: {m.text}"))
        page.on(
            "request",
            lambda r: r.url.startswith(site) or problems.append(f"asked for {r.url}"),
        )
        page.goto(site + path)
        return page

    yield visit
    for context in contexts:
        assert context.cookies() == []
        context.close()
    # The "not found" page is itself a failed request, which browsers report.
    assert [p for p in problems if "404" not in p] == []
