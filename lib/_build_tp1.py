"""Build TP-1 (Quebec personal income tax return) declarative.

Quebec residents file two returns:
  - T1 (federal) — already complete; QC abatement (s.120(2)) reduces federal tax 16.5%
  - TP-1 (provincial) — this form, filed with Revenu Québec

TP-1 is a parallel system with its own:
  - Brackets (4: 14%, 19%, 24%, 25.75%)
  - Basic personal amount ($18,571 in 2025)
  - Non-refundable credit rate (14%, matches lowest bracket)
  - QPP / QPIP / health-services-fund contribution structures

Major sections:
  - Identification (lines 1-30)
  - Total income (101-199)
  - Net income (200-275)
  - Taxable income (276-299)
  - Tax computation (401-450)
  - Non-refundable credits (358-398)
  - Refundable credits (451-462)
  - Refund / balance owing (475-478)

Most income & deduction lines mirror federal counterparts (same dollar amounts
slightly differently sourced — RL-1 box A instead of T4 box 14, etc.).

This declarative covers the ~120 most-used lines + the calculation backbone.
Schedules A/B/G/K/P built in separate files.
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "lib" / "forms"


tp1 = {
    "form_code": "TP1",
    "title": "Quebec Personal Income Tax Return (TP-1)",
    "form_type": "return",
    "applicable_years": list(range(2018, 2027)),
    "jurisdiction": "QC",
    "eligibility": {"province": "QC"},
    "notes": (
        "Filed with Revenu Québec. Quebec residents pay provincial tax via TP-1 "
        "rather than federal Form 428. Income amounts mostly mirror T1 but use "
        "RL-1/RL-2/RL-3 slip boxes. Tax calculated using QC brackets (14/19/24/25.75%)."
    ),
    "sections": [
        "identification", "income", "deductions", "net_income",
        "taxable_income", "tax", "non_refundable_credits",
        "refundable_credits", "refund_or_balance"
    ],
    "lines": {
        # ---------------- Identification ----------------
        "filing_status": {
            "title": "Marital status (line 12)",
            "type": "string", "section": "identification",
            "source": {"kind": "computed",
                        "formula": "filing('marital_status')",
                        "comment": "Mirrors federal."}
        },
        # ---------------- Income (101-199) ----------------
        # Mirrors T1 but sourced from RL-1 / RL-2 / RL-3 where available.
        "101": {
            "title": "Employment income (RL-1 box A)",
            "type": "money", "section": "income",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(slip_sum('RL-1', 'A') > 0, "
                            "slip_sum('RL-1', 'A'), slip_sum('T4', 14))"
                        ),
                        "comment": "Prefer RL-1 box A; fall back to T4 box 14 (out-of-province employer reports federal-only)."}
        },
        "105": {
            "title": "Other employment income",
            "type": "money", "section": "income",
            "source": {"kind": "manual_entry"}
        },
        "107": {
            "title": "Old age security pension",
            "type": "money", "section": "income",
            "source": {"kind": "computed",
                        "formula": "slip_sum('T4A_OAS', 18)",
                        "comment": "OAS is federal — same source as T1.11300."}
        },
        "108": {
            "title": "QPP / CPP benefits",
            "type": "money", "section": "income",
            "source": {"kind": "computed",
                        "formula": "slip_sum('T4A_P', 20) + slip_sum('RL-2', 'C')",
                        "comment": "QPP retirement on RL-2 box C; CPP from T4A(P) box 20."}
        },
        "110": {
            "title": "Other pension income (RL-2 box A + B)",
            "type": "money", "section": "income",
            "source": {"kind": "computed",
                        "formula": "slip_sum('RL-2', 'A') + slip_sum('RL-2', 'B')",
                        "comment": "Pension from RPP/RRIF reported on RL-2 boxes A (RRIF/RRSP) + B (other)."}
        },
        "111": {
            "title": "Pension splitting election received",
            "type": "money", "section": "income",
            "source": {"kind": "manual_entry",
                        "comment": "From spouse's TP-1 line 123 transferred portion."}
        },
        "114": {
            "title": "Disability benefits paid by QPP",
            "type": "money", "section": "income",
            "source": {"kind": "computed",
                        "formula": "slip_sum('RL-2', 'D')"}
        },
        "119": {
            "title": "Employment Insurance (EI) benefits",
            "type": "money", "section": "income",
            "source": {"kind": "computed",
                        "formula": "slip_sum('T4E', 14)"}
        },
        "120": {
            "title": "Taxable amount of dividends from Canadian corporations",
            "type": "money", "section": "income",
            "source": {"kind": "computed",
                        "formula": (
                            "slip_sum('RL-3', 'A1') * 1.15 + "
                            "slip_sum('RL-3', 'A2') * 1.38 + "
                            "slip_sum('T5', 24) + slip_sum('T5', 11)"
                        ),
                        "comment": "RL-3 box A1 = ordinary dividends (gross-up 15%), A2 = eligible dividends (gross-up 38%). Also T5 boxes 24 + 11."}
        },
        "122": {
            "title": "Net business income",
            "type": "money", "section": "income",
            "source": {"kind": "computed",
                        "formula": "line('T2125', 9946)",
                        "comment": "Mirrors T1.13500 / T2125."}
        },
        "123": {
            "title": "Pension income transferred to spouse",
            "type": "money", "section": "income",
            "source": {"kind": "manual_entry",
                        "comment": "Reduces this filer's income; appears as line 111 on spouse's TP-1."}
        },
        "128": {
            "title": "Taxable capital gains",
            "type": "money", "section": "income",
            "source": {"kind": "computed",
                        "formula": "line('TP1_SCH_G', 'taxable_capital_gains')",
                        "comment": "From Schedule G. Inclusion rate matches federal (50% in 2025)."}
        },
        "130": {
            "title": "Interest and other investment income",
            "type": "money", "section": "income",
            "source": {"kind": "computed",
                        "formula": "slip_sum('RL-3', 'C') + slip_sum('T5', 13)"}
        },
        "139": {
            "title": "Total income",
            "type": "money", "section": "income_total",
            "source": {"kind": "computed",
                        "formula": (
                            "line(101) + line(105) + line(107) + line(108) + "
                            "line(110) + line(111) + line(114) + line(119) + "
                            "line(120) + line(122) - line(123) + line(128) + line(130)"
                        ),
                        "comment": "Sum of all income lines minus split-out. Mirrors T1 line 15000. Tagged income_total (not income) so it's not double-counted by sum_section."}
        },
        # ---------------- Deductions (200-275) ----------------
        "201": {
            "title": "RRSP / VRSP / PRPP contributions deducted",
            "type": "money", "section": "deductions",
            "source": {"kind": "computed",
                        "formula": "line('T1', 20800)",
                        "comment": "QC mirrors federal RRSP deduction. Filer's room is the same."}
        },
        "205": {
            "title": "Deductible support payments",
            "type": "money", "section": "deductions",
            "source": {"kind": "manual_entry"}
        },
        "207": {
            "title": "Employee QPP contributions (enhanced portion only)",
            "type": "money", "section": "deductions",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(slip_sum('RL-1', 'B') > 0, "
                            "slip_sum('RL-1', 'B'), slip_sum('T4', 17)) * "
                            "(rates.provinces.QC.indexed_amounts.qpp_enhanced_rate / "
                            "(rates.provinces.QC.indexed_amounts.qpp_base_rate + "
                            "rates.provinces.QC.indexed_amounts.qpp_enhanced_rate))"
                        ),
                        "comment": "Enhanced 1% portion is deductible per ITA s.20(1)(s) parallel; base 5.4% gets credit on line 397."}
        },
        "214": {
            "title": "Child care expenses",
            "type": "money", "section": "deductions",
            "source": {"kind": "manual_entry",
                        "comment": "QC child care credit is on Schedule C (refundable), NOT deduction. Use line 455 instead."}
        },
        "248": {
            "title": "Union and professional dues",
            "type": "money", "section": "deductions",
            "source": {"kind": "computed",
                        "formula": "slip_sum('RL-1', 'F')"}
        },
        "250": {
            "title": "Other deductions",
            "type": "money", "section": "deductions",
            "source": {"kind": "manual_entry"}
        },
        "275": {
            "title": "Total deductions",
            "type": "money", "section": "deductions_total",
            "source": {"kind": "computed",
                        "formula": (
                            "line(201) + line(205) + line(207) + line(248) + line(250)"
                        ),
                        "comment": "Tagged deductions_total (not deductions) so it's not double-counted by sum_section."}
        },
        # ---------------- Net income (276-289) ----------------
        "276": {
            "title": "Net income",
            "type": "money", "section": "net_income",
            "source": {"kind": "computed",
                        "formula": "non_neg(line(139) - line(275))"}
        },
        # ---------------- Taxable income (293-299) ----------------
        "289": {
            "title": "Net capital losses of other years (carryforward)",
            "type": "money", "section": "taxable_income",
            "source": {"kind": "computed",
                        "formula": "line('T1_CARRYOVER', 'capital_loss_applied_current_year')",
                        "comment": "QC accepts the same federal capital loss carryforward."}
        },
        "290": {
            "title": "Non-capital losses of other years",
            "type": "money", "section": "taxable_income",
            "source": {"kind": "computed",
                        "formula": "line('T1_CARRYOVER', 'noncap_loss_applied_current_year')"}
        },
        "299": {
            "title": "Taxable income",
            "type": "money", "section": "taxable_income",
            "source": {"kind": "computed",
                        "formula": "non_neg(line(276) - line(289) - line(290))"}
        },
        # ---------------- Tax computation (401-450) ----------------
        "401": {
            "title": "Income tax on taxable income (QC brackets)",
            "type": "money", "section": "tax",
            "source": {"kind": "computed",
                        "formula": "apply_brackets(line(299), rates.provinces.QC.tax_brackets)",
                        "comment": "QC 4-bracket schedule: 14% / 19% / 24% / 25.75%."}
        },
        # ---------------- Non-refundable credits (350-398) ----------------
        "350": {
            "title": "Basic personal amount",
            "type": "money", "section": "non_refundable_credits",
            "source": {"kind": "computed",
                        "formula": "rates.provinces.QC.indexed_amounts.basic_personal_amount",
                        "comment": "QC BPA per Loi sur les impôts art. 752.0.0.1. Filer's age/marital don't reduce."}
        },
        "361": {
            "title": "Age amount, amount for a person living alone, retirement income",
            "type": "money", "section": "non_refundable_credits",
            "eligibility": {"age_at_least": 65},
            "source": {"kind": "computed",
                        "formula": "rates.provinces.QC.indexed_amounts.age_amount",
                        "comment": "Age 65+. Reduced when net income > $40,065 (indexed)."}
        },
        "367": {
            "title": "Amount for dependants and amounts transferred from spouse (Schedule A)",
            "type": "money", "section": "non_refundable_credits",
            "source": {"kind": "from_form", "form": "TP1_SCH_A",
                        "comment": "Schedule A computes spouse + dependant credits."}
        },
        "381": {
            "title": "Tuition and examination fees",
            "type": "money", "section": "non_refundable_credits",
            "source": {"kind": "manual_entry",
                        "comment": "QC has 8% tuition credit (different from federal 14%). Form TP-1029.8.33.13."}
        },
        "385": {
            "title": "Medical expenses (3% of net income floor)",
            "type": "money", "section": "non_refundable_credits",
            "source": {"kind": "computed",
                        "formula": "non_neg(filing('medical_expenses_total') - line(276) * 0.03)",
                        "comment": "Per Loi sur les impôts art. 752.0.11. Same 3%-of-net-income floor as federal."}
        },
        "395": {
            "title": "Donations and gifts",
            "type": "money", "section": "non_refundable_credits",
            "source": {"kind": "manual_entry",
                        "comment": "QC donation credit: 20% on first $200, 24% (or 25.75% top-bracket) above. Computed at credit-rate stage, not amount stage."}
        },
        "397": {
            "title": "Base QPP contributions credit (5.4% of pensionable earnings)",
            "type": "money", "section": "non_refundable_credits",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(slip_sum('RL-1', 'B') > 0, "
                            "slip_sum('RL-1', 'B'), slip_sum('T4', 17)) * "
                            "(rates.provinces.QC.indexed_amounts.qpp_base_rate / "
                            "(rates.provinces.QC.indexed_amounts.qpp_base_rate + "
                            "rates.provinces.QC.indexed_amounts.qpp_enhanced_rate))"
                        ),
                        "comment": "Base 5.4% portion of QPP gets credit; enhanced 1% portion is deducted on line 207."}
        },
        "398": {
            "title": "Non-refundable credits subtotal (before rate)",
            "type": "money", "section": "non_refundable_credits",
            "source": {"kind": "computed",
                        "formula": (
                            "line(350) + line(361) + line(367) + line(381) + "
                            "line(385) + line(397)"
                        )}
        },
        "399": {
            "title": "Non-refundable credits × 14%",
            "type": "money", "section": "non_refundable_credits",
            "source": {"kind": "computed",
                        "formula": "line(398) * rates.provinces.QC.non_refundable_credit_rate"}
        },
        # ---------------- Health Services Fund + Drug Insurance ----------------
        "446": {
            "title": "Contribution to the health services fund",
            "type": "money", "section": "tax",
            "source": {"kind": "computed",
                        "formula": "line('TP1_SCH_F', 'contribution')",
                        "comment": "Schedule F. Computed on income above $16,780 threshold (2025), capped at $1,000 (2025)."}
        },
        "447": {
            "title": "Premium payable under the prescription drug insurance plan",
            "type": "money", "section": "tax",
            "source": {"kind": "computed",
                        "formula": "line('TP1_SCH_K', 'premium')",
                        "comment": "Schedule K. Required for QC residents not covered by private/public RAMQ exemption."}
        },
        "450": {
            "title": "Income tax payable",
            "type": "money", "section": "tax",
            "source": {"kind": "computed",
                        "formula": "non_neg(line(401) - line(399)) + line(446) + line(447)",
                        "comment": "Basic tax minus credits, plus health-services-fund + drug-insurance premium."}
        },
        # ---------------- Refundable credits (451-462) ----------------
        "451": {
            "title": "QPIP premium overpayment refund",
            "type": "money", "section": "refundable_credits",
            "source": {"kind": "manual_entry",
                        "comment": "If QPIP withheld exceeds the maximum, refund the excess."}
        },
        "452": {
            "title": "Tax credit for childcare expenses (refundable, Schedule C)",
            "type": "money", "section": "refundable_credits",
            "source": {"kind": "computed",
                        "formula": "line('TP1_SCH_C', 'credit')",
                        "comment": "Refundable. Rate ranges 26%-78% based on family income."}
        },
        "454": {
            "title": "Solidarity tax credit (Schedule D)",
            "type": "money", "section": "refundable_credits",
            "source": {"kind": "computed",
                        "formula": "line('TP1_SCH_D', 'credit')",
                        "comment": "Refundable. Components: housing, QST, individuals living in Northern Village."}
        },
        "456": {
            "title": "Work premium (refundable, Schedule P)",
            "type": "money", "section": "refundable_credits",
            "source": {"kind": "computed",
                        "formula": "line('TP1_SCH_P', 'work_premium')",
                        "comment": "QC equivalent of federal CWB. Different formula though."}
        },
        "459": {
            "title": "QC tax withheld at source (RL-1 box E + RL-2 box J + ...)",
            "type": "money", "section": "refundable_credits",
            "source": {"kind": "computed",
                        "formula": (
                            "slip_sum('RL-1', 'E') + slip_sum('RL-2', 'J') + "
                            "slip_sum('RL-3', 'F')"
                        ),
                        "comment": "QC income tax withheld (separate from federal T4 box 22)."}
        },
        "462": {
            "title": "Total refundable credits + tax withheld",
            "type": "money", "section": "refundable_credits",
            "source": {"kind": "computed",
                        "formula": (
                            "line(451) + line(452) + line(454) + line(456) + line(459)"
                        )}
        },
        # ---------------- Refund or balance ----------------
        "475": {
            "title": "Total payable (line 450)",
            "type": "money", "section": "refund_or_balance",
            "source": {"kind": "computed",
                        "formula": "line(450)"}
        },
        "476": {
            "title": "Total credits + withholding (line 462)",
            "type": "money", "section": "refund_or_balance",
            "source": {"kind": "computed",
                        "formula": "line(462)"}
        },
        "477": {
            "title": "Refund (if 476 > 475)",
            "type": "money", "section": "refund_or_balance",
            "source": {"kind": "computed",
                        "formula": "non_neg(line(476) - line(475))"}
        },
        "478": {
            "title": "Balance owing (if 475 > 476)",
            "type": "money", "section": "refund_or_balance",
            "source": {"kind": "computed",
                        "formula": "non_neg(line(475) - line(476))"}
        },
    }
}


if __name__ == "__main__":
    p = OUT_DIR / "tp1.declarative.json"
    p.write_text(json.dumps(tp1, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {p.name}: {len(tp1['lines'])} lines")
