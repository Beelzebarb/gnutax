"""Download Ontario Taxation Act 2007 + Manitoba Income Tax Act HTML."""
import sys
from pathlib import Path

from curl_cffi import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "law"

ON_URL = "https://www.ontario.ca/laws/statute/07t11"
MB_URL = "https://web2.gov.mb.ca/laws/statutes/ccsm/i010e.php"


def fetch(url: str, dst: Path) -> int:
    r = requests.get(url, impersonate="chrome", timeout=120)
    r.raise_for_status()
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(r.content)
    return len(r.content)


def main() -> None:
    on_dst = OUT / "on" / "taxation_act_2007.html"
    n = fetch(ON_URL, on_dst)
    print(f"ON: {n:,} bytes -> {on_dst}")

    mb_dst = OUT / "mb" / "income_tax_act.html"
    n = fetch(MB_URL, mb_dst)
    print(f"MB: {n:,} bytes -> {mb_dst}")


if __name__ == "__main__":
    main()
