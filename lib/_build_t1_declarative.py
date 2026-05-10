"""Build lib/forms/t1.declarative.json — the T1 income tax return model.

Scaffold from:
  docs/extracted/lines/{N}.json    - per-line content + description URLs
  lib/slips.json                   - slip box -> line destinations (reverse map)

Hard-code known formulas / source rules for major calculation lines.

Output schema per line:
  {
    "title": str,
    "type": "money" | "info" | "code" | "boolean",
    "step": int (T1 step 1-7),
    "section": "income" | "deductions" | "non_refundable_credits" | "tax" | "refund_or_balance",
    "source": {
      "kind": "slip_sum" | "computed" | "rate_lookup" | "manual_entry" | "from_form" | "from_worksheet",
      ...
    },
    "description_ref": "docs/extracted/lines/{N}.json",
    "see_also": [...]
  }
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT_LINES = ROOT / "docs" / "extracted" / "lines"
SLIPS = json.loads((ROOT / "lib" / "slips.json").read_text(encoding="utf-8"))
OUT = ROOT / "lib" / "forms" / "t1.declarative.json"

# Steps and their canonical line ranges. Lines without a step bucket below get categorized
# heuristically.
# Section ranges deliberately exclude totaling lines (15000, 23300, 23400, 23500, 23600, 25700, 26000, 33500, 33800, 35000, 41700, 42000, 43500, 48200, 48400, 48500).
# Those totaling lines are individually tagged with sections like "income_total" / "tax_total" so sum_section() doesn't double-count them.
STEPS = [
    {"step": 1, "title": "Identification and other information", "section": "identification"},
    {"step": 2, "title": "Total income",                          "section": "income",                "ranges": [(10000, 14999)]},
    {"step": 3, "title": "Net income",                             "section": "deductions",            "ranges": [(20000, 23299)]},
    {"step": 4, "title": "Taxable income",                         "section": "taxable_deductions",    "ranges": [(24000, 25699)]},
    {"step": 5, "title": "Federal non-refundable credits",         "section": "non_refundable_credits","ranges": [(30000, 33499)]},
    {"step": 5, "title": "Federal tax calculation",                "section": "tax",                   "ranges": [(40000, 41999)]},
    {"step": 6, "title": "Refund or balance owing",                "section": "refund_or_balance",     "ranges": [(43000, 48199)]},
]

# Lines that are TOTALS / SUBTOTALS — tagged with non-summable sections so sum_section()
# never picks them up automatically. Their formulas refer back to the section they total.
TOTAL_LINE_SECTIONS = {
    "15000": "income_total",
    "23300": "deductions_subtotal",
    "23400": "net_income_intermediate",
    "23500": "social_benefits_repayment",
    "23600": "net_income",
    "25700": "taxable_deductions_total",
    "26000": "taxable_income",
    "33500": "credits_subtotal",
    "33800": "credits_total",
    "34900": "donations_credit",
    "35000": "fed_non_ref_total",
    "41700": "net_federal_tax",
    "42000": "net_federal_tax_after",
    "42100": "cpp_self_emp_payable",
    "42200": "social_benefits_repayment_payable",
    "42800": "provincial_tax",
    "43500": "total_payable",
    "48200": "total_credits",
    "48400": "refund",
    "48500": "balance_owing",
}

# Hard-coded formulas / source kinds for calculation-heavy lines. References use:
#   "line_NNNNN"  -> value of T1 line NNNNN
#   "@rates...."  -> token resolved from rates by year
#   sum_lines, max(...), min(...) — engine primitives the generator/runtime understands
KNOWN_LINES: dict = {
    # === Step 2: Total income ===
    "10100": {"title": "Employment income", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T4", "box": "14"}},
    "10120": {"title": "Commissions included on line 10100", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T4", "box": "42"}},
    "10130": {"title": "Wage-loss replacement contributions", "type": "money",
              "source": {"kind": "manual_entry"}},
    "10400": {"title": "Other employment income", "type": "money",
              "source": {"kind": "computed", "components": [
                  {"kind": "slip_sum", "slip": "T4A", "box": "20"},
                  {"kind": "manual_entry", "label": "Foreign employment income"},
                  {"kind": "manual_entry", "label": "Tips and gratuities not on T4"},
              ]}},
    "11300": {"title": "Old age security pension", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T4A(OAS)", "box": "18"}},
    "11400": {"title": "CPP or QPP benefits", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T4A(P)", "box": "20"}},
    "11500": {"title": "Other pensions and superannuation", "type": "money",
              "source": {"kind": "computed", "components": [
                  {"kind": "slip_sum", "slip": "T4A", "box": "16"},
                  {"kind": "slip_sum", "slip": "T4RIF", "box": "16"},
              ]}},
    "11600": {"title": "Elected split-pension amount", "type": "money",
              "source": {"kind": "from_form", "form": "T1032"}},
    "11700": {"title": "Universal child care benefit (UCCB)", "type": "money",
              "source": {"kind": "slip_sum", "slip": "RC62", "box": "10"}},
    "11900": {"title": "Employment insurance and other benefits", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T4E", "box": "14"}},
    "12000": {"title": "Taxable amount of dividends from taxable Canadian corporations", "type": "money",
              "source": {"kind": "computed", "components": [
                  {"kind": "slip_sum", "slip": "T5",  "box": "11"},
                  {"kind": "slip_sum", "slip": "T5",  "box": "25"},
                  {"kind": "slip_sum", "slip": "T3",  "box": "32"},
              ]}},
    "12100": {"title": "Interest and other investment income", "type": "money",
              "source": {"kind": "computed", "components": [
                  {"kind": "slip_sum", "slip": "T5",  "box": "13"},
                  {"kind": "slip_sum", "slip": "T3",  "box": "26"},
              ]}},
    "12700": {"title": "Taxable capital gains", "type": "money",
              "source": {"kind": "from_form", "form": "Schedule_3"}},
    "13000": {"title": "Other income", "type": "money",
              "source": {"kind": "manual_entry"}},
    "13500": {"title": "Self-employment - business income (net)", "type": "money",
              "source": {"kind": "from_form", "form": "T2125"}},
    "14400": {"title": "Workers' compensation benefits", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T5007", "box": "10"}},
    "14500": {"title": "Social assistance payments", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T5007", "box": "11"}},
    "14600": {"title": "Net federal supplements", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T4A(OAS)", "box": "21"}},
    "15000": {"title": "Total income", "type": "money",
              "source": {"kind": "computed",
                          "formula": "sum_section('income')"}},

    # === Step 3: Net income ===
    "20600": {"title": "Pension adjustment", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T4", "box": "52"}},
    "20700": {"title": "Registered pension plan deduction", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T4", "box": "20"}},
    "20800": {"title": "RRSP deduction", "type": "money",
              "source": {"kind": "manual_entry"}},
    "20805": {"title": "FHSA deduction", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T4FHSA", "box": "18"}},
    "21200": {"title": "Annual union, professional, and like dues", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T4", "box": "44"}},
    "22100": {"title": "Carrying charges, interest expenses, and other expenses", "type": "money",
              "source": {"kind": "manual_entry"}},
    "22200": {"title": "Deduction for CPP/QPP contributions on self-employment income", "type": "money",
              "source": {"kind": "from_form", "form": "Schedule_8"}},
    "22215": {"title": "Deduction for CPP/QPP enhanced contributions on employment income", "type": "money",
              "source": {"kind": "from_form", "form": "Schedule_8"}},
    "23200": {"title": "Other deductions", "type": "money",
              "source": {"kind": "manual_entry"}},
    "23400": {"title": "Net income before adjustments", "type": "money",
              "source": {"kind": "computed",
                          "formula": "non_neg(line(15000) - sum_section('deductions'))"}},
    "23500": {"title": "Social benefits repayment", "type": "money",
              "source": {"kind": "computed",
                          "formula": "min(line(11300), max(0, line(23400) - 93454) * 0.15)",
                          "comment": "ITA s.180.2 OAS recovery tax: 15% on income above threshold ($93,454 in 2025), capped at OAS received."}},
    "23600": {"title": "Net income", "type": "money",
              "source": {"kind": "computed", "formula": "non_neg(line(23400) - line(23500))"}},

    # === Step 4: Taxable income ===
    "25000": {"title": "Other payments deduction", "type": "money",
              "source": {"kind": "computed",
                          "formula": "line(14400) + line(14500) + line(14600)",
                          "comment": "ITA s.110(1)(f): WCB + social assistance + net federal supplements (GIS). CPP retirement benefits are taxable, not deductible here."}},
    "25400": {"title": "Capital gains deduction", "type": "money",
              "source": {"kind": "from_form", "form": "T657"}},
    "25700": {"title": "Total deductions from net income", "type": "money",
              "source": {"kind": "computed",
                          "formula": "sum_lines([24400, 24900, 25000, 25100, 25200, 25300, 25395, 25400, 25500, 25600])"}},
    "26000": {"title": "Taxable income", "type": "money",
              "source": {"kind": "computed", "formula": "non_neg(line(23600) - line(25700))"}},

    # === Step 5: Federal non-refundable tax credits ===
    "30000": {"title": "Basic personal amount", "type": "money",
              "source": {"kind": "computed",
                          "formula": "max(14538, indexed('basic_personal_amount') - 1591 * min(1.0, max(0.0, (line(23600) - 177882) / 75532)))",
                          "comment": "ITA s.118(1.1): BPA phases from max ($16,129 in 2025) down to floor ($14,538) over the 29%-to-33%-bracket range ($177,882 to $253,414 in 2025)."}},
    "30100": {"title": "Age amount", "type": "money",
              "eligibility": {"age_at_least": 65},
              "source": {"kind": "computed",
                          "formula": "phase_out(indexed('age_amount'), line(23600), 45522, 0.15)"}},
    "30300": {"title": "Spouse or common-law partner amount", "type": "money",
              "eligibility": {"marital_status_in": ["married", "common_law"]},
              "source": {"kind": "from_form", "form": "Schedule_5"}},
    "30400": {"title": "Amount for an eligible dependant", "type": "money",
              "eligibility": {"has_eligible_dependant": True},
              "source": {"kind": "from_form", "form": "Schedule_5"}},
    "30800": {"title": "CPP/QPP contributions through employment", "type": "money",
              "source": {"kind": "computed", "components": [
                  {"kind": "slip_sum", "slip": "T4", "box": "16"},
                  {"kind": "slip_sum", "slip": "T4", "box": "17"},
              ]}},
    "31000": {"title": "CPP/QPP contributions on self-employment income", "type": "money",
              "source": {"kind": "from_form", "form": "Schedule_8"}},
    "31200": {"title": "EI premiums through employment", "type": "money",
              "source": {"kind": "slip_sum", "slip": "T4", "box": "18"}},
    "31260": {"title": "Canada employment amount", "type": "money",
              "source": {"kind": "computed",
                          "formula": "min(line(10100) + line(10400), indexed('canada_employment_amount'))"}},
    "31600": {"title": "Disability amount (self)", "type": "money",
              "eligibility": {"has_dtc_certificate": True},
              "source": {"kind": "rate_lookup",
                          "ref": "@rates.federal.indexed_amounts.disability_amount"}},
    "31900": {"title": "Interest paid on student loans", "type": "money",
              "source": {"kind": "manual_entry"}},
    "32300": {"title": "Tuition, education, textbook amounts", "type": "money",
              "source": {"kind": "from_form", "form": "Schedule_11"}},
    "33500": {"title": "Total non-refundable tax credit amounts", "type": "money",
              "source": {"kind": "computed",
                          "formula": "sum_section('non_refundable_credits')"}},
    "33800": {"title": "Federal non-refundable tax credits", "type": "money",
              "source": {"kind": "computed",
                          "formula": "line(33500) * rates.federal.non_refundable_credit_rate"}},

    # === Step 5b: Federal tax calculation ===
    "40400": {"title": "Federal tax on taxable income", "type": "money",
              "source": {"kind": "computed",
                          "formula": "apply_brackets(line(26000), rates.federal.tax_brackets)"}},
    "40425": {"title": "Federal dividend tax credit", "type": "money",
              "source": {"kind": "computed",
                          "formula": "(slip_sum('T5', 12) + slip_sum('T3', 51)) + (slip_sum('T5', 26) + slip_sum('T3', 39))"}},
    "41200": {"title": "Investment tax credit", "type": "money",
              "source": {"kind": "from_form", "form": "T2038-IND"}},
    "41700": {"title": "Net federal tax", "type": "money",
              "source": {"kind": "computed",
                          "formula": "max(non_neg(line(40400) - line(33800) - line(40425) - line(40500) - line(41200)), line('T691', 'amt_calculated'))",
                          "comment": "Per ITA s.117 + s.127.5: net federal tax is the GREATER of regular tax minus credits, or AMT. AMT triggers when the alternative calculation exceeds regular tax."}},
    "42000": {"title": "Net federal tax (after surtax)", "type": "money",
              "source": {"kind": "computed", "formula": "line(41700)"}},
    "42100": {"title": "CPP contributions payable on self-employment", "type": "money",
              "source": {"kind": "from_form", "form": "Schedule_8"}},
    "42200": {"title": "Social benefits repayment", "type": "money",
              "source": {"kind": "computed", "formula": "line(23500)"}},
    "42800": {"title": "Provincial or territorial tax", "type": "money",
              "source": {"kind": "from_form", "form": "Form_428"}},
    "43500": {"title": "Total payable", "type": "money",
              "source": {"kind": "computed",
                          "formula": "line(42000) + line(42100) + line(42200) + line(42800)"}},

    # === Step 6: Refund or balance owing ===
    "43700": {"title": "Total income tax deducted", "type": "money",
              "source": {"kind": "computed", "components": [
                  {"kind": "slip_sum", "slip": "T4",     "box": "22"},
                  {"kind": "slip_sum", "slip": "T4A",    "box": "22"},
                  {"kind": "slip_sum", "slip": "T4A(P)", "box": "22"},
                  {"kind": "slip_sum", "slip": "T4A(OAS)", "box": "22"},
                  {"kind": "slip_sum", "slip": "T4E",    "box": "22"},
                  {"kind": "slip_sum", "slip": "T5",     "box": "22"},
                  {"kind": "slip_sum", "slip": "NR4",    "box": "17"},
              ]}},
    "44800": {"title": "CPP overpayment", "type": "money",
              "source": {"kind": "from_form", "form": "Schedule_8"}},
    "45000": {"title": "EI overpayment", "type": "money",
              "source": {"kind": "from_form", "form": "Schedule_13"}},
    "45350": {"title": "Canada training credit", "type": "money",
              "source": {"kind": "manual_entry",
                          "comment": "ITA s.122.91. Refundable. Claim = min(50% × eligible tuition, accumulated CTC balance). Manual entry; balance tracking is downstream."}},
    "48200": {"title": "Total credits", "type": "money",
              "source": {"kind": "computed",
                          "formula": "sum_lines([43700, 43800, 44000, 44800, 45000, 45200, 45300, 45350, 45355, 45400, 45600, 45700, 47555, 47556, 47600, 47900])"}},
    "48400": {"title": "Refund", "type": "money",
              "source": {"kind": "computed",
                          "formula": "non_neg(line(48200) - line(43500))"}},
    "48500": {"title": "Balance owing", "type": "money",
              "source": {"kind": "computed",
                          "formula": "non_neg(line(43500) - line(48200))"}},
}


def step_for_line(line_str: str) -> dict:
    # explicit total-line tags win over range lookup
    if line_str in TOTAL_LINE_SECTIONS:
        return {"step": None, "section": TOTAL_LINE_SECTIONS[line_str]}
    if not line_str.isdigit():
        return {"step": None, "section": None}
    n = int(line_str)
    for cfg in STEPS:
        for lo, hi in cfg.get("ranges", []):
            if lo <= n <= hi:
                return {"step": cfg["step"], "section": cfg["section"]}
    return {"step": None, "section": None}


def main() -> None:
    # Load every extracted T1 line
    extracted: dict = {}
    for p in sorted(EXT_LINES.glob("*.json"), key=lambda p: int(p.stem) if p.stem.isdigit() else 0):
        if not p.stem.isdigit():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        extracted[d["line_number"]] = d

    lines: dict = {}
    slips_t1_dest = SLIPS.get("t1_line_to_boxes", {})

    # Merge: every extracted line gets a baseline; KNOWN_LINES overrides
    for line_num, ldata in extracted.items():
        if line_num in KNOWN_LINES:
            entry = dict(KNOWN_LINES[line_num])
        else:
            # default: scaffolded entry
            entry = {
                "title": ldata.get("title", ""),
                "type": "money",
                "source": {"kind": "scaffold"},
            }
        # overlay common fields
        entry.setdefault("title", ldata.get("title", ""))
        entry["description_ref"] = f"docs/extracted/lines/{line_num}.json"
        if ldata.get("source_url"):
            entry["source_url"] = ldata["source_url"]
        s = step_for_line(line_num)
        entry.setdefault("step", s["step"])
        # Total lines get an explicit section override even if entry already has one,
        # so the engine's sum_section() never picks them up as components.
        if line_num in TOTAL_LINE_SECTIONS:
            entry["section"] = TOTAL_LINE_SECTIONS[line_num]
        else:
            entry.setdefault("section", s["section"])
        # if source==scaffold, try to derive from slips reverse map
        if entry.get("source", {}).get("kind") == "scaffold":
            srcs = slips_t1_dest.get(line_num, [])
            if len(srcs) == 1:
                entry["source"] = {"kind": "slip_sum", "slip": srcs[0]["slip"], "box": srcs[0]["box"]}
            elif len(srcs) > 1:
                entry["source"] = {"kind": "computed", "components": [
                    {"kind": "slip_sum", "slip": s["slip"], "box": s["box"]} for s in srcs
                ]}
        lines[line_num] = entry

    # Also merge in KNOWN_LINES that aren't in extracted (they're real lines we haven't scraped)
    for line_num, info in KNOWN_LINES.items():
        if line_num in lines:
            continue
        entry = dict(info)
        entry.setdefault("type", "money")
        s = step_for_line(line_num)
        entry.setdefault("step", s["step"])
        entry.setdefault("section", s["section"])
        entry["description_ref"] = f"docs/extracted/lines/{line_num}.json"
        lines[line_num] = entry

    out = {
        "form_code": "T1",
        "title": "Income Tax and Benefit Return",
        "form_type": "personal_return",
        "applicable_years": [y for y in range(2018, 2027)],
        "structure": {"steps": STEPS},
        "lines": dict(sorted(lines.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0)),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {OUT}")
    print()
    print(f"Total lines modeled: {len(lines)}")
    src_kind_counts: dict = {}
    for ln, info in lines.items():
        kind = info.get("source", {}).get("kind", "unknown")
        src_kind_counts[kind] = src_kind_counts.get(kind, 0) + 1
    print("Source kinds:")
    for k, v in sorted(src_kind_counts.items(), key=lambda kv: -kv[1]):
        print(f"  {k:<16} {v}")
    print()
    print("Sample modeled lines:")
    for ln in ["10100", "11400", "12000", "23600", "26000", "30000", "30800", "33500", "40400", "41700", "48400"]:
        if ln in lines:
            l = lines[ln]
            src_kind = l.get("source", {}).get("kind", "")
            print(f"  Line {ln} ({l.get('title', '')[:50]:<50}) src={src_kind}")


if __name__ == "__main__":
    main()
