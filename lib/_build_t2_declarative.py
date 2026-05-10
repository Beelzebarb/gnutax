"""Build lib/forms/t2.declarative.json from extracted T4012 chapter content.

T2 line numbers are mostly 3-digit (060, 200, 700, 770) covering identification,
income calculations, taxable income, federal tax, credits, balance owing.

Hard-code the major calculation lines; scaffold the rest from extracted data.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = json.loads((ROOT / "docs" / "extracted" / "guides" / "t4012.json").read_text(encoding="utf-8"))
OUT = ROOT / "lib" / "forms" / "t2.declarative.json"

# T2 step structure (high-level)
STEPS = [
    {"step": 1, "title": "Identification",                                   "section": "identification"},
    {"step": 2, "title": "Attachments / additional information",             "section": "attachments"},
    {"step": 3, "title": "Net income or loss for income tax purposes",      "section": "income"},
    {"step": 4, "title": "Taxable income",                                   "section": "taxable_income"},
    {"step": 5, "title": "Small business deduction",                         "section": "small_business"},
    {"step": 6, "title": "General tax reduction",                            "section": "general_reduction"},
    {"step": 7, "title": "Refundable portion of Part I tax",                 "section": "refundable_taxes"},
    {"step": 8, "title": "Federal credits + tax",                            "section": "federal_tax"},
    {"step": 9, "title": "Provincial / territorial tax",                     "section": "provincial_tax"},
    {"step": 10, "title": "Summary of tax + refund / balance owing",         "section": "balance"},
]

# Curated T2 lines with proper sources/formulas. Numbers come from T2 schedule + return forms.
KNOWN_LINES: dict = {
    # ===== Identification =====
    "001":  {"title": "Business number",                "type": "code",   "step": 1},
    "010":  {"title": "Operating name (if different)",  "type": "text",   "step": 1},
    "020":  {"title": "Mailing address",                "type": "text",   "step": 1},
    "060":  {"title": "Tax year start",                 "type": "date",   "step": 1},
    "061":  {"title": "Tax year end",                   "type": "date",   "step": 1},
    "063":  {"title": "First year of filing after incorporation", "type": "boolean", "step": 1},
    "080":  {"title": "Date of incorporation",          "type": "date",   "step": 1},
    "082":  {"title": "Type of corporation",            "type": "code",   "step": 1},
    "085":  {"title": "Province / territory of jurisdiction", "type": "code", "step": 1},

    # ===== Net income for tax purposes =====
    "300":  {"title": "Net income / loss for income tax purposes",
              "type": "money", "step": 3,
              "source": {"kind": "from_form", "form": "Schedule_1"}},
    "311":  {"title": "Charitable donations (Schedule 2)", "type": "money", "step": 3,
              "source": {"kind": "from_form", "form": "Schedule_2"}},
    "313":  {"title": "Cultural gifts",                  "type": "money", "step": 3,
              "source": {"kind": "from_form", "form": "Schedule_2"}},
    "320":  {"title": "Taxable dividends deductible under section 112 or 113",
              "type": "money", "step": 3,
              "source": {"kind": "from_form", "form": "Schedule_3"}},
    "325":  {"title": "Part VI.1 dividends paid", "type": "money", "step": 3},
    "331":  {"title": "Non-capital losses of prior years (Schedule 4)",
              "type": "money", "step": 3,
              "source": {"kind": "from_form", "form": "Schedule_4"}},
    "332":  {"title": "Net capital losses of prior years (Schedule 4)",
              "type": "money", "step": 3,
              "source": {"kind": "from_form", "form": "Schedule_4"}},
    "335":  {"title": "Limited partnership losses of prior years (Schedule 4)",
              "type": "money", "step": 3,
              "source": {"kind": "from_form", "form": "Schedule_4"}},
    "340":  {"title": "Restricted farm losses of prior years (Schedule 4)",
              "type": "money", "step": 3,
              "source": {"kind": "from_form", "form": "Schedule_4"}},
    "350":  {"title": "Farm losses of prior years (Schedule 4)",
              "type": "money", "step": 3,
              "source": {"kind": "from_form", "form": "Schedule_4"}},
    "352":  {"title": "Add: section 110.5 / 115(1)(c) increase",
              "type": "money", "step": 3},
    "360":  {"title": "Taxable income",
              "type": "money", "step": 4,
              "source": {"kind": "computed",
                          "formula": "max(0, line_300 - line_311 - line_313 - line_320 - line_325 - line_331 - line_332 - line_335 - line_340 - line_350 + line_352)"}},

    # ===== Small business deduction =====
    "400":  {"title": "Income from active business carried on in Canada",
              "type": "money", "step": 5},
    "405":  {"title": "Taxable income for small business deduction",
              "type": "money", "step": 5},
    "410":  {"title": "Business limit",
              "type": "money", "step": 5,
              "source": {"kind": "rate_lookup",
                          "ref": "@rates.federal.t2_small_business_limit"}},
    "415":  {"title": "Reduced business limit",
              "type": "money", "step": 5},
    "430":  {"title": "Small business deduction",
              "type": "money", "step": 5,
              "source": {"kind": "computed",
                          "formula": "min(line_400, line_405, line_415) * @rates.federal.t2_sbd_rate"}},

    # ===== General tax reduction =====
    "608":  {"title": "Federal tax abatement",
              "type": "money", "step": 8,
              "source": {"kind": "computed", "formula": "line_360 * 10%"}},
    "638":  {"title": "Investment tax credit (Schedule 31)", "type": "money", "step": 8,
              "source": {"kind": "from_form", "form": "Schedule_31"}},
    "639":  {"title": "Federal logging tax credit", "type": "money", "step": 8},
    "648":  {"title": "Federal qualifying environmental trust tax credit",
              "type": "money", "step": 8},
    "700":  {"title": "Net amount of Part I tax payable",
              "type": "money", "step": 10,
              "source": {"kind": "computed",
                          "formula": "line_360 * @rates.federal.t2_corporate_rate - line_430 - line_608 - line_638 - line_639 - line_648"}},
    "720":  {"title": "Provincial / territorial tax payable",
              "type": "money", "step": 9,
              "source": {"kind": "from_form", "form": "Form_428_corp"}},
    "770":  {"title": "Total tax payable",
              "type": "money", "step": 10,
              "source": {"kind": "computed",
                          "formula": "line_700 + line_720 + other_part_taxes"}},
    "780":  {"title": "Total credits paid",
              "type": "money", "step": 10},
    "784":  {"title": "Refund",
              "type": "money", "step": 10,
              "source": {"kind": "computed",
                          "formula": "max(0, line_780 - line_770)"}},
    "788":  {"title": "Balance owing",
              "type": "money", "step": 10,
              "source": {"kind": "computed",
                          "formula": "max(0, line_770 - line_780)"}},
}


def main() -> None:
    lines: dict = {}

    # Seed with extracted T4012 lines (titles, descriptions)
    for ln, info in EXT.get("lines", {}).items():
        if not ln:
            continue
        entry = dict(KNOWN_LINES.get(ln, {}))
        entry.setdefault("title", info.get("title", ""))
        entry.setdefault("type", "money")
        entry.setdefault("source", {"kind": "scaffold"})
        # carry through extraction provenance
        entry["description_excerpt"] = (info.get("description", "")[:600] +
                                         ("..." if len(info.get("description", "")) > 600 else ""))
        if info.get("source_url"):
            entry["source_url"] = info["source_url"]
        lines[ln] = entry

    # Ensure curated lines present even if not in extracted set
    for ln, info in KNOWN_LINES.items():
        if ln not in lines:
            entry = dict(info)
            entry.setdefault("type", "money")
            entry.setdefault("source", {"kind": "scaffold"})
            lines[ln] = entry

    out = {
        "form_code": "T2",
        "title": "T2 Corporation Income Tax Return",
        "form_type": "corporate_return",
        "applicable_years": list(range(2018, 2027)),
        "structure": {"steps": STEPS},
        "lines": dict(sorted(lines.items(), key=lambda kv: (len(kv[0]), kv[0]))),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {OUT}")
    print(f"Total T2 lines: {len(lines)}")
    src_kind_counts: dict = {}
    for info in lines.values():
        kind = info.get("source", {}).get("kind", "unknown")
        src_kind_counts[kind] = src_kind_counts.get(kind, 0) + 1
    print(f"Source kinds: {src_kind_counts}")


if __name__ == "__main__":
    main()
