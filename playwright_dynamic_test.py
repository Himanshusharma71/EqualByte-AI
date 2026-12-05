
from playwright.sync_api import sync_playwright

HTML = """
<!DOCTYPE html>
<html lang="en">

<head>
    <title>Dynamic Rendering Test</title>
</head>

<body>

    <h1>Accessibility Agent Test</h1>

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

    print("🚀 Starting Dynamic Rendering Test")

    browser = p.chromium.launch(
        headless=True
    )

    page = browser.new_page()

    # Load our HTML
    page.set_content(HTML)

    print("✅ HTML loaded")

    # Capture final rendered HTML
    rendered_html = page.content()

    print("✅ Rendered DOM captured")

    # Check whether JavaScript-created button exists
    button = page.locator("#testButton")

    if button.count() > 0:
        print("✅ Dynamic button found")
        print("✅ TEST CASE 01B PASSED")
    else:
        print("❌ Dynamic button not found")
        print("❌ TEST CASE 01B FAILED")

    print("\n--- RENDERED HTML ---\n")
    print(rendered_html)

    browser.close()
