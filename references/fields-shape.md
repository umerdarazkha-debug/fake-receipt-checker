# Fields JSON shape

Claude reads the screenshot and writes this file. Use an empty string for anything not visible. Do not guess.

```json
{
  "app_name": "", "amount": "4,750.00", "currency": "PKR",
  "sender_name": "", "receiver_name": "", "receiver_account_masked": "0300*****67",
  "transaction_id": "", "date_time": "2026-11-25 14:32:10",
  "fee": "", "balance_shown": "", "status_text": "",
  "visual_oddities": ["amount digits sharp, rest blurry", "name in a different font"]
}
```

Copy amounts and times exactly as printed. Date formats read: `YYYY-MM-DD HH:MM[:SS]`, `DD Mon YYYY hh:mm AM`, `DD/MM/YYYY HH:MM`, `Mon DD, YYYY hh:mm AM`. Anything else is flagged "cannot read" (weak).

Visual oddities to look for: misaligned text, mixed fonts, blurry digits next to sharp text, logo colour that is off, uneven spacing, status bar clock that does not match the receipt time, copy-pasted blocks with a visible edge.
