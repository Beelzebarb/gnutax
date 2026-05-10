"""Extend lib/forms/t1.declarative.json with concrete sources for the remaining
scaffolds — adding ~50 more T1 lines with proper source rules.
"""
import json
from pathlib import Path

T1_PATH = Path(__file__).resolve().parents[1] / "lib" / "forms" / "t1.declarative.json"

EXTRA_LINES = {
    # ===== Step 2 income (more lines) =====
    "10105": {"title": "Tax-exempt income for emergency services volunteers (already in box 14, deduct here)",
               "type": "money", "source": {"kind": "manual_entry"}},
    "11410": {"title": "Disability benefits from CPP/QPP", "type": "money",
               "source": {"kind": "slip_sum", "slip": "T4A(P)", "box": "16"}},
    "11500": {"title": "Other pensions and superannuation", "type": "money",
               "source": {"kind": "computed", "components": [
                   {"kind": "slip_sum", "slip": "T4A", "box": "16"},
                   {"kind": "slip_sum", "slip": "T4RIF", "box": "16"},
                   {"kind": "slip_sum", "slip": "T3",   "box": "31"},
               ]}},
    "11905": {"title": "EI maternity and parental benefits + provincial parental insurance plan benefits",
               "type": "money", "source": {"kind": "computed", "components": [
                   {"kind": "slip_sum", "slip": "T4E",  "box": "14"},
                   {"kind": "slip_sum", "slip": "T4EQ", "box": "14"},
               ]}},
    "12010": {"title": "Taxable amount of dividends other than eligible dividends",
               "type": "money", "source": {"kind": "computed", "components": [
                   {"kind": "slip_sum", "slip": "T5",  "box": "11"},
                   {"kind": "slip_sum", "slip": "T3",  "box": "32"},
                   {"kind": "slip_sum", "slip": "T5013", "box": "133"},
               ]}},
    "12500": {"title": "Registered disability savings plan (RDSP) income",
               "type": "money", "source": {"kind": "manual_entry"}},
    "12600": {"title": "Net rental income", "type": "money",
               "source": {"kind": "from_form", "form": "T776"}},
    "12700": {"title": "Taxable capital gains", "type": "money",
               "source": {"kind": "from_form", "form": "Schedule_3"}},
    "12900": {"title": "Registered retirement savings plan (RRSP) income",
               "type": "money", "source": {"kind": "slip_sum", "slip": "T4RSP", "box": "16"}},
    "12905": {"title": "Taxable First Home Savings Account (FHSA) income",
               "type": "money", "source": {"kind": "slip_sum", "slip": "T4FHSA", "box": "22"}},
    "13010": {"title": "Scholarships, fellowships, bursaries, artists' project grants, awards",
               "type": "money", "source": {"kind": "slip_sum", "slip": "T4A", "box": "105"}},
    "13700": {"title": "Self-employment - professional income (net)", "type": "money",
               "source": {"kind": "from_form", "form": "T2125"}},
    "13900": {"title": "Self-employment - commission income (net)", "type": "money",
               "source": {"kind": "from_form", "form": "T2125"}},
    "14100": {"title": "Self-employment - farming income (net)", "type": "money",
               "source": {"kind": "from_form", "form": "T2042"}},
    "14300": {"title": "Self-employment - fishing income (net)", "type": "money",
               "source": {"kind": "from_form", "form": "T2121"}},

    # ===== Step 3 deductions =====
    "21000": {"title": "Deduction for elected split-pension amount (transferring spouse)",
               "type": "money", "source": {"kind": "from_form", "form": "T1032"}},
    "21300": {"title": "UCCB repayment", "type": "money",
               "source": {"kind": "manual_entry"}},
    "21400": {"title": "Child care expenses", "type": "money",
               "source": {"kind": "from_form", "form": "T778"}},
    "21500": {"title": "Disability supports deduction", "type": "money",
               "source": {"kind": "from_form", "form": "T929"}},
    "21900": {"title": "Moving expenses", "type": "money",
               "source": {"kind": "from_form", "form": "T1-M"}},
    "22000": {"title": "Support payments made", "type": "money",
               "source": {"kind": "manual_entry"}},
    "22300": {"title": "Deduction for PPIP premiums on self-employment income",
               "type": "money", "source": {"kind": "from_form", "form": "Schedule_10"}},
    "22400": {"title": "Exploration and development expenses", "type": "money",
               "source": {"kind": "from_form", "form": "T1229"}},
    "22900": {"title": "Other employment expenses", "type": "money",
               "source": {"kind": "from_form", "form": "T777"}},
    "23100": {"title": "Clergy residence deduction", "type": "money",
               "source": {"kind": "from_form", "form": "T1223"}},
    "23300": {"title": "Subtotal of net-income deductions", "type": "money",
               "source": {"kind": "computed", "formula": "sum_section('deductions')"}},

    # ===== Step 4 deductions from net income =====
    "24400": {"title": "Canadian Forces personnel and police deduction",
               "type": "money", "source": {"kind": "slip_sum", "slip": "T4", "box": "43"}},
    "24900": {"title": "Security options deductions",
               "type": "money", "source": {"kind": "manual_entry"}},
    "25100": {"title": "Limited partnership losses of other years", "type": "money",
               "source": {"kind": "manual_entry"}},
    "25200": {"title": "Non-capital losses of other years", "type": "money",
               "source": {"kind": "manual_entry"}},
    "25300": {"title": "Net capital losses of other years", "type": "money",
               "source": {"kind": "manual_entry"}},
    "25500": {"title": "Northern residents deductions", "type": "money",
               "source": {"kind": "from_form", "form": "T2222"}},
    "25600": {"title": "Additional deductions", "type": "money",
               "source": {"kind": "manual_entry"}},

    # ===== Step 5 non-refundable credits =====
    "30425": {"title": "Canada caregiver amount for spouse / eligible dependant",
               "type": "money",
               "eligibility": {"any_of": [
                   {"all_of": [{"marital_status_in": ["married", "common_law"]}]},
                   {"has_eligible_dependant": True},
               ]},
               "source": {"kind": "from_form", "form": "Schedule_5"}},
    "30450": {"title": "Canada caregiver amount for other infirm dependants 18+",
               "type": "money",
               "eligibility": {"has_infirm_dependant_18plus": True},
               "source": {"kind": "from_form", "form": "Schedule_5"}},
    "30500": {"title": "Canada caregiver amount for infirm children under 18",
               "type": "money",
               "eligibility": {"has_infirm_child_under_18": True},
               "source": {"kind": "rate_lookup",
                                            "ref": "@rates.federal.indexed_amounts.canada_caregiver_amount"}},
    "31205": {"title": "Provincial parental insurance plan (PPIP) premiums paid",
               "type": "money", "source": {"kind": "slip_sum", "slip": "T4", "box": "55"}},
    "31210": {"title": "PPIP premiums payable on employment income (QC)",
               "type": "money",
               "eligibility": {"province": "QC"},
               "source": {"kind": "computed",
                                            "formula": "non_neg(slip_sum('T4', 56) * rates.qpip.rate_employee)"}},
    "31217": {"title": "EI premiums on self-employment and other eligible earnings",
               "type": "money", "source": {"kind": "from_form", "form": "Schedule_13"}},
    "31220": {"title": "Volunteer firefighters' amount", "type": "money",
               "source": {"kind": "manual_entry"}},
    "31240": {"title": "Search and rescue volunteers' amount", "type": "money",
               "source": {"kind": "manual_entry"}},
    "31270": {"title": "Home buyers' amount (first-time)", "type": "money",
               "source": {"kind": "manual_entry"}},
    "31285": {"title": "Home accessibility expenses", "type": "money",
               "source": {"kind": "manual_entry"}},
    "31300": {"title": "Adoption expenses", "type": "money",
               "source": {"kind": "manual_entry",
                           "comment": "ITA s.118.01: max claimable amount = adoption_expenses_max indexed amount ($19,066 in 2025)."}},
    "31350": {"title": "Digital news subscription credit", "type": "money",
               "source": {"kind": "manual_entry",
                           "comment": "ITA s.118.02: 15% credit on up to $500 of qualifying digital news subscriptions per year (max credit $75). Available 2020-2024 inclusive (sunset)."}},
    "31400": {"title": "Pension income amount",
               "type": "money",
               "source": {"kind": "computed",
                                            "formula": "min(line(11500) + line(11600), 2000)"}},
    "31800": {"title": "Disability amount transferred from a dependant",
               "type": "money",
               "eligibility": {"has_dtc_dependant": True},
               "source": {"kind": "from_form", "form": "T2201_for_dep"}},
    "32400": {"title": "Tuition amount transferred from a child or grandchild",
               "type": "money", "source": {"kind": "manual_entry"}},
    "32600": {"title": "Amounts transferred from spouse or common-law partner",
               "type": "money", "source": {"kind": "from_form", "form": "Schedule_2"}},
    "33099": {"title": "Total medical expenses for self, spouse, dependants under 18",
               "type": "money", "source": {"kind": "manual_entry"}},
    "33199": {"title": "Total medical expenses for other dependants",
               "type": "money", "source": {"kind": "manual_entry"}},
    "34900": {"title": "Donations and gifts",
               "type": "money", "source": {"kind": "from_form", "form": "Schedule_9"}},
    "34990": {"title": "Top-up tax credit", "type": "money",
               "source": {"kind": "manual_entry"}},
    "35000": {"title": "Total federal non-refundable tax credits",
               "type": "money", "source": {"kind": "computed",
                                            "formula": "line_33800 + line_34900"}},

    # ===== Step 6 refund / balance owing =====
    "44000": {"title": "Refundable Quebec abatement",
               "type": "money", "source": {"kind": "computed",
                                            "formula": "line_42000 * 16.5% (QC residents only)"}},
    "45200": {"title": "Refundable medical expense supplement",
               "type": "money", "source": {"kind": "computed",
                                            "formula": "based on medical / family net income"}},
    "45300": {"title": "Canada workers benefit (CWB)",
               "type": "money", "source": {"kind": "from_form", "form": "Schedule_6"}},
    "45355": {"title": "Multigenerational home renovation tax credit",
               "type": "money", "source": {"kind": "from_form", "form": "Schedule_12"}},
    "45400": {"title": "Refundable investment tax credit",
               "type": "money", "source": {"kind": "from_form", "form": "T2038-IND"}},
    "45600": {"title": "Part XII.2 trust tax credit",
               "type": "money", "source": {"kind": "slip_sum", "slip": "T3", "box": "38"}},
    "45700": {"title": "Employee and partner GST/HST rebate",
               "type": "money", "source": {"kind": "from_form", "form": "GST370"}},
    "47555": {"title": "Canadian journalism labour tax credit",
               "type": "money", "source": {"kind": "manual_entry"}},
    "47556": {"title": "Other refundable credits", "type": "money",
               "source": {"kind": "manual_entry"}},
    "47600": {"title": "Tax paid by instalments", "type": "money",
               "source": {"kind": "manual_entry"}},
    "47900": {"title": "Provincial or territorial credits",
               "type": "money", "source": {"kind": "from_form", "form": "Form_479"}},
    "48200": {"title": "Total credits (sum of refundable amounts)",
               "type": "money",
               "source": {"kind": "computed",
                           "formula": "sum_lines([43700, 43800, 44000, 44800, 45000, 45200, 45300, 45350, 45355, 45400, 45600, 45700, 47555, 47556, 47600, 47900])"}},
}


def _section_for(line_num: str) -> str | None:
    """Mirror of step_for_line ranges in _build_t1_declarative.py — keep in sync."""
    if not line_num.isdigit():
        return None
    n = int(line_num)
    if 10000 <= n <= 14999:
        return "income"
    if 20000 <= n <= 23299:
        return "deductions"
    if 24000 <= n <= 25699:
        return "taxable_deductions"
    if 30000 <= n <= 33499:
        return "non_refundable_credits"
    if 40000 <= n <= 41999:
        return "tax"
    if 43000 <= n <= 48199:
        return "refund_or_balance"
    return None


def main() -> None:
    decl = json.loads(T1_PATH.read_text(encoding="utf-8"))
    lines = decl["lines"]
    upgraded = 0
    added = 0
    for ln, info in EXTRA_LINES.items():
        # Auto-tag section if not already set in info
        if "section" not in info:
            sec = _section_for(ln)
            if sec:
                info = dict(info)
                info["section"] = sec
        existing = lines.get(ln)
        if existing is None:
            lines[ln] = info
            added += 1
        else:
            # Always override with EXTRA_LINES values: this overlay is curated
            # and outranks the auto-slip-fill (which can wrongly attribute
            # e.g. T4 box 14 to line 22900 via reverse-map noise).
            merged = dict(existing)
            merged.update(info)
            lines[ln] = merged
            upgraded += 1
    decl["lines"] = dict(sorted(lines.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0))
    T1_PATH.write_text(json.dumps(decl, indent=2, ensure_ascii=False), encoding="utf-8")

    # Recount source kinds
    src_counts: dict = {}
    for info in decl["lines"].values():
        kind = info.get("source", {}).get("kind", "unknown")
        src_counts[kind] = src_counts.get(kind, 0) + 1
    print(f"T1 lines added:    {added}")
    print(f"T1 scaffolds upgraded: {upgraded}")
    print(f"Total T1 lines:    {len(decl['lines'])}")
    print(f"Source kinds: {src_counts}")


if __name__ == "__main__":
    main()
