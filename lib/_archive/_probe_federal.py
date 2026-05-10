from curl_cffi import requests
import re

URL = "https://www.canada.ca/en/revenue-agency/services/tax/individuals/frequently-asked-questions-individuals/canadian-income-tax-rates-individuals-current-previous-years.html"
r = requests.get(URL, impersonate="chrome", timeout=30)
html = r.text
m = re.search(r"(?is)<main[^>]*>(.*?)</main>", html)
main = m.group(1) if m else html
# look for the structure of brackets
print("=== headings ===")
for hm in re.finditer(r"(?is)<h([1-6])[^>]*>(.*?)</h\1>", main):
    plain = re.sub(r"<[^>]+>", " ", hm.group(2))
    plain = re.sub(r"\s+", " ", plain).strip()
    if plain:
        print(f"  h{hm.group(1)}: {plain[:100]}")

print()
print("=== context around '15%' (federal lowest rate) ===")
for hm in re.finditer(r"15%", main):
    start = max(0, hm.start() - 200)
    end = min(len(main), hm.end() + 200)
    snippet = re.sub(r"<[^>]+>", " ", main[start:end])
    snippet = re.sub(r"\s+", " ", snippet).strip()
    print(f"  ... {snippet[:300]} ...")
    break  # just first occurrence
