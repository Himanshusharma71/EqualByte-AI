
from playwright.sync_api import sync_playwright

URL = "https://benhoyt.com/writings/the-small-web-is-beautiful/"

with sync_playwright() as p:

    print("🚀 Starting Playwright")

    browser = p.chromium.launch(
        headless=True
    )

    print("✅ Chromium launched")

    page = browser.new_page()

    print("🌐 Opening URL:", URL)

    page.goto(
        URL,
        wait_until="networkidle"
    )

    print("✅ Page loaded successfully")

    title = page.title()

    print("📄 Page Title:")
    print(title)

    rendered_html = page.content()

    print("✅ Rendered HTML captured")

    print("\n--- RENDERED HTML ---\n")

    print(rendered_html[:2000])

    browser.close()

    print("\n✅ Browser closed")
