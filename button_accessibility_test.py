
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup


HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <title>Accessibility Test</title>
</head>
<body>
    <h1>Accessibility Agent</h1>
    <div id="dynamic-content"></div>

    <script>
        document.getElementById("dynamic-content").innerHTML = `
            <input id="name" type="text" placeholder="Enter your name">

            <button id="submit" class="submit-button">Submit</button>

            <button id="settings" class="settings-button"></button>
        `;
    </script>
</body>
</html>
"""


def check_input_accessibility(input_element, soup):
    input_id = input_element.get("id")

    label = (
        soup.find("label", attrs={"for": input_id})
        if input_id else None
    )

    if label is None:
        label = input_element.find_parent("label")

    label_text = label.get_text(" ", strip=True) if label else ""

    if not label_text:
        # print(
        #     f"\nInput id='{input_id or '(missing)'}': "
        #     "Provide a visible label for the edit field, "
        #     "e.g. 'Enter your name', using the <label> tag. "
        #     "Ensure that the for attribute of <label> matches "
        #     "the id of the corresponding <input> field "
        #     "for proper association and accessibility support. "
        #     "Success Criterion: 3.3.2 — Labels or Instructions."
        # )
        print(
            f"\nInput id='{input_id or '(missing)'}':\n"
            "1. Provide a visible label for the edit field, "
            "e.g. 'Enter your name', using the <label> tag.\n"
            "2. Ensure that the for attribute of <label> matches "
            "the id of the corresponding <input> field "
            "for proper association and accessibility support.\n"
            "3. Success Criterion: 3.3.2 — Labels or Instructions."
        )
        return False

    return True


def check_button_accessibility(button, soup):
    visible_text = button.get_text(" ", strip=True)
    aria_label = (button.get("aria-label") or "").strip()

    referenced_text = []
    for reference_id in (button.get("aria-labelledby") or "").split():
        element = soup.find(id=reference_id)
        if element is not None:
            text = element.get_text(" ", strip=True)
            if text:
                referenced_text.append(text)

    name_candidate = (
        " ".join(referenced_text) or aria_label or visible_text
    )

    if not name_candidate:
        classes = " ".join(button.get("class", []))
        reference = (
            f'having class="{classes}"'
            if classes
            else f'having id="{button.get("id", "(missing)")}"'
        )

        print(
            "\nProvide a sufficient descriptive label using "
            f"the aria-label attribute for <button> {reference}. "
            "Success Criterion: 4.1.2 — Name, Role, Value."
        )
        return False

    return True


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        try:
            page = browser.new_page()
            page.set_content(HTML)
            page.wait_for_selector("#name", state="attached")

            # Define soup BEFORE using soup.find_all().
            rendered_html = page.content()
            soup = BeautifulSoup(rendered_html, "html.parser")

            inputs = soup.find_all("input", attrs={"type": "text"})
            buttons = soup.find_all("button")

            all_checks_passed = True

            for input_element in inputs:
                if not check_input_accessibility(input_element, soup):
                    all_checks_passed = False

            for button in buttons:
                if not check_button_accessibility(button, soup):
                    all_checks_passed = False

            if all_checks_passed:
                print(
                    "Your inputs and buttons have no issues "
                    "in the label checks performed."
                )

        finally:
            browser.close()


if __name__ == "__main__":
    main()
