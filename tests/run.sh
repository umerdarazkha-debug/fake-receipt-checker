#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
PY="uv run --python 3.12 scripts/check_receipt.py"
NOW="2026-11-26T12:00:00"
LOG="$(mktemp -d)/audit.csv"
F=tests/fixtures
fail=0
uv run --python 3.12 tests/build_fixtures.py >/dev/null || { echo "fixture build failed"; exit 1; }
expect() { # label, haystack, needle
  if grep -qF -- "$3" <<<"$2"; then echo "ok   $1"; else echo "FAIL $1: missing '$3'"; fail=1; fi; }
refute() {
  if grep -qF -- "$3" <<<"$2"; then echo "FAIL $1: should not contain '$3'"; fail=1; else echo "ok   $1"; fi; }

out=$($PY --image $F/clean.png --fields $F/clean.json --log "$LOG" --now $NOW \
  --expect-name "Ayesha Traders" --expect-account 03001234567 --urdu roman)
expect clean-verdict "$out" "VERDICT: NO RED FLAGS  (score 0)"
refute clean-no-mismatch "$out" "does not match"
expect clean-notice "$out" "Only your own app or bank statement proves the money arrived."
expect clean-urdu "$out" "Koi saaf alamat"
expect clean-unverified "$out" "UNVERIFIED RULE"

out=$($PY --image $F/edited.png --fields $F/edited.json --log "$LOG" --now $NOW \
  --expect-name "Ayesha Traders" --expect-account 03001234567 --urdu script)
expect edited-verdict "$out" "VERDICT: LIKELY FAKE"
expect edited-software "$out" "edited with Adobe Photoshop"
expect edited-name "$out" "Receiver name does not match"
expect edited-account "$out" "Receiver account does not match"
expect edited-future "$out" "is in the future"
expect edited-exif-times "$out" "EXIF times differ"
expect edited-pattern "$out" "repeated or counting pattern"
expect edited-urdu "$out" "جعلی"

out=$($PY --image $F/oddities.png --fields $F/oddities.json --log "$LOG" --now $NOW \
  --expect-name "Ayesha Traders")
expect odd-verdict "$out" "VERDICT: SUSPICIOUS  (score 4)"
expect odd-reason "$out" "different font"

# same clean image checked against the wrong merchant: mismatch must be caught
out=$($PY --image $F/clean.png --fields $F/clean.json --log "$LOG" --now $NOW --expect-name "Other Store")
expect wrongmerchant "$out" "Receiver name does not match"

# bad input must fail
$PY --image $F/clean.png --fields /nonexistent.json --log "$LOG" >/dev/null 2>&1 && { echo "FAIL bad-json accepted"; fail=1; } || echo "ok   bad-json rejected"

# audit log
rows=$(($(wc -l <"$LOG")))
[ "$rows" -eq 5 ] && echo "ok   log-rows" || { echo "FAIL log rows=$rows expected 5 (header + 4)"; fail=1; }
grep -q "LIKELY FAKE" "$LOG" && echo "ok   log-verdict" || { echo "FAIL log verdict"; fail=1; }

[ $fail -eq 0 ] && echo "ALL PASS" || { echo "FAILED"; exit 1; }
