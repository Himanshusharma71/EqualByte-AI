
from playwright.sync_api import sync_playwright


HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <title>Unchecked Radio Group Test</title>
    <style>
        [role="radio"] {
            padding: 10px;
            margin: 6px;
            border: 2px solid #333;
        }

        [role="radio"]:focus-visible {
            outline: 3px solid black;
            outline-offset: 3px;
        }

        [aria-checked="true"] {
            background: #17365d;
            color: white;
        }
    </style>
</head>
<body>
    <button id="before">Before group</button>

    <div role="radiogroup" aria-label="Preferred contact method">
        <div id="email" role="radio"
             aria-checked="false" tabindex="0">Email</div>

        <div id="phone" role="radio"
             aria-checked="false" tabindex="-1">Phone</div>

        <div id="sms" role="radio"
             aria-checked="false" tabindex="-1">SMS</div>
    </div>

    <button id="after">After group</button>
</body>
</html>
"""


RADIO_BEHAVIOR = """
const radios = [...document.querySelectorAll('[role="radio"]')];

function selectRadio(target) {
    radios.forEach(radio => {
        const checked = radio === target;
        radio.setAttribute('aria-checked', String(checked));
        radio.tabIndex = checked ? 0 : -1;
    });

    target.focus();
}

radios.forEach((radio, index) => {
    radio.addEventListener('click', () => selectRadio(radio));

    radio.addEventListener('keydown', event => {
        let nextIndex;

        switch (event.key) {
            case 'ArrowRight':
            case 'ArrowDown':
                nextIndex = (index + 1) % radios.length;
                break;

            case 'ArrowLeft':
            case 'ArrowUp':
                nextIndex = (
                    index - 1 + radios.length
                ) % radios.length;
                break;

            case ' ':
                event.preventDefault();
                selectRadio(radio);
                return;

            default:
                return;
        }

        event.preventDefault();
        selectRadio(radios[nextIndex]);
    });
});
"""


def get_state(page):
    return page.evaluate("""
        () => ({
            focused: document.activeElement.id,

            checked: [...document.querySelectorAll(
                '[role="radio"][aria-checked="true"]'
            )].map(radio => radio.id),

            tabStops: [...document.querySelectorAll(
                '[role="radio"]'
            )].filter(radio => radio.tabIndex === 0)
              .map(radio => radio.id)
        })
    """)


def test_unchecked_group(page, corrected):
    page.set_content(HTML)

    if corrected:
        page.evaluate(RADIO_BEHAVIOR)

    def check(description, expected):
        actual = get_state(page)
        success = actual == expected

        print(f"{'PASS' if success else 'FAIL'}: {description}")

        if not success:
            print("  Actual:", actual)
            print("  Expected:", expected)

        return int(success)

    passed = 0

    page.locator("#before").focus()
    page.keyboard.press("Tab")

    passed += check(
        "Tab focuses first radio without checking it",
        {
            "focused": "email",
            "checked": [],
            "tabStops": ["email"]
        }
    )

    page.keyboard.press("Space")

    passed += check(
        "Space checks the focused radio",
        {
            "focused": "email",
            "checked": ["email"],
            "tabStops": ["email"]
        }
    )

    page.keyboard.press("ArrowRight")

    passed += check(
        "ArrowRight focuses and checks the next radio",
        {
            "focused": "phone",
            "checked": ["phone"],
            "tabStops": ["phone"]
        }
    )

    print(f"Passed: {passed}/3")
    return passed


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        try:
            page = browser.new_page()

            print("=== BROKEN VERSION ===")
            broken = test_unchecked_group(page, corrected=False)

            print("\n=== CORRECTED VERSION ===")
            corrected = test_unchecked_group(page, corrected=True)

            assert broken == 1, "Unexpected broken-version result"
            assert corrected == 3, "Corrected-version test failed"

            print("\nTEST VERIFIED: Unchecked radio group behavior.")

        finally:
            browser.close()


if __name__ == "__main__":
    main()
