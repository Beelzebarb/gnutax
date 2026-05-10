"""Pass 2 backfill for legal_basis: T1 stragglers + T2 corporate schedules.

Builds on `_backfill_legal_basis.py` (pass 1). Adds:
  - 21 remaining T1 lines (PRPP, BIL, dividend taxable amount, journalism, ...)
  - T2 Schedule 7 — Aggregate Investment Income, AAII reduction
  - T2 Schedule 8 — CCA (programmatic per-class basis: ITA s.20(1)(a) + Reg)
  - T2 Schedule 53 — GRIP
  - T2 Schedule 54 — LRIP
  - T2 Schedule 89 — RDTOH (eligible + non-eligible pools post-2019)
  - T2054 — Capital Dividend Account election

Run AFTER pass 1. Idempotent.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "data" / "personal"
DIST_CORP = ROOT / "data" / "corp"


# =============================================================
# T1 stragglers
# =============================================================

T1_STRAGGLERS = {
    "10105": {
        "primary": "ITA s.81(4)",
        "concept": "Emergency services volunteers' tax-exempt income",
        "ita_heading": "Exemption for the first $1,000 of compensation paid to volunteer firefighters / search-and-rescue volunteers",
    },
    "11410": {
        "primary": "ITA s.56(1)(a.1)",
        "concept": "CPP/QPP disability benefits (subset of line 11400)",
        "ita_heading": "Pension benefits — disability portion",
    },
    "11701": {
        "primary": "ITA s.56(6)",
        "concept": "Universal Child Care Benefit designated to a dependant",
        "ita_heading": "UCCB amount designated to a dependant under 18",
    },
    "11905": {
        "primary": "ITA s.56(1)(a)(iv)",
        "concept": "EI maternity / parental benefits + provincial parental insurance plan",
        "ita_heading": "Subset of EI benefits with different reporting treatment",
    },
    "12010": {
        "primary": "ITA s.82(1)(a.1) and s.82(1)(b)(i)",
        "concept": "Taxable amount of dividends other than eligible dividends (non-eligible / ordinary)",
        "ita_heading": "Gross-up of 15% (2019+) on non-eligible dividends from CCPCs",
    },
    "20810": {
        "primary": "ITA s.147.5(10)",
        "concept": "PRPP employer contributions",
        "ita_heading": "Pooled Registered Pension Plan — employer contributions deduction",
    },
    "21700": {
        "primary": "ITA s.38(c) and s.39(1)(c)",
        "concept": "Allowable Business Investment Loss (ABIL)",
        "ita_heading": "50% of a Business Investment Loss on shares/debt of a small business corporation",
    },
    "22300": {
        "primary": "ITA s.60(g)",
        "concept": "PPIP (Quebec parental insurance) premiums on self-employment",
    },
    "23300": {
        "primary": "ITA s.3(c)",
        "concept": "Subtotal of net-income deductions",
        "ita_heading": "Aggregation of deductions in computing income under Subdivision e",
    },
    "24901": {
        "primary": "ITA s.110(1)(d.1)",
        "concept": "Additional security options deduction (CCPC private-company option)",
    },
    "25600": {
        "primary": "ITA s.110(1)(f)",
        "concept": "Additional deductions — exempt foreign income, treaty exemptions, etc.",
    },
    "31210": {
        "primary": "ITA s.118.7 (PPIP linkage)",
        "concept": "Quebec PPIP premiums payable on employment income (additional)",
    },
    "31215": {
        "primary": "ITA s.118.7 (PPIP linkage)",
        "concept": "Quebec PPIP premiums payable on self-employment income",
    },
    "34990": {
        "primary": "ITA s.117.1",
        "concept": "Top-up tax credit",
        "ita_heading": "Indexation top-up to maintain real value of credit thresholds",
    },
    "41400": {
        "primary": "ITA s.127.4",
        "concept": "Labour-Sponsored Venture Capital Corporation (LSVCC) credit",
        "ita_heading": "15% credit (federal) on LSVCC share purchases up to $5,000",
    },
    "41800": {
        "primary": "ITA Part X.X to X.X4",
        "concept": "Special taxes — Part X.X1 (RRSP/RRIF excess), X.X2 (TFSA), etc.",
        "ita_heading": "Penalties for excess contributions / non-qualified investments",
    },
    "43800": {
        "primary": "ITA s.120(2)",
        "concept": "Tax transfer for QC residents — federal-to-provincial abatement adjustment",
    },
    "45600": {
        "primary": "ITA s.122.5(3.001) / s.210.2",
        "concept": "Part XII.2 trust tax credit",
        "ita_heading": "Refundable credit for designated income from a trust",
    },
    "47555": {
        "primary": "ITA s.125.6",
        "concept": "Canadian journalism labour tax credit",
        "ita_heading": "Refundable credit for qualifying labour expenses of journalism organizations",
    },
    "47556": {
        "primary": "ITA s.125 / s.127 / various",
        "concept": "Other refundable credits (catch-all)",
    },
    "48200": {
        "primary": "ITA s.117.1 / s.122.5 / s.122.7 / s.122.91",
        "concept": "Total of all refundable credits (sum)",
        "ita_heading": "Aggregation of refundable amounts for refund/balance calculation",
    },
}


# =============================================================
# T2 corporate schedules
# =============================================================

T2_SCHEDULE_7 = {
    "aii_interest_income": {
        "primary": "ITA s.129(4) 'aggregate investment income'",
        "concept": "AII — interest income component",
        "ita_heading": "Component of aggregate investment income for RDTOH and SBD grind",
    },
    "aii_taxable_capital_gains": {
        "primary": "ITA s.129(4)(a)",
        "concept": "AII — taxable capital gains",
        "ita_heading": "50% inclusion rate on capital gains feeds the AII pool",
    },
    "aii_rental_net": {
        "primary": "ITA s.129(4)(b)",
        "concept": "AII — net rental income from passive property",
    },
    "aii_royalties": {
        "primary": "ITA s.129(4)(b)",
        "concept": "AII — royalties from passive property",
    },
    "aii_other_property_income": {
        "primary": "ITA s.129(4)(b)",
        "concept": "AII — other income from property (catch-all)",
    },
    "aggregate_investment_income": {
        "primary": "ITA s.129(4)",
        "concept": "Aggregate Investment Income (AII)",
        "ita_heading": "Definition used for RDTOH additions and the SBD passive-income grind",
        "ita_text_excerpt": (
            "'Aggregate investment income' of a corporation for a taxation year is "
            "the amount, if any, by which the aggregate of (a) eligible portion of "
            "taxable capital gains net of losses and (b) income from property "
            "exceeds (c) losses from property."
        ),
    },
    "aaii_reduction": {
        "primary": "ITA s.125(5.1)",
        "concept": "Adjusted Aggregate Investment Income (AAII) — passive-income SBD grind",
        "ita_heading": "$5 reduction in SBD limit for every $1 of AAII over $50,000 (eliminated at $150K)",
        "ita_text_excerpt": (
            "Where the AAII of an associated group exceeds $50,000 in the prior year, "
            "the small business deduction limit is reduced by $5 for every $1 of "
            "AAII above $50,000, fully eliminated at $150,000."
        ),
    },
    "active_business_income_canada": {
        "primary": "ITA s.125(7) 'active business carried on by a corporation'",
        "concept": "Active Business Income (ABI) earned in Canada — eligible for SBD",
    },
}

T2_SCHEDULE_53 = {
    "grip_open": {
        "primary": "ITA s.89(1) 'GRIP'",
        "concept": "GRIP opening balance (carried from prior year)",
        "ita_heading": "General Rate Income Pool — opening balance",
    },
    "grip_addition_this_year": {
        "primary": "ITA s.89(1) GRIP definition para. (a)",
        "concept": "GRIP addition for the year",
        "ita_heading": "72% × (taxable income − ABI eligible for SBD − AII) added to GRIP",
        "ita_text_excerpt": (
            "GRIP of a CCPC for a year is the amount by which (i) the prior year's "
            "GRIP plus 72% × (taxable income net of SBD-eligible income and AII) "
            "exceeds (ii) eligible dividends paid in the year."
        ),
    },
    "eligible_dividends_paid": {
        "primary": "ITA s.89(14)",
        "concept": "Eligible dividends paid during the year (designated under s.89(14))",
        "ita_heading": "Eligible dividend designation — written notification to shareholder required",
    },
    "grip_close": {
        "primary": "ITA s.89(1) 'GRIP'",
        "concept": "GRIP closing balance (carried to next year)",
    },
    "max_eligible_dividend_payable": {
        "primary": "ITA s.89(14) and (14.1)",
        "concept": "Maximum eligible dividend without Part III.1 tax",
        "ita_heading": "Cap = opening GRIP + current-year addition; excess triggers Part III.1",
    },
    "excess_eligible_designation": {
        "primary": "ITA s.185.1 (Part III.1 tax)",
        "concept": "Excess eligible-dividend designation — 20% penalty tax",
        "ita_heading": "20% Part III.1 tax on the portion of an eligible dividend that exceeds GRIP",
    },
}

T2_SCHEDULE_54 = {
    "lrip_open": {
        "primary": "ITA s.89(1) 'LRIP'",
        "concept": "LRIP opening balance (carried from prior year)",
        "ita_heading": "Low Rate Income Pool — applies to non-CCPCs",
    },
    "lrip_additions": {
        "primary": "ITA s.89(1) LRIP definition",
        "concept": "LRIP additions — non-eligible dividends received, foreign-affiliate income, etc.",
        "ita_heading": "Income that has not been taxed at the general corporate rate",
    },
    "non_eligible_dividends_paid": {
        "primary": "ITA s.89(1) and s.185.2",
        "concept": "Non-eligible dividends paid (must be designated until LRIP cleared)",
        "ita_heading": "A non-CCPC with a positive LRIP must designate dividends as non-eligible first",
    },
    "lrip_close": {
        "primary": "ITA s.89(1) 'LRIP'",
        "concept": "LRIP closing balance carried to next year",
    },
}

T2_SCHEDULE_89 = {
    "erdtoh_open": {
        "primary": "ITA s.129(4) 'eligible RDTOH'",
        "concept": "Eligible RDTOH opening balance",
        "ita_heading": "Post-2018 split: refundable tax on eligible-dividend Part IV refunds",
    },
    "erdtoh_additions": {
        "primary": "ITA s.129(3.1)(a)",
        "concept": "Additions to Eligible RDTOH — Part IV tax on portfolio dividends from connected payer",
    },
    "dividends_paid_eligible": {
        "primary": "ITA s.89(14)",
        "concept": "Eligible dividends paid (drives ERDTOH refund)",
    },
    "refund_from_erdtoh": {
        "primary": "ITA s.129(1)(a)(ii)",
        "concept": "Dividend refund from eligible RDTOH — 38⅓% × eligible dividends paid",
    },
    "erdtoh_close": {
        "primary": "ITA s.129(4)",
        "concept": "Eligible RDTOH closing balance",
    },
    "nerdtoh_open": {
        "primary": "ITA s.129(4) 'non-eligible RDTOH'",
        "concept": "Non-Eligible RDTOH opening balance",
        "ita_heading": "Refundable tax pool drawn down by non-eligible dividend payments",
    },
    "nerdtoh_additions": {
        "primary": "ITA s.129(3) and s.123.3",
        "concept": "Additions to Non-Eligible RDTOH — 30⅔% × AII + foreign investment income",
    },
    "dividends_paid_non_eligible": {
        "primary": "ITA s.89(1) (non-eligible dividend)",
        "concept": "Non-eligible dividends paid (drives NERDTOH refund)",
    },
    "refund_from_nerdtoh": {
        "primary": "ITA s.129(1)(a)(i)",
        "concept": "Dividend refund from non-eligible RDTOH — 38⅓% × non-eligible dividends paid",
    },
    "nerdtoh_close": {
        "primary": "ITA s.129(4)",
        "concept": "Non-Eligible RDTOH closing balance",
    },
    "dividend_refund_total": {
        "primary": "ITA s.129(1)",
        "concept": "Total dividend refund (sum of eligible + non-eligible refunds)",
        "ita_heading": "Refundable amount — reduces Part I tax payable on T2 line 784",
    },
}

T2054_BACKFILL = {
    "cda_open": {
        "primary": "ITA s.89(1) 'capital dividend account'",
        "concept": "Capital Dividend Account (CDA) opening balance",
        "ita_heading": "Tax-free pool of non-taxable capital gains and life insurance proceeds",
    },
    "cda_additions_capital_gains": {
        "primary": "ITA s.89(1) CDA definition para. (a)",
        "concept": "CDA addition — non-taxable portion of capital gains (50%)",
        "ita_text_excerpt": (
            "The CDA of a private corporation includes the amount by which "
            "non-taxable portions of capital gains exceed non-allowable portions of "
            "capital losses, accumulated since incorporation or the corporation's "
            "becoming private."
        ),
    },
    "cda_additions_life_insurance": {
        "primary": "ITA s.89(1) CDA definition para. (d)",
        "concept": "CDA addition — life insurance proceeds in excess of ACB",
        "ita_heading": "Death benefit on a corporate-owned life insurance policy, less ACB",
    },
    "capital_dividends_paid": {
        "primary": "ITA s.83(2)",
        "concept": "Capital dividends paid — election under s.83(2)",
        "ita_heading": "Tax-free dividend election; T2054 must be filed at time of payment",
        "ita_text_excerpt": (
            "Where at any particular time a private corporation pays a dividend to "
            "shareholders ... the corporation may elect that the full amount of the "
            "dividend be deemed to be a capital dividend, payable from the CDA, "
            "received tax-free by the shareholder."
        ),
    },
    "cda_close": {
        "primary": "ITA s.89(1) 'capital dividend account'",
        "concept": "CDA closing balance carried forward",
    },
    "excess_election_part_iii_tax": {
        "primary": "ITA s.184(2)",
        "concept": "Excess CDA election — 60% Part III tax",
        "ita_heading": "Penalty when capital dividend exceeds CDA balance",
        "ita_text_excerpt": (
            "Where the amount of a capital dividend exceeds the corporation's CDA "
            "at the time of payment, Part III tax of 60% applies to the excess. "
            "Avoidable via shareholder consent + late-filed election under s.184(3)."
        ),
    },
}


# =============================================================
# Schedule 8 — programmatic CCA backfill across 11 classes
# =============================================================

# CCA class numbers that appear on Schedule 8 (the prefixes used in line keys)
CCA_CLASSES = ["1", "8", "10", "12", "13", "14", "14_1", "16", "17", "29", "39",
                "43", "50", "52", "53", "54", "55"]

# Per-class CCA rates (Reg 1100(1)) — informational only, used in description
CCA_RATES = {
    "1": "4%", "8": "20%", "10": "30%", "12": "100%", "13": "leasehold",
    "14": "intangible (limited life)", "14_1": "5% (goodwill / former eligible capital property)",
    "16": "40%", "17": "8%", "29": "50%", "39": "25%",
    "43": "30%", "50": "55%", "52": "100% (computer equipment 2009-2011 / accelerated)",
    "53": "50% (M&P AII 39/53/55)", "54": "30% EV", "55": "40% EV other",
}

# Schedule 8 lines outside the per-class pattern
SCHEDULE_8_EXTRAS = {
    "additions_class_54_bonus_eligible": {
        "primary": "Reg 1100(2) AII / Reg Sch II Class 54",
        "concept": "Class 54 zero-emission vehicle — first-year 100% bonus (per-vehicle $61K cap)",
        "ita_heading": "Accelerated Investment Incentive for zero-emission vehicles",
    },
    "total_cca_claimed": {
        "primary": "ITA s.20(1)(a)",
        "concept": "Total CCA claimed (sum across all classes)",
        "ita_heading": "Aggregated CCA deduction reported on T2 line 8050",
    },
    "total_recapture": {
        "primary": "ITA s.13(1)",
        "concept": "Total recapture of CCA across all classes",
        "ita_heading": "Income inclusion when proceeds of disposition exceed UCC",
    },
    "total_terminal_loss": {
        "primary": "ITA s.20(16)",
        "concept": "Total terminal loss across all classes",
        "ita_heading": "Deduction of remaining UCC when a class is fully disposed of",
    },
}


def s8_class_lines(cls: str) -> dict:
    """Build legal_basis dict for one CCA class's 10 line keys on Schedule 8."""
    rate = CCA_RATES.get(cls, "see Reg Sch II")
    common_basis = {
        "primary": "ITA s.20(1)(a)",
        "concept": f"Capital Cost Allowance — Class {cls} ({rate})",
        "ita_heading": f"Income Tax Regulations Schedule II — Class {cls}",
        "additional": [f"Reg 1100(1) — class {cls} rate", "Reg Sch II — class definitions"],
    }
    return {
        f"uccc_class_{cls}_open":            {**common_basis, "concept": f"UCC opening balance, Class {cls}"},
        f"additions_class_{cls}":            {**common_basis, "concept": f"Additions during the year, Class {cls}"},
        f"dispositions_class_{cls}_proceeds":{**common_basis, "concept": f"Disposition proceeds, Class {cls} — capped at original cost (ITA s.13(21) 'proceeds of disposition')"},
        f"class_{cls}_is_closed":            {**common_basis, "concept": f"Class {cls} closed-out flag (no remaining property)"},
        f"uccc_class_{cls}_pre_cca":         {**common_basis, "concept": f"UCC pre-CCA, Class {cls} — opening + additions − dispositions"},
        f"recapture_class_{cls}":            {"primary": "ITA s.13(1)", "concept": f"Recapture of CCA, Class {cls}", "ita_heading": "Income inclusion when proceeds exceed UCC"},
        f"terminal_loss_class_{cls}":        {"primary": "ITA s.20(16)", "concept": f"Terminal loss, Class {cls}", "ita_heading": "Deduction of remaining UCC when class is fully disposed"},
        f"uccc_class_{cls}_for_cca":         {**common_basis, "concept": f"UCC base for CCA computation, Class {cls}"},
        f"cca_class_{cls}":                  {**common_basis, "concept": f"CCA claimed for the year, Class {cls} (rate {rate})"},
        f"uccc_class_{cls}_close":           {**common_basis, "concept": f"UCC closing balance, Class {cls}"},
    }


def build_schedule_8_mapping() -> dict:
    out = {}
    for cls in CCA_CLASSES:
        out.update(s8_class_lines(cls))
    out.update(SCHEDULE_8_EXTRAS)
    return out


# =============================================================
# Apply
# =============================================================

def merge_legal_basis(line: dict, payload: dict):
    existing = line.get("legal_basis")
    if not existing:
        line["legal_basis"] = dict(payload)
    elif isinstance(existing, dict):
        for k, v in payload.items():
            if not existing.get(k):
                existing[k] = v
    else:
        line["legal_basis"] = {"primary": existing, **payload}


def apply_to_form(form_path: Path, mapping: dict) -> int:
    if not form_path.exists():
        return 0
    data = json.loads(form_path.read_text(encoding="utf-8"))
    lines = data.get("lines") or {}
    updated = 0
    for line_key, payload in mapping.items():
        ln = lines.get(line_key)
        if not ln:
            continue
        merge_legal_basis(ln, payload)
        updated += 1
    if updated:
        form_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    return updated


def main():
    schedule_8 = build_schedule_8_mapping()
    files = 0
    total = 0

    # T1 stragglers
    if DIST.exists():
        for year_dir in sorted(DIST.iterdir()):
            if not (year_dir.is_dir() and year_dir.name.isdigit()):
                continue
            n = apply_to_form(year_dir / "T1.json", T1_STRAGGLERS)
            if n:
                total += n; files += 1
                print(f"  {year_dir.name}/T1.json (stragglers): +{n}")

    # T2 corporate schedules
    if DIST_CORP.exists():
        for year_dir in sorted(DIST_CORP.iterdir()):
            if not (year_dir.is_dir() and year_dir.name.isdigit()):
                continue
            mapping_files = [
                ("T2_SCHEDULE_7.json", T2_SCHEDULE_7),
                ("T2_SCHEDULE_8.json", schedule_8),
                ("T2_SCHEDULE_53.json", T2_SCHEDULE_53),
                ("T2_SCHEDULE_54.json", T2_SCHEDULE_54),
                ("T2_SCHEDULE_89.json", T2_SCHEDULE_89),
                ("T2054.json", T2054_BACKFILL),
            ]
            for filename, mapping in mapping_files:
                n = apply_to_form(year_dir / filename, mapping)
                if n:
                    total += n; files += 1
                    print(f"  {year_dir.name}/{filename}: +{n}")

    print()
    print(f"Pass 2 backfill: {total} citations across {files} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
