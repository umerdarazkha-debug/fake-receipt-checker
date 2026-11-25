---
name: fake-receipt-checker
description: Check a mobile-wallet or bank transfer screenshot (JazzCash, Easypaisa, bank apps, UPI-style) for signs of forgery before a shop or seller hands over goods. Claude reads the image, writes the visible fields to JSON, and a script checks file metadata (editing-app tag, odd times, image shape) and field logic (future date, wrong receiver name or account, odd amount format, missing fields), then gives LIKELY FAKE, SUSPICIOUS or NO RED FLAGS with reasons, logs it to CSV, and can print a Roman Urdu or Urdu line for staff. Use when the user says "is this payment screenshot real", "check this receipt", "fake JazzCash screenshot", "customer showed me a transfer proof", "verify payment screenshot", "jali receipt".
---

# Fake receipt checker

A screenshot never proves payment. This skill finds common forgery signs. It cannot clear a receipt.

## Steps

1. Get the screenshot path. Ask the user for the merchant's real receiving name (and account number if they have it). These become `--expect-name` and `--expect-account`.
2. Read the image with the Read tool. Write the fields to a JSON file in the shape in `references/fields-shape.md`. Copy text exactly as printed. Leave a field empty if you cannot see it. List anything that looks edited in `visual_oddities` (misaligned text, mixed fonts, blurry digits beside sharp text, wrong logo colour).
3. Run (from the skill folder):

```bash
uv run --python 3.12 scripts/check_receipt.py --image SHOT.png --fields fields.json \
  --log receipt-audit.csv --expect-name "Shop Name" --expect-account 03001234567 [--urdu roman|script]
```

   Add `--json` for machine output. Do not pass the real account number in chat logs you share.
4. Show the user the verdict, each reason, and the closing line. If asked, include the Urdu line.
5. Tell the user what to do next: open their own wallet or bank app and look for the incoming payment. Do not hand over goods until it shows there.

## Verdicts

Points per signal: strong 3, medium 2, weak 1. Total 5 or more is LIKELY FAKE, 2 to 4 is SUSPICIOUS, below 2 is NO RED FLAGS.

Strong: editing-app tag in metadata, future date, receiver name or account does not match what you expect. See `scripts/check_receipt.py` for the full list.

## Limits

- No EXIF is normal for a screenshot. A clean file proves nothing. Forgers can strip metadata.
- Transaction ID formats are UNVERIFIED for every app (no official public format found). The script says so and only checks for very short or repeated IDs. See `references/rules-transaction-ids.json`.
- Your reading of the image is only as good as the picture. Say so if it was blurry.
- This is a helper, not professional advice. Check the figures before you act.
- Every run appends a row to the `--log` CSV (time, image hash, verdict, reasons).

Always end with: "Only your own app or bank statement proves the money arrived. Check it before handing over goods."
