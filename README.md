# fake-receipt-checker

Shops and online sellers in Pakistan, Nigeria, India and elsewhere are shown forged transfer screenshots and hand over goods before the money arrives. Generator sites make fake receipts in minutes. This skill gives a quick second opinion.

## What it does

1. Claude reads the screenshot and writes the fields to JSON (`references/fields-shape.md`).
2. `scripts/check_receipt.py` checks:
   - Metadata: editing-app tag (Photoshop, PicsArt, Canva, Snapseed and others), creation vs modification time, future file times, JPEG re-save, unusual image shape.
   - Fields: future date, odd night hour, old date, odd amount separators, round amounts (weak), receiver name and account vs `--expect-name` / `--expect-account`, missing fields, visual oddities Claude noted.
3. Prints LIKELY FAKE, SUSPICIOUS or NO RED FLAGS with reasons, and appends a row to the CSV given by `--log`.
4. Optional `--urdu roman` or `--urdu script` prints a short line for shop staff.

## Install

```bash
git clone https://github.com/umerdarazkha-debug/fake-receipt-checker ~/.claude/skills/fake-receipt-checker
```

Needs `uv` (the script installs Pillow itself).

## Use

Ask Claude: "Check this payment screenshot, my shop name is X." Or run the script by hand, see `SKILL.md`.

## Test

`bash tests/run.sh` builds synthetic "DEMO WALLET" screenshots and checks exact verdicts. Offline.

## Limits

- A clean result is not proof of payment. Only your own app or bank statement proves the money arrived.
- Transaction ID formats are unverified; no official public format was found. Add rules only with a source.
- Scores and thresholds are judgement calls, not measured error rates.

## Who made this

Built by [Umer Daraz Khan](https://umerdarazkha-debug.github.io/), an SEO and AI search consultant. More free tools are on [my site](https://umerdarazkha-debug.github.io/#tools).

## License

MIT
