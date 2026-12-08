# Pothys 22KT Gold Rate Monitor

Automatically reads the **22KT gold rate per gram** from the Pothys Swarna Mahal **2g Lakshmi 22KT gold coin** product page.

- Runs daily at **10:00 AM, 11:00 AM, 3:00 PM, 5:10 PM and 6:00 PM IST**.
- Opens the product's **Price Breakup** section.
- Extracts only **Gold rate per gram · 22KT** (does not use 24KT, 18KT, or other rates).
- Updates the latest rate and appends a history row below.
- Preserves README content outside the managed markers.

## Latest rate and history

<!-- GOLD-RATE-START -->

## Latest 22KT Gold Rate

Rate will be populated after the first successful run.

## Gold Rate History

| Date | Time (IST) | 22KT Rate / Gram |
|---|---|---:|

<!-- GOLD-RATE-END -->

## Run locally

```bash
python -m pip install playwright
playwright install chromium
python gold_rate.py
```

GitHub Actions installs Chromium with its system dependencies automatically.
