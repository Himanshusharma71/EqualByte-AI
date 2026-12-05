
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

HTML = """
<!DOCTYPE html>
<html lang="en">

<head>
    <title>Accessibility Agent Test</title>
</head>

<body>

    <h1>Accessibility Agent</h1>

    <div id="dynamic-content"></div>

    <script>

        document.getElementById("dynamic-content").innerHTML = `
            <button
                id="testButton"
                aria-label="Open accessibility settings">
                Settings
            </button>
        `;

    </script>

</body>
</html>
"""

with sync_playwright() as p:

    print("🚀 Starting Playwright")

    browser = p.chromium.launch(
        headless=True
    )

    page = browser.new_page()

    page.set_content(HTML)

    print("✅ JavaScript rendered")

    rendered_html = page.content()

    print("✅ Rendered HTML captured")

    # Send rendered HTML to BeautifulSoup
    soup = BeautifulSoup(
        rendered_html,
        "html.parser"
    )

    print("✅ HTML parsed by BeautifulSoup")

    # Find button
    button = soup.find(
        "button",
        id="testButton"
    )

    if button:

        print("✅ Button detected")

        print("Button Text:")
        print(button.get_text(strip=True))

        print("ARIA Label:")
        print(button.get("aria-label"))

        print("✅ TEST CASE 02 PASSED")

    else:

        print("❌ Button not detected")
        print("❌ TEST CASE 02 FAILED")

    browser.close()
