"""Run after npm run build with Python Playwright and Chromium installed."""
import os
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright


DIST = Path(os.environ.get("QA_UI_DIST", Path(__file__).resolve().parents[1] / "CampusHub-Frontend" / "dist")).resolve()
ORIGIN = "https://campushub.test"


def serve_build(route):
    """Keep the layout check offline, including analytics and API requests."""
    url = urlsplit(route.request.url)
    if url.netloc != "campushub.test":
        return route.abort()
    path = (DIST / unquote(url.path).lstrip("/")).resolve()
    if route.request.resource_type == "document":
        path = DIST / "index.html"
    if path.is_relative_to(DIST) and path.is_file():
        return route.fulfill(path=path)
    return route.fulfill(status=404)


def main():
    if not (DIST / "index.html").exists():
        raise FileNotFoundError("Build CampusHub-Frontend first")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_EXECUTABLE"))
        page = browser.new_page(reduced_motion="reduce", service_workers="block")
        page.route("**/*", serve_build)
        for path in ("/", "/about-guide"):
            for width in (375, 390, 768, 1024, 1280, 1440):
                page.set_viewport_size({"width": width, "height": 844})
                page.goto(ORIGIN + path)
                page.locator("main + footer").wait_for(timeout=10000)
                page.evaluate("document.fonts.ready")
                metrics = page.evaluate("""() => {
                    window.scrollTo({top: document.documentElement.scrollHeight, behavior: 'instant'});
                    const footer = document.querySelector('main + footer');
                    const nav = document.querySelector('nav.fixed.bottom-0');
                    const mobile = !!nav?.getClientRects().length;
                    const limit = mobile ? nav.getBoundingClientRect().top : innerHeight;
                    return {mobile, clearance: limit - footer.getBoundingClientRect().bottom,
                            overflow: document.documentElement.scrollWidth - innerWidth};
                }""")
                print(path, width, metrics, flush=True)
                assert metrics["mobile"] == (width < 768)
                assert metrics["clearance"] >= -1
                assert metrics["overflow"] <= 1
        browser.close()


if __name__ == "__main__":
    main()
