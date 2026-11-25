# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow"]
# ///
"""Check a payment screenshot and its extracted fields for forgery signs.

Usage:
  uv run --python 3.12 scripts/check_receipt.py --image shot.png --fields fields.json \
      --log audit.csv [--expect-name "Demo Shop"] [--expect-account 03001234567] \
      [--urdu roman|script] [--now 2026-11-26T12:00:00] [--json]
"""
import argparse, csv, datetime as dt, difflib, hashlib, json, os, re, sys

NOTICE = ("Only your own app or bank statement proves the money arrived. "
          "Check it before handing over goods.")
EDIT_APPS = ["photoshop", "picsart", "canva", "snapseed", "gimp", "lightroom", "pixlr",
             "photopea", "paint.net", "affinity", "fotor", "befunky", "ibis paint",
             "procreate", "inshot", "picsay", "photoroom", "remini", "faceapp", "vsco"]
# Common phone screenshot widths (px). Weak hint only, not a rule.
PHONE_WIDTHS = {720, 750, 828, 1080, 1125, 1170, 1179, 1242, 1284, 1290, 1440, 1080, 540, 640}
REQUIRED = ["amount", "transaction_id", "date_time", "receiver_name", "status_text"]
DATE_FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%d %b %Y %I:%M %p",
                "%d %b %Y %H:%M", "%d %B %Y %I:%M %p", "%d %B %Y %H:%M", "%d/%m/%Y %H:%M:%S",
                "%d/%m/%Y %H:%M", "%d/%m/%Y %I:%M %p", "%d-%m-%Y %H:%M", "%b %d, %Y %I:%M %p",
                "%d %b %Y, %I:%M %p", "%d %b %Y"]

URDU = {
    "LIKELY FAKE": {"roman": "Khabardar: yeh receipt jali lagti hai. Maal na dein. Apni app ya bank statement mein paise check karein.",
                    "script": "خبردار: یہ رسید جعلی لگتی ہے۔ سامان نہ دیں۔ اپنی ایپ یا بینک اسٹیٹمنٹ میں پیسے چیک کریں۔"},
    "SUSPICIOUS": {"roman": "Shak wali receipt hai. Pehle apni app ya bank statement mein paise dekhein, phir maal dein.",
                   "script": "شک والی رسید ہے۔ پہلے اپنی ایپ یا بینک اسٹیٹمنٹ میں پیسے دیکھیں، پھر سامان دیں۔"},
    "NO RED FLAGS": {"roman": "Koi saaf alamat nahin mili, lekin sirf apni app ya bank statement se paise confirm hote hain.",
                     "script": "کوئی واضح علامت نہیں ملی، لیکن پیسے صرف آپ کی اپنی ایپ یا بینک اسٹیٹمنٹ سے ثابت ہوتے ہیں۔"},
}


def parse_exif_time(s):
    try:
        return dt.datetime.strptime(str(s).strip(), "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None


def metadata_checks(path, now):
    from PIL import Image
    out = []  # (points, reason)
    notes = []
    with Image.open(path) as im:
        fmt, (w, h) = im.format, im.size
        info = dict(im.info)
        exif = im.getexif()
        base = {k: v for k, v in exif.items()}
        try:
            sub = exif.get_ifd(0x8769)
        except Exception:
            sub = {}
        soft_vals = [base.get(305), info.get("Software"), info.get("software")]
        for sv in soft_vals:
            if not sv:
                continue
            sv = str(sv)
            if any(a in sv.lower() for a in EDIT_APPS):
                out.append((3, f"Image was edited with {sv} (software tag in file metadata)."))
            else:
                notes.append(f"Software tag present: {sv}")
        created = parse_exif_time(sub.get(36867) or sub.get(36868))
        modified = parse_exif_time(base.get(306))
        if created and modified and abs((modified - created).total_seconds()) > 60:
            out.append((2, f"File was modified {modified} after it was created {created} (EXIF times differ)."))
        for t, label in ((created, "creation"), (modified, "modification")):
            if t and t > now + dt.timedelta(minutes=5):
                out.append((2, f"File {label} time {t} is in the future."))
        if fmt == "JPEG":
            out.append((1, "Screenshot is a JPEG. Phone screenshots are usually PNG, so this may be a re-save."))
        if w % 1 == 0 and h > 0:
            ratio = h / w
            if w < h and not (1.6 <= ratio <= 2.5):
                out.append((1, f"Image shape {w}x{h} does not look like a phone screenshot."))
            elif w >= h:
                out.append((1, f"Image is landscape ({w}x{h}). Wallet screenshots are normally portrait."))
            elif w not in PHONE_WIDTHS:
                out.append((1, f"Width {w}px is not a common phone screenshot width (weak hint)."))
        if not exif and fmt == "PNG":
            notes.append("No EXIF data (normal for phone screenshots).")
    return out, notes, {"format": fmt, "size": [w, h]}


def parse_date(s):
    s = str(s).strip()
    for f in DATE_FORMATS:
        try:
            return dt.datetime.strptime(s, f), ("%H" in f or "%I" in f)
        except ValueError:
            pass
    return None, False


def norm_name(s):
    return re.sub(r"[^a-z ]", "", str(s).lower()).split()


def names_match(a, b):
    ta, tb = norm_name(a), norm_name(b)
    if not ta or not tb:
        return False
    if set(tb) <= set(ta) or set(ta) <= set(tb):
        return True
    return difflib.SequenceMatcher(None, " ".join(ta), " ".join(tb)).ratio() >= 0.8


def account_match(masked, expected):
    m = re.sub(r"[^0-9A-Za-z*xX•#]", "", str(masked))
    e = re.sub(r"[^0-9A-Za-z]", "", str(expected))
    if not m or not e:
        return None
    if len(m) == len(e):
        pat = "".join("." if c in "*xX•#" else re.escape(c) for c in m)
        return re.fullmatch(pat, e, re.IGNORECASE) is not None
    vis = re.sub(r"[*xX•#]", "", m)
    # lengths differ: compare visible digits at the ends
    parts = re.split(r"[*xX•#]+", m)
    pre, suf = parts[0], parts[-1]
    return e.startswith(pre) and e.endswith(suf)


def parse_amount(s):
    """Return (value or None, [problems])."""
    raw = str(s)
    probs = []
    digits = re.sub(r"[^\d.,]", "", raw)
    if not re.search(r"\d", digits):
        return None, ["no digits"]
    if re.search(r"\d,\d{1,2}(?!\d)(?!,)", digits) and "." not in digits:
        probs.append("comma used like a decimal point")
    if "," in digits:
        groups = digits.split(".")[0].split(",")
        if not (1 <= len(groups[0]) <= 3 and all(len(g) == 3 for g in groups[1:])):
            probs.append("thousands separators are in odd places")
    if "." in digits:
        dec = digits.split(".")[-1]
        if len(dec) not in (1, 2) or digits.count(".") > 1:
            probs.append("decimals are not 1 or 2 digits")
    try:
        v = float(digits.replace(",", "")) if not probs or "odd" not in " ".join(probs) else float(digits.replace(",", ""))
    except ValueError:
        return None, probs + ["could not read the number"]
    return v, probs


def field_checks(f, now, expect_name, expect_account):
    out, unverified = [], []
    missing = [k for k in REQUIRED if not str(f.get(k) or "").strip()]
    if missing:
        out.append((min(len(missing), 3), "Missing fields that genuine receipts show: " + ", ".join(missing) + "."))
    # amount
    if str(f.get("amount") or "").strip():
        v, probs = parse_amount(f["amount"])
        if probs:
            out.append((2, f"Amount '{f['amount']}' formatting is odd: " + "; ".join(probs) + "."))
        if v is not None and v >= 1000 and v % 1000 == 0:
            out.append((1, f"Amount {f['amount']} is a round number (weak signal, many real payments are round too)."))
    # date
    if str(f.get("date_time") or "").strip():
        d, has_time = parse_date(f["date_time"])
        if d is None:
            out.append((1, f"Date '{f['date_time']}' is in a format this checker cannot read. Check it by eye."))
        else:
            if d > now + dt.timedelta(minutes=5):
                out.append((3, f"Date {f['date_time']} is in the future."))
            elif has_time and 2 <= d.hour < 5:
                out.append((1, f"Payment time {d:%H:%M} is in the dead of night (weak signal)."))
            elif (now - d).days > 30:
                out.append((1, f"Date {f['date_time']} is more than 30 days old. Why show it now?"))
    # transaction id: only generic sanity, no per-app format verified
    tid = str(f.get("transaction_id") or "").strip()
    if tid:
        unverified.append(f"UNVERIFIED RULE: no official per-app transaction ID format found for '{f.get('app_name') or 'this app'}'. "
                          "Check the ID inside your own app. See references/rules-transaction-ids.json.")
        compact = re.sub(r"\W", "", tid)
        if len(compact) < 6:
            out.append((1, f"Transaction ID '{tid}' is very short."))
        elif len(set(compact)) == 1 or compact in "0123456789012345678901234567890" or compact in "9876543210987654321":
            out.append((2, f"Transaction ID '{tid}' is a repeated or counting pattern."))
    # expectations
    if expect_name:
        rn = f.get("receiver_name")
        if rn and not names_match(rn, expect_name):
            out.append((3, f"Receiver name does not match: receipt shows '{rn}', you expected '{expect_name}'."))
        elif not rn:
            out.append((1, "Receiver name is missing, so it cannot be compared with the expected name."))
    if expect_account:
        ra = f.get("receiver_account_masked")
        if ra:
            ok = account_match(ra, expect_account)
            if ok is False:
                out.append((3, f"Receiver account does not match: receipt shows '{ra}', you expected '{expect_account}'."))
        else:
            out.append((1, "Receiver account is missing, so it cannot be compared with the expected account."))
    # visual oddities written by Claude
    odd = f.get("visual_oddities") or []
    if isinstance(odd, str):
        odd = [odd]
    for o in odd:
        out.append((2, f"Visual oddity noticed: {o}"))
    return out, unverified


def verdict(score):
    return "LIKELY FAKE" if score >= 5 else "SUSPICIOUS" if score >= 2 else "NO RED FLAGS"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--fields", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--expect-name")
    ap.add_argument("--expect-account")
    ap.add_argument("--urdu", choices=["roman", "script"])
    ap.add_argument("--now", help="override current time, ISO format (for tests)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    now = dt.datetime.fromisoformat(a.now) if a.now else dt.datetime.now()
    try:
        fields = json.load(open(a.fields, encoding="utf-8"))
    except Exception as e:
        print(f"ERROR: cannot read fields JSON: {e}", file=sys.stderr); sys.exit(2)
    if not isinstance(fields, dict):
        print("ERROR: fields JSON must be an object", file=sys.stderr); sys.exit(2)
    try:
        mflags, notes, meta = metadata_checks(a.image, now)
    except Exception as e:
        print(f"ERROR: cannot open image: {e}", file=sys.stderr); sys.exit(2)
    fflags, unverified = field_checks(fields, now, a.expect_name, a.expect_account)
    flags = sorted(mflags + fflags, key=lambda x: -x[0])
    score = sum(p for p, _ in flags)
    v = verdict(score)
    sha = hashlib.sha256(open(a.image, "rb").read()).hexdigest()
    new = not os.path.exists(a.log)
    with open(a.log, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["checked_at", "image", "sha256", "app_name", "amount", "transaction_id", "verdict", "score", "reasons"])
        w.writerow([dt.datetime.now().isoformat(timespec="seconds"), os.path.basename(a.image), sha,
                    fields.get("app_name", ""), fields.get("amount", ""), fields.get("transaction_id", ""),
                    v, score, " | ".join(r for _, r in flags)])
    if a.json:
        print(json.dumps({"verdict": v, "score": score, "reasons": [r for _, r in flags],
                          "notes": notes + unverified, "image": meta, "notice": NOTICE}, indent=2))
        return
    print(f"VERDICT: {v}  (score {score})")
    for p, r in flags:
        print(f"  [+{p}] {r}")
    if not flags:
        print("  No red flags found by these checks.")
    for n in notes + unverified:
        print(f"  note: {n}")
    if a.urdu:
        print(URDU[v][a.urdu])
    print(NOTICE)


if __name__ == "__main__":
    main()
