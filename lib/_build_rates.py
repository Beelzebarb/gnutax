"""Parse the canada.ca income-tax-rates JSON into per-year structured rates files.

For each year 2018-2026, emits lib/rates/{year}.json with:
    {
      "year": 2025,
      "federal": { "tax_brackets": [...] , "footnote": "..." },
      "provinces": {
        "ON": { "name": "Ontario", "tax_brackets": [...] },
        "QC": { ... },
        ...
      }
    }
"""
import json
import re
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = json.loads((ROOT / "lib" / "_raw_income_tax_rates.json").read_text(encoding="utf-8"))
OUT_DIR = ROOT / "data" / "rates"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Map element key -> (name, ISO-style code).  We only emit English variants.
PROVINCE_MAP = {
    "newfoundlandAndLabrador": ("Newfoundland and Labrador", "NL"),
    "princeEdwardIsland": ("Prince Edward Island", "PE"),
    "novaScotia": ("Nova Scotia", "NS"),
    "newBrunswick": ("New Brunswick", "NB"),
    "quebec": ("Quebec", "QC"),
    "ontario": ("Ontario", "ON"),
    "manitoba": ("Manitoba", "MB"),
    "saskatchewan": ("Saskatchewan", "SK"),
    "alberta": ("Alberta", "AB"),
    "britishColumbia": ("British Columbia", "BC"),
    "yukon": ("Yukon", "YT"),
    "northwestTerritories": ("Northwest Territories", "NT"),
    "nunavut": ("Nunavut", "NU"),
}

elements = RAW["properties"]["elements"]


def clean_text(s: str) -> str:
    s = re.sub(r"<sup\b[^>]*>.*?</sup>", "", s, flags=re.I | re.S)  # drop footnote markers
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = s.replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def parse_money(s: str) -> int | None:
    s = s.replace(",", "").replace("$", "")
    m = re.search(r"[-+]?\d+(?:\.\d+)?", s)
    return int(float(m.group())) if m else None


def parse_pct(s: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", s)
    return float(m.group(1)) / 100 if m else None


def parse_bracket_table(raw_html: str) -> list:
    """Parse a CRA rate table -> list of {"upper": int|null, "rate": float, "raw": str}."""
    # rows = ((rate_cell), (description_cell))
    rows = re.findall(r"(?is)<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>", raw_html)
    brackets = []
    prev_upper = 0
    for rate_cell, desc_cell in rows:
        rate_text = clean_text(rate_cell)
        desc_text = clean_text(desc_cell)
        rate = parse_pct(rate_text)
        # Upper bound: look for "up to $X" or "$X or less"
        upper = None
        m_up_to = re.search(r"up\s+to\s*\$?([\d,]+)", desc_text, re.I)
        m_or_less = re.search(r"\$?([\d,]+)\s*or\s+less", desc_text, re.I)
        m_over = re.search(r"over\s*\$?([\d,]+)\b(?!.*\bup\s+to)", desc_text, re.I)
        if m_up_to:
            upper = parse_money(m_up_to.group(1))
        elif m_or_less:
            upper = parse_money(m_or_less.group(1))
        # else: top bracket, no upper
        lower = prev_upper
        if upper is not None:
            prev_upper = upper
        brackets.append({
            "lower": lower,
            "upper": upper,
            "rate": rate,
            "rate_pct_string": rate_text,
            "description": desc_text,
        })
    return brackets


def main() -> None:
    # gather all years that appear
    all_years = set()
    for el in elements.values():
        all_years.update(el.get("variations", {}).keys())
    years = sorted(int(y) for y in all_years if y.isdigit())
    print(f"Years available: {years}")

    by_year: dict = {}
    for year in years:
        out = {
            "year": year,
            "currency": "CAD",
            "source": "https://www.canada.ca/api/assets/cra-arc/content-fragments/income-tax-rates.json",
            "federal": None,
            "provinces": {},
        }
        # federal
        fed_var = elements.get("federalRates", {}).get("variations", {}).get(str(year))
        if fed_var:
            raw = fed_var.get("value", "")
            out["federal"] = {
                "tax_brackets": parse_bracket_table(raw),
                "raw_html": raw,
            }
            # capture footnote text if any
            fn_m = re.search(r"(?is)<dd[^>]*>(.*?)</dd>", raw)
            if fn_m:
                out["federal"]["footnote"] = clean_text(fn_m.group(1))
        # provincial
        for key, (name, code) in PROVINCE_MAP.items():
            p_var = elements.get(key, {}).get("variations", {}).get(str(year))
            if not p_var:
                continue
            raw = p_var.get("value", "")
            entry = {
                "name": name,
                "code": code,
                "tax_brackets": parse_bracket_table(raw),
                "raw_html": raw,
            }
            # capture surtax if mentioned (Ontario/PE have surtaxes)
            if "surtax" in raw.lower():
                entry["has_surtax"] = True
            out["provinces"][code] = entry
        by_year[year] = out

        out_path = OUT_DIR / f"{year}.json"
        out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
        n_fed = len(out["federal"]["tax_brackets"]) if out["federal"] else 0
        n_prov = len(out["provinces"])
        print(f"  {year}: federal_brackets={n_fed} provinces={n_prov} -> {out_path.name}")

    # spot-check 2025
    print()
    print("=== 2025 federal brackets ===")
    for b in by_year[2025]["federal"]["tax_brackets"]:
        upper = f"${b['upper']:,}" if b["upper"] else "infinity"
        print(f"  {b['rate']*100:>5.1f}%  ${b['lower']:>9,}  ->  {upper}")

    print("=== 2025 Ontario brackets ===")
    for b in by_year[2025]["provinces"]["ON"]["tax_brackets"]:
        upper = f"${b['upper']:,}" if b["upper"] else "infinity"
        print(f"  {b['rate']*100:>5.2f}%  ${b['lower']:>9,}  ->  {upper}")


if __name__ == "__main__":
    main()
