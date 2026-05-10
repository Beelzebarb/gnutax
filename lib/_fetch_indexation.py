"""Fetch and inspect the canada.ca indexation-adjustment page."""
from curl_cffi import requests
from pathlib import Path
import re, html as htmllib

URL = "https://www.canada.ca/en/revenue-agency/services/tax/individuals/frequently-asked-questions-individuals/adjustment-personal-income-tax-benefit-amounts.html"
DEST = Path(__file__).resolve().parents[1] / "lib" / "_raw_indexation.html"
r = requests.get(URL, impersonate="chrome", timeout=30)
DEST.write_text(r.text, encoding="utf-8")
print(f"Saved {DEST} ({len(r.text):,} bytes)")

# Show all <h2> and <h3> headings within main
m = re.search(r"(?is)<main[^>]*>(.*?)</main>", r.text)
main = m.group(1) if m else r.text
print()
print("=== Headings ===")
for hm in re.finditer(r"(?is)<h([2-4])[^>]*>(.*?)</h\1>", main):
    plain = re.sub(r"<[^>]+>", " ", hm.group(2))
    plain = htmllib.unescape(plain).strip()
    if plain and plain != "Page details":
        print(f"  h{hm.group(1)}: {plain[:120]}")

# Show table count and first table structure
tables = re.findall(r"(?is)<table.*?</table>", main)
print()
print(f"=== Tables: {len(tables)} ===")
if tables:
    print("First table (first 2000 chars):")
    print(tables[0][:2000])
