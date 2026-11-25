# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow"]
# ///
"""Build synthetic DEMO WALLET screenshots and matching field JSONs. No real logos."""
import json, os
from PIL import Image, ImageDraw, ImageFont

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
os.makedirs(D, exist_ok=True)


def shot(path, lines, exif_software=None, exif_date=None, fmt="PNG"):
    im = Image.new("RGB", (1080, 2400), "white")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1080, 300], fill=(200, 60, 60))
    try:
        font = ImageFont.load_default(size=48)
    except TypeError:
        font = ImageFont.load_default()
    d.text((60, 120), "DEMO WALLET", fill="white", font=font)
    y = 450
    for ln in lines:
        d.text((60, y), ln, fill="black", font=font)
        y += 110
    kw = {}
    if exif_software or exif_date:
        ex = Image.Exif()
        if exif_software:
            ex[305] = exif_software
        if exif_date:
            ex[306] = exif_date
        if exif_date:
            ex.get_ifd(0x8769)[36867] = "2026:11:25 09:00:00"
        kw["exif"] = ex
    im.save(path, fmt, **kw)


clean = dict(app_name="DEMO WALLET", amount="4,750.00", currency="PKR", sender_name="Demo Buyer",
             receiver_name="Ayesha Traders", receiver_account_masked="0300*****67",
             transaction_id="DM48213907165", date_time="2026-11-25 14:32:10", fee="0.00",
             balance_shown="12,300.50", status_text="Transaction successful", visual_oddities=[])
shot(f"{D}/clean.png", ["Sent PKR 4,750.00", "To: Ayesha Traders", "Acct 0300*****67", "ID DM48213907165",
                        "2026-11-25 14:32:10", "Successful"])
json.dump(clean, open(f"{D}/clean.json", "w"), indent=2)

fake = dict(clean, receiver_name="Bilal Mobile Shop", amount="25,000.00",
            transaction_id="111111111111", date_time="2027-03-01 03:15:00",
            receiver_account_masked="0345*****90", visual_oddities=[])
shot(f"{D}/edited.png", ["Sent PKR 25,000.00", "To: Bilal Mobile Shop", "Acct 0345*****90",
                         "ID 111111111111", "2027-03-01 03:15:00", "Successful"],
     exif_software="Adobe Photoshop 25.0", exif_date="2026:11:25 14:40:00")
json.dump(fake, open(f"{D}/edited.json", "w"), indent=2)

odd = dict(clean, visual_oddities=["amount digits are sharp but the rest of the screen is blurry",
                                   "receiver name uses a different font from the other lines"])
shot(f"{D}/oddities.png", ["Sent PKR 4,750.00", "To: Ayesha Traders", "Acct 0300*****67", "ID DM48213907165",
                           "2026-11-25 14:32:10", "Successful"])
json.dump(odd, open(f"{D}/oddities.json", "w"), indent=2)
print("fixtures built in", D)
