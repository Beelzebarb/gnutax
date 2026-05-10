"""Fetch and parse CPP + EI rate tables from canada.ca."""
import json
import re
import html as htmllib
from pathlib import Path
from curl_cffi import requests

ROOT = Path(__file__).resolve().parents[1]

URLS = {
    "cpp": "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/payroll/payroll-deductions-contributions/canada-pension-plan-cpp/cpp-contribution-rates-maximums-exemptions.html",
    "ei":  "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/payroll/payroll-deductions-contributions/employment-insurance-ei/ei-premium-rates-maximums.html",
    "qpp": "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/payroll/payroll-deductions-contributions/quebec-pension-plan-qpp.html",
    "qpip":"https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/payroll/payroll-deductions-contributions/quebec-parental-insurance-plan-qpip.html",
}


def clean(s: str) -> str:
    s = re.sub(r"<sup\b[^>]*>.*?</sup>", "", s, flags=re.I | re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    s = htmllib.unescape(s)
    s = s.replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def parse_tables(html: str) -> list:
    """Return list of {caption, headers, rows}."""
    out = []
    for t in re.findall(r"(?is)<table.*?</table>", html):
        cap_m = re.search(r"(?is)<caption[^>]*>(.*?)</caption>", t)
        caption = clean(cap_m.group(1)) if cap_m else ""
        head_m = re.search(r"(?is)<thead.*?</thead>", t)
        head_html = head_m.group(0) if head_m else t
        th = [clean(c) for c in re.findall(r"(?is)<th[^>]*>(.*?)</th>", head_html)]
        body_m = re.search(r"(?is)<tbody.*?</tbody>", t)
        body = body_m.group(0) if body_m else t
        rows = []
        for rhtml in re.findall(r"(?is)<tr.*?</tr>", body):
            cells = re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", rhtml)
            cells_clean = [clean(c) for c in cells]
            if cells_clean and any(cells_clean):
                rows.append(cells_clean)
        out.append({"caption": caption, "headers": th, "rows": rows})
    return out


def main() -> None:
    for name, url in URLS.items():
        print(f"--- {name} ---")
        r = requests.get(url, impersonate="chrome", timeout=30)
        if r.status_code != 200:
            print(f"  HTTP {r.status_code}, skipping")
            continue
        raw_path = ROOT / "lib" / f"_raw_{name}.html"
        raw_path.write_text(r.text, encoding="utf-8")
        m = re.search(r"(?is)<main[^>]*>(.*?)</main>", r.text)
        main_html = m.group(1) if m else r.text
        tables = parse_tables(main_html)
        out_path = ROOT / "lib" / f"_parsed_{name}.json"
        out_path.write_text(json.dumps(tables, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  saved {raw_path.name} + {out_path.name}: {len(tables)} tables")
        for t in tables[:3]:
            print(f"    caption='{t['caption'][:60]}' headers={t['headers'][:6]} rows={len(t['rows'])}")
            for r in t["rows"][:2]:
                print(f"      sample row: {r[:6]}")


if __name__ == "__main__":
    main()
