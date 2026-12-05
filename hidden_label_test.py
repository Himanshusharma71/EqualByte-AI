
from playwright.sync_api import sync_playwright


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        try:
            page = browser.new_page()

            page.set_content("""
                <!DOCTYPE html>
                <html lang="en">
                <head>
                    <title>Hidden Label Test</title>
                </head>
                <body>
                    <label for="mobile" style="display: none;">
                        Enter Mobile Number
                    </label>

                    <input
                        id="mobile"
                        type="tel"
                        aria-label="Enter Mobile Number"
                    >
                </body>
                </html>
            """)

            label = page.locator('label[for="mobile"]')

            print("\nTEST CASE 05: Hidden input label")

            if label.count() == 0:
                print(
                    "\nInput id='mobile':\n"
                    "1. Provide a visible label using the <label> tag, "
                    "i.e. 'Enter Mobile Number'.\n"
                    "2. Set the label's for attribute to 'mobile' "
                    "to match the input's id.\n"
                    "3. Success Criterion: "
                    "3.3.2 — Labels or Instructions."
                )

            elif not label.is_visible():
                print(
                    "\nInput id='mobile':\n"
                    "1. Make the existing 'Enter Mobile Number' "
                    "label visible.\n"
                    "2. Remove display: none from the <label> "
                    "so users can see the field's purpose.\n"
                    "3. Success Criterion: "
                    "3.3.2 — Labels or Instructions."
                )

            else:
                print("PASS: Associated label is visible.")

        finally:
            browser.close()


if __name__ == "__main__":
    main()
