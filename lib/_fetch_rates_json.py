"""Fetch the canada.ca income-tax-rates JSON and inspect its shape."""
from curl_cffi import requests
import json
from pathlib import Path

URL = "https://www.canada.ca/api/assets/cra-arc/content-fragments/income-tax-rates.json"
r = requests.get(URL, impersonate="chrome", timeout=30)
print(f"HTTP {r.status_code}, size={len(r.content):,}")
print()

OUT = Path(__file__).resolve().parents[1] / "lib" / "_raw_income_tax_rates.json"
OUT.write_bytes(r.content)
print(f"Saved to {OUT}")

data = r.json()
# show top-level shape
def shape(o, depth=0, max_depth=4):
    indent = "  " * depth
    if depth > max_depth:
        return
    if isinstance(o, dict):
        for k, v in list(o.items())[:6]:
            t = type(v).__name__
            if isinstance(v, (dict, list)):
                length = len(v)
                print(f"{indent}{k}: {t}({length})")
                shape(v, depth + 1, max_depth)
            else:
                vrepr = repr(v)
                if len(vrepr) > 100:
                    vrepr = vrepr[:100] + "..."
                print(f"{indent}{k}: {vrepr}")
    elif isinstance(o, list) and o:
        print(f"{indent}[0]:")
        shape(o[0], depth + 1, max_depth)

shape(data)
