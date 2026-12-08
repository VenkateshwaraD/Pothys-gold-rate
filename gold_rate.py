
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import sync_playwright


URL = "https://www.pothysswarnamahal.com/"
README = Path("README.md")

START = "<!-- GOLD-RATE-START -->"
END = "<!-- GOLD-RATE-END -->"


def extract_rate(page):
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)

    page.wait_for_function(
        """() => /GOLD\\s*-\\s*22KT\\s*-\\s*1G\\s+Rs\\.\\s*TN:/i
        .test(document.body.innerText)""",
        timeout=30000
    )

    text = page.locator("body").inner_text()
    text = re.sub(r"\\s+", " ", text)

    match = re.search(
        r"GOLD\\s*-\\s*22KT\\s*-\\s*1G\\s+Rs\\.\\s*TN:\\s*([\\d,]+(?:\\.\\d{1,2})?)",
        text,
        re.IGNORECASE
    )

    if not match:
        raise RuntimeError("22KT Tamil Nadu gold rate not found")

    rate = Decimal(match.group(1).replace(",", ""))

    if rate <= 0:
        raise ValueError("Invalid gold rate")

    print(f"22KT Tamil Nadu Gold Rate: ₹{rate}/gram")
    return rate


def update_readme(rate):
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    timestamp = now.strftime("%d-%m-%Y %I:%M:%S %p IST")

    content = f"""## Latest Pothys 22KT Gold Rate – Tamil Nadu

| Detail | Value |
|---|---|
| Gold Purity | 22KT |
| Tamil Nadu Rate | ₹{rate}/gram |
| Last Updated | {timestamp} |

Source: [Pothys Swarnamahal]({URL})
"""

    if not README.exists():
        raise FileNotFoundError("README.md not found")

    readme_text = README.read_text(encoding="utf-8")

    if START in readme_text and END in readme_text:
        before, remaining = readme_text.split(START, 1)
        _, after = remaining.split(END, 1)
        updated = before + START + "\n" + content + "\n" + END + after
    else:
        updated = readme_text.rstrip() + "\n\n" + START + "\n" + content + "\n" + END + "\n"

    README.write_text(updated, encoding="utf-8")
    print("README.md updated successfully.")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()

        try:
            rate = extract_rate(page)
            update_readme(rate)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
