"""Consolidate all sourced data into per-year lib/rates/{year}.json files.

Inputs:
    lib/_raw_income_tax_rates.json   - federal + 13 P/T tax brackets, 2013-2026
    lib/_indexed_amounts.json        - BPA, age amount, OAS, TFSA, CCB, etc., 2023-2026
    lib/_parsed_cpp.json             - CPP rates 1966-2026
    lib/_parsed_ei.json              - EI rates federal + QC, ~1996-2026

Output: lib/rates/{year}.json   (one file per year)
"""
import json
import re
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "lib"
OUT_DIR = ROOT / "data" / "rates"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


RAW_BRACKETS = load(LIB / "_raw_income_tax_rates.json")
INDEXED = load(LIB / "_indexed_amounts.json")
CPP = load(LIB / "_parsed_cpp.json")
EI = load(LIB / "_parsed_ei.json")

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


# --------------------------- helpers ---------------------------

def parse_money(s: str):
    if s is None:
        return None
    s = s.replace(",", "").replace("$", "").strip()
    if s.upper() in ("N/A", "NA", "—", ""):
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    return float(m.group()) if m else None


def parse_pct(s: str):
    if s is None:
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    if not m:
        return None
    return float(m.group()) / 100


def slugify_key(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s


def parse_brackets_html(raw_html: str) -> list:
    rows = re.findall(r"(?is)<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>", raw_html)
    brackets = []
    prev_upper = 0
    for rate_cell, desc_cell in rows:
        rate_text = re.sub(r"<[^>]+>", " ", rate_cell)
        rate_text = re.sub(r"\s+", " ", rate_text).strip()
        desc_text = re.sub(r"<[^>]+>", " ", desc_cell)
        desc_text = re.sub(r"\s+", " ", desc_text).strip()
        rate = parse_pct(rate_text)
        upper = None
        m_up_to = re.search(r"up\s+to\s*\$?([\d,]+)", desc_text, re.I)
        m_or_less = re.search(r"\$?([\d,]+)\s*or\s+less", desc_text, re.I)
        if m_up_to:
            upper = parse_money(m_up_to.group(1))
        elif m_or_less:
            upper = parse_money(m_or_less.group(1))
        lower = prev_upper
        if upper is not None:
            prev_upper = upper
        brackets.append({"lower": lower, "upper": upper, "rate": rate})
    return brackets


# --------------------------- builders ---------------------------

def build_federal(year: int) -> dict:
    elements = RAW_BRACKETS["properties"]["elements"]
    fed = elements.get("federalRates", {}).get("variations", {}).get(str(year))
    if not fed:
        return {}
    out = {
        "tax_brackets": parse_brackets_html(fed.get("value", "")),
        "non_refundable_credit_rate": None,
        "indexed_amounts": {},
    }
    # lowest bracket rate is the credit rate
    if out["tax_brackets"]:
        out["non_refundable_credit_rate"] = out["tax_brackets"][0]["rate"]
    # capture footnotes
    fn_m = re.search(r"(?is)<dd[^>]*>(.*?)</dd>", fed.get("value", ""))
    if fn_m:
        out["footnote"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fn_m.group(1))).strip()

    # merge indexed amounts (federal) — they're under various captions
    indexed = INDEXED.get(str(year), {})
    flattened: dict = {}
    for caption, rows in indexed.items():
        for desc, val in rows.items():
            key = f"{slugify_key(caption)}__{slugify_key(desc)}"
            flattened[key] = {
                "value_string": val,
                "caption": caption,
                "description": desc,
                "value_money": parse_money(val),
                "value_pct": parse_pct(val) if "%" in val else None,
            }
    out["indexed_amounts"] = flattened
    return out


def build_province(year: int, key: str) -> dict:
    elements = RAW_BRACKETS["properties"]["elements"]
    var = elements.get(key, {}).get("variations", {}).get(str(year))
    if not var:
        return {}
    name, code = PROVINCE_MAP[key]
    out = {
        "name": name,
        "code": code,
        "tax_brackets": parse_brackets_html(var.get("value", "")),
        "non_refundable_credit_rate": None,
    }
    if out["tax_brackets"]:
        out["non_refundable_credit_rate"] = out["tax_brackets"][0]["rate"]
    if "surtax" in var.get("value", "").lower():
        out["has_surtax"] = True
    return out


def build_cpp(year: int) -> dict:
    """Find the CPP row matching this year across all CPP tables."""
    for table in CPP:
        for row in table.get("rows", []):
            if not row:
                continue
            yr_cell = row[0].replace("New", "").strip()
            if yr_cell == str(year):
                # Map columns by table headers (which we know from inspection):
                # Year, Max pensionable, Basic exemption, Max contributory, Rate, Max contribution
                if len(row) >= 6:
                    return {
                        "max_pensionable": parse_money(row[1]),
                        "basic_exemption": parse_money(row[2]),
                        "max_contributory": parse_money(row[3]),
                        "rate_employee_employer": parse_pct(row[4]),
                        "max_contribution_employee": parse_money(row[5]),
                    }
    return {}


def build_ei(year: int) -> dict:
    """Federal EI plus Quebec-rate variant."""
    out: dict = {}
    for table in EI:
        cap = table.get("caption", "").lower()
        is_qc = "quebec" in cap
        target_key = "quebec" if is_qc else "federal"
        for row in table.get("rows", []):
            if not row:
                continue
            yr_cell = row[0].replace("New", "").strip()
            if yr_cell == str(year):
                if len(row) >= 5:
                    out[target_key] = {
                        "max_insurable": parse_money(row[1]),
                        "rate": parse_pct(row[2]),
                        "max_premium_employee": parse_money(row[3]),
                        "max_premium_employer": parse_money(row[4]),
                    }
    return out


# --------------------------- main ---------------------------

def main() -> None:
    elements = RAW_BRACKETS["properties"]["elements"]
    all_years = set()
    for el in elements.values():
        all_years.update(el.get("variations", {}).keys())
    years = sorted(int(y) for y in all_years if y.isdigit())

    for year in years:
        out = {
            "year": year,
            "currency": "CAD",
            "sources": {
                "brackets": "https://www.canada.ca/api/assets/cra-arc/content-fragments/income-tax-rates.json",
                "indexed_amounts": "https://www.canada.ca/en/revenue-agency/services/tax/individuals/frequently-asked-questions-individuals/adjustment-personal-income-tax-benefit-amounts.html",
                "cpp": "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/payroll/payroll-deductions-contributions/canada-pension-plan-cpp/cpp-contribution-rates-maximums-exemptions.html",
                "ei": "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/payroll/payroll-deductions-contributions/employment-insurance-ei/ei-premium-rates-maximums.html",
            },
            "federal": build_federal(year),
            "cpp": build_cpp(year),
            "ei": build_ei(year),
            "provinces": {},
        }
        for key, (name, code) in PROVINCE_MAP.items():
            p = build_province(year, key)
            if p:
                out["provinces"][code] = p

        path = OUT_DIR / f"{year}.json"
        path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    # spot-check 2025
    print("=== 2025 summary ===")
    y25 = json.loads((OUT_DIR / "2025.json").read_text(encoding="utf-8"))
    print(f"  federal brackets: {len(y25['federal']['tax_brackets'])}")
    print(f"  federal lowest rate (credit rate): {y25['federal']['non_refundable_credit_rate']}")
    print(f"  federal indexed-amount keys: {len(y25['federal']['indexed_amounts'])}")
    print(f"  CPP: {y25['cpp']}")
    print(f"  EI federal: {y25['ei'].get('federal')}")
    print(f"  EI Quebec:  {y25['ei'].get('quebec')}")
    print(f"  provinces:  {sorted(y25['provinces'].keys())}")
    print(f"\nFiles written: {len(list(OUT_DIR.glob('*.json')))}")


if __name__ == "__main__":
    main()
