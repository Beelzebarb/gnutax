from curl_cffi import requests
import re

URL = "https://www.canada.ca/en/revenue-agency/services/tax/individuals/frequently-asked-questions-individuals/canadian-income-tax-rates-individuals-current-previous-years.html"
r = requests.get(URL, impersonate="chrome", timeout=30)
html = r.text
# Find what's between "2026 federal income tax rates" and the next h2
m = re.search(r"(?is)2026 federal income tax rates(.*?)(<h2|</main)", html)
if m:
    chunk = m.group(1)
    print(f"chunk size: {len(chunk)}")
    plain = re.sub(r"<[^>]+>", " ", chunk)
    plain = re.sub(r"\s+", " ", plain).strip()
    print(plain[:2500])
print()
print("=" * 60)
print("=== look for any 'bracket' or 'taxable income' table-ish text ===")
m = re.search(r"(?is)Previous year income tax rates(.*?)(?=<h2 (?:class|id)|</main)", html)
if m:
    chunk = m.group(1)
    plain = re.sub(r"<[^>]+>", " ", chunk)
    plain = re.sub(r"\s+", " ", plain).strip()
    print(plain[:2500])
