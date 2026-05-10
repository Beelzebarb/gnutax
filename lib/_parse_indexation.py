"""Parse the canada.ca indexation page (17 tables) into per-year indexed amounts.

Each table has shape:
  Description | 2026 | 2025 | 2024 | 2023

Output: lib/_indexed_amounts.json with structure:
  {
    "2026": { "<table_caption>": { "<row_description>": "<value>" }, ... },
    "2025": ...
  }

Raw values are kept as-is so we can interpret pct vs dollars later.
"""
import json
import re
import html as htmllib
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "lib" / "_raw_indexation.html").read_text(encoding="utf-8")
OUT = ROOT / "lib" / "_indexed_amounts.json"


def clean(s: str) -> str:
    s = re.sub(r"<sup\b[^>]*>.*?</sup>", "", s, flags=re.I | re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    s = htmllib.unescape(s)
    s = s.replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def parse_table(t_html: str) -> dict | None:
    """Return {'caption': str, 'years': [...], 'rows': [{'description': str, 'values': [...]}]}."""
    cap_m = re.search(r"(?is)<caption[^>]*>(.*?)</caption>", t_html)
    caption = clean(cap_m.group(1)) if cap_m else ""

    head_m = re.search(r"(?is)<thead.*?</thead>", t_html)
    head = head_m.group(0) if head_m else ""
    if not head:
        return None
    th_cells = re.findall(r"(?is)<th[^>]*>(.*?)</th>", head)
    th_clean = [clean(c) for c in th_cells]
    if len(th_clean) < 2:
        return None
    # the first cell is "Description" or similar; remaining are years
    years = []
    for c in th_clean[1:]:
        m = re.search(r"\b(20\d{2})\b", c)
        years.append(m.group(1) if m else c)

    body_m = re.search(r"(?is)<tbody.*?</tbody>", t_html)
    body = body_m.group(0) if body_m else t_html
    rows_html = re.findall(r"(?is)<tr.*?</tr>", body)
    rows = []
    for rhtml in rows_html:
        cells = re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", rhtml)
        if not cells:
            continue
        desc = clean(cells[0])
        vals = [clean(c) for c in cells[1:]]
        if not desc:
            continue
        rows.append({"description": desc, "values": vals})
    return {"caption": caption, "years": years, "rows": rows}


def main() -> None:
    tables = re.findall(r"(?is)<table.*?</table>", HTML)
    print(f"Tables found: {len(tables)}")
    parsed = []
    for t in tables:
        p = parse_table(t)
        if p:
            parsed.append(p)

    # build year-major dict
    by_year: dict = defaultdict(dict)
    for tab in parsed:
        cap = tab["caption"] or "(uncaptioned)"
        for row in tab["rows"]:
            desc = row["description"]
            for i, year in enumerate(tab["years"]):
                if i >= len(row["values"]):
                    continue
                by_year[year].setdefault(cap, {})[desc] = row["values"][i]

    OUT.write_text(json.dumps(dict(sorted(by_year.items())), indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nWrote {OUT}")
    print(f"Years covered: {sorted(by_year.keys())}")
    print()
    if "2025" in by_year:
        print("=== 2025 captions and row counts ===")
        for cap, rows in by_year["2025"].items():
            print(f"  {cap}: {len(rows)} rows")
            for desc, val in list(rows.items())[:3]:
                print(f"    {desc[:60]} = {val}")


if __name__ == "__main__":
    main()
