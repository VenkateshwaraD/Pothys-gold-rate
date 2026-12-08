
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import sync_playwright


# Configuration
URL = "https://www.pothysswarnamahal.com/"
README = Path("README.md")

START = "<!-- GOLD-RATE-START -->"
END = "<!-- GOLD-RATE-END -->"


def extract_rate(page):
    print(f"Opening website: {URL}", flush=True)

    response = page.goto(
        URL,
        wait_until="domcontentloaded",
        timeout=60000
    )

    if response:
        print(f"HTTP status: {response.status}", flush=True)

    # Wait for the gold rate section to load.
    page.wait_for_function(
        """() => document.body &&
        /GOLD\\s*[-–]\\s*22KT/i.test(document.body.innerText)""",
        timeout=45000
    )

    body_text = page.locator("body").inner_text()
    normalized_text = re.sub(r"\s+", " ", body_text)

    print("Searching for 22KT Tamil Nadu gold rate...", flush=True)

    # Example:
    # GOLD - 22KT - 1G Rs. TN: 12010 - KL: 12010

    patterns = [
        r"GOLD\s*[-–]\s*22KT\s*[-–]\s*1G\s*(?:Rs\.?|₹)\s*TN\s*:\s*([\d,]+(?:\.\d{1,2})?)",

        r"GOLD\s*[-–]\s*22KT\s*[-–]\s*1G\s*Rs\.?\s*TN\s*:\s*([\d,]+)",

        r"22KT\s*[-–]\s*1G\s*Rs\.?\s*TN\s*:\s*([\d,]+)"
    ]

    rate = None

    for pattern in patterns:
        match = re.search(
            pattern,
            normalized_text,
            re.IGNORECASE
        )

        if match:
            rate = Decimal(match.group(1).replace(",", ""))
            break

    if rate is None:
        print("\nDEBUG: Gold-related website text:", flush=True)

        for line in body_text.splitlines():
            if "GOLD" in line.upper() or "22KT" in line.upper():
                print(line.strip(), flush=True)

        raise RuntimeError(
            "Could not extract 22KT Tamil Nadu gold rate."
        )

    if rate <= 0:
        raise ValueError(f"Invalid gold rate: {rate}")

    print(
        f"22KT Tamil Nadu Gold Rate: ₹{rate}/gram",
        flush=True
    )

    return rate


def update_readme(rate):

    if not README.exists():
        raise FileNotFoundError("README.md not found.")

    now = datetime.now(ZoneInfo("Asia/Kolkata"))

    date_text = now.strftime("%d-%m-%Y")
    time_text = now.strftime("%I:%M:%S %p")
    rate_text = f"{rate:,.2f}"

    existing = README.read_text(encoding="utf-8")

    if START in existing and END in existing:

        before, remaining = existing.split(START, 1)
        old_block, after = remaining.split(END, 1)

    else:
        before = existing.rstrip() + "\n\n"
        old_block = ""
        after = ""

    # Preserve the previous history.
    history_rows = re.findall(
        r"^\|\s*\d{2}-\d{2}-\d{4}\s*\|[^\n]*\|$",
        old_block,
        re.MULTILINE
    )

    # Add the latest rate.
    new_row = (
        f"| {date_text} | {time_text} | ₹{rate_text} |"
    )

    history_rows.append(new_row)

    # Keep the latest 30 entries.
    history_rows = history_rows[-30:]

    history = "\n".join(history_rows)

    content = f"""
## Latest Pothys 22KT Gold Rate – Tamil Nadu

| Detail | Value |
|---|---|
| Gold Purity | 22KT |
| Tamil Nadu Rate | ₹{rate_text}/gram |
| Last Updated | {date_text} {time_text} IST |

Source: [Pothys Swarnamahal]({URL})

## Gold Rate History

| Date | Time (IST) | 22KT Rate / Gram |
|---|---|---:|
{history}
""".strip()

    updated = (
        before
        + START
        + "\n\n"
        + content
        + "\n\n"
        + END
        + after
    )

    README.write_text(
        updated.rstrip() + "\n",
        encoding="utf-8"
    )

    print("\nREADME.md updated successfully.", flush=True)
    print(f"Updated rate: ₹{rate_text}/gram", flush=True)
    print(f"History records: {len(history_rows)}", flush=True)


def main():

    print("Starting Pothys 22KT Gold Rate Monitor...", flush=True)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        try:
            page = browser.new_page()

            page.set_default_timeout(30000)

            rate = extract_rate(page)

            update_readme(rate)

        finally:
            browser.close()

    print("Execution completed successfully.", flush=True)


if __name__ == "__main__":
    main()
