import re
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


PRODUCT_URL = (
    "https://www.pothysswarnamahal.com/jewellery/coins-and-bars/"
    "coins-shop-by-weight-gold-coins/coins-two-gram/"
    "2-grams-lakshmi-22kt-gold-coin-POT26F38729.html?lang=en_IN"
)
START_MARKER = "<!-- GOLD-RATE-START -->"
END_MARKER = "<!-- GOLD-RATE-END -->"
IST = ZoneInfo("Asia/Kolkata")

# Match the 22KT per-gram rate shown in the product's Price Breakup panel.
RATE_PATTERN = re.compile(
    r"Gold\s+rate\s+per\s+gram\s*[·•#:\-]?\s*22KT"
    r"[\s\S]{0,180}?₹\s*([\d,]+(?:\.\d{1,2})?)\s*/\s*g",
    re.IGNORECASE,
)


def extract_rate(page) -> Decimal:
    """Open the 2g Lakshmi 22KT coin and read only its 22KT per-gram rate."""
    print(f"Opening product: {PRODUCT_URL}")
    page.goto(PRODUCT_URL, wait_until="domcontentloaded", timeout=60000)
    page.locator("body").wait_for(state="visible", timeout=30000)

    price_breakup = page.get_by_text("Price Breakup", exact=True).first
    try:
        price_breakup.wait_for(state="visible", timeout=30000)
        price_breakup.click(timeout=15000)
    except PlaywrightTimeoutError as exc:
        raise RuntimeError(
            "Could not find or open the exact 'Price Breakup' section. "
            f"Page title: {page.title()!r}; URL: {page.url}"
        ) from exc

    try:
        page.wait_for_function(
            """() => {
                const text = (document.body.innerText || '').replace(/\\s+/g, ' ');
                return /Gold\\s+rate\\s+per\\s+gram\\s*[·•#:\\-]?\\s*22KT[\\s\\S]{0,180}?₹\\s*[\\d,]+(?:\\.\\d{1,2})?\\s*\\/\\s*g/i.test(text);
            }""",
            timeout=20000,
        )
    except PlaywrightTimeoutError:
        body_text = page.locator("body").inner_text(timeout=10000)
        raise RuntimeError(
            "Price Breakup opened, but the 22KT GOLD rate per gram was not found. "
            "Visible page text (first 5000 chars):\n" + body_text[:5000]
        )

    body_text = page.locator("body").inner_text(timeout=10000)
    normalized = re.sub(r"\s+", " ", body_text)
    match = RATE_PATTERN.search(normalized)
    if not match:
        raise ValueError(
            "Could not parse the 22KT GOLD rate from Price Breakup. "
            "Visible text (first 5000 chars): " + normalized[:5000]
        )

    try:
        rate = Decimal(match.group(1).replace(",", ""))
    except InvalidOperation as exc:
        raise ValueError(f"Invalid extracted rate: {match.group(1)!r}") from exc

    if not rate.is_finite() or rate <= 0:
        raise ValueError(f"Extracted rate is not positive: {rate}")

    print(f"Extracted 22KT gold rate: ₹{rate:,.2f}/gram")
    return rate.quantize(Decimal("0.01"))


def update_readme(rate: Decimal, timestamp: datetime) -> None:
    """Update latest rate and append a deduplicated history row."""
    readme = Path("README.md")
    content = readme.read_text(encoding="utf-8") if readme.exists() else (
        "# Pothys 22KT Gold Rate Monitor\n"
    )

    if content.count(START_MARKER) > 1 or content.count(END_MARKER) > 1:
        raise ValueError("README contains duplicate gold-rate markers.")
    if (START_MARKER in content) != (END_MARKER in content):
        raise ValueError("README contains an unmatched gold-rate marker.")

    date_label = timestamp.strftime("%d-%b-%Y")
    time_label = timestamp.strftime("%I:%M %p")
    rate_label = f"₹{rate:,.2f}"

    history = []
    if START_MARKER in content:
        old_section = content.split(START_MARKER, 1)[1].split(END_MARKER, 1)[0]
        heading = "## Gold Rate History"
        if heading in old_section:
            history_text = old_section.split(heading, 1)[1]
            for line in history_text.splitlines():
                if (
                    line.startswith("| ")
                    and line.endswith(" |")
                    and "Date" not in line
                    and "---" not in line
                ):
                    history.append(line)

    new_row = f"| {date_label} | {time_label} | {rate_label} |"
    minute_prefix = f"| {date_label} | {time_label} |"
    if not any(row.startswith(minute_prefix) for row in history):
        history.append(new_row)

    managed = f"""{START_MARKER}

## Latest 22KT Gold Rate

**{rate_label} per gram**

Last updated: {date_label}, {time_label} IST

## Gold Rate History

| Date | Time (IST) | 22KT Rate / Gram |
|---|---|---:|
{chr(10).join(history)}

{END_MARKER}"""

    if START_MARKER in content:
        before = content.split(START_MARKER, 1)[0]
        after = content.split(END_MARKER, 1)[1]
        updated = before + managed + after
    else:
        updated = content.rstrip() + "\n\n" + managed + "\n"

    readme.write_text(updated, encoding="utf-8")
    print("README.md updated.")


def main() -> int:
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={"width": 1440, "height": 1000},
                locale="en-IN",
                timezone_id="Asia/Kolkata",
            )
            page = context.new_page()
            page.set_default_timeout(15000)
            try:
                rate = extract_rate(page)
            finally:
                Path("artifacts").mkdir(exist_ok=True)
                try:
                    page.screenshot(
                        path="artifacts/pothys-price-breakup.png",
                        full_page=True,
                    )
                except Exception:
                    pass
                context.close()
                browser.close()

        timestamp = datetime.now(IST)
        update_readme(rate, timestamp)
        print(
            f"SUCCESS | 22KT | ₹{rate:,.2f}/gram | "
            f"{timestamp.strftime('%d-%b-%Y %I:%M:%S %p IST')}"
        )
        return 0
    except Exception as exc:
        print(f"FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
