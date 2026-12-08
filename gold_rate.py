import re
from decimal import Decimal

def extract_rate(page):
    page.goto(
        "https://www.pothysswarnamahal.com/",
        wait_until="domcontentloaded",
        timeout=60000
    )

    page.wait_for_function("""
        () => /GOLD\\s*-\\s*22KT\\s*-\\s*1G\\s+Rs\\.\\s*TN:/i
            .test(document.body.innerText)
    """, timeout=30000)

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

if __name__ == "__main__":
    main()
