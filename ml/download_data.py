"""Download the UCI SMS Spam Collection (5,574 labeled SMS messages).

Source: https://archive.ics.uci.edu/dataset/228/sms+spam+collection
Output: ml/data/sms.tsv  (columns: label \t text, label is "ham" or "spam")
"""

import io
import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"
OUT = Path(__file__).parent / "data" / "sms.tsv"


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {URL} ...")
    with urllib.request.urlopen(URL, timeout=60) as resp:
        payload = resp.read()
    with zipfile.ZipFile(io.BytesIO(payload)) as zf:
        OUT.write_bytes(zf.read("SMSSpamCollection"))
    lines = OUT.read_text(encoding="utf-8", errors="replace").splitlines()
    print(f"Saved {len(lines)} messages to {OUT}")


if __name__ == "__main__":
    main()
