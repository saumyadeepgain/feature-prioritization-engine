"""Optional actual Chromium QA for the aggregate-only public build.

Build first with python build.py --public. Install Playwright separately and
set CHROMIUM_PATH to a trusted installed Chromium executable if needed.
No network requests, authentication, or actual customer data are used.
"""
import csv
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "Studio_Public.html"
PROJECTS = {
    "site": ["Review board", "Schedule", "Assistant", "Activity"],
    "delivery": ["Review queue", "Score an order", "Model checks"],
    "meter": ["Forecast", "All buildings", "Import meter"],
    "cart": ["Conversion", "Experiment", "Roadmap", "Retention"],
    "split": ["Spending", "Settle up", "Ledger"],
    "rag": ["Comparison", "Query audit"],
}

def main():
    with sync_playwright() as p:
        args = {"headless": True}
        if os.environ.get("CHROMIUM_PATH"):
            args["executable_path"] = os.environ["CHROMIUM_PATH"]
        browser = p.chromium.launch(**args)
        for width, height in [(1440, 1000), (390, 844)]:
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            errors, external = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))
            def route(request):
                if request.request.url.startswith(("file:", "blob:")):
                    request.continue_()
                else:
                    external.append(request.request.url)
                    request.abort()
            page.route("**/*", route)
            for name, subtabs in PROJECTS.items():
                page.goto(PAGE.as_uri() + "#" + name)
                page.get_by_role("button", name="How it works", exact=True).click()
                assert page.get_by_role("dialog").get_attribute("aria-labelledby") == "dialog-title"
                page.get_by_role("button", name="Close", exact=True).click()
                for subtab in subtabs:
                    page.get_by_role("button", name=subtab, exact=True).click()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.evaluate("""(() => {
                    const a=document.querySelector('#nav [aria-current=page]').getBoundingClientRect();
                    const n=document.querySelector('#nav').getBoundingClientRect();
                    return a.left>=n.left-1 && a.right<=n.right+1
                })()""")
            page.goto(PAGE.as_uri() + "#delivery")
            assert "Published summary" in page.locator("body").inner_text()
            assert page.get_by_role("button", name="Inspect").count() == 0
            with page.expect_download() as result:
                page.get_by_role("button", name="Export summary", exact=True).click()
            download = result.value
            assert download.suggested_filename == "capacity.csv"
            with Path(download.path()).open(newline="") as f:
                assert len(list(csv.reader(f))) == 101
            page.goto(PAGE.as_uri() + "#rag")
            selector = page.locator('select[name="Domain"]')
            selector.focus()
            selector.select_option("legal")
            assert selector.input_value() == "legal"
            assert "10" in page.locator(".stats .stat").first.inner_text()
            assert page.evaluate("document.activeElement.name") == "Domain"
            assert not errors and not external, (errors, external)
            print(f"PASS aggregate-only Studio {width}px; 19 views, navigation, domain, download.")
            context.close()
        browser.close()

if __name__ == "__main__":
    main()
