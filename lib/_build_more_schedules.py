"""Build additional declarative models: Schedule 5, Schedule 12, T1032, T1206, RC381."""
import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "lib" / "forms"


def w(code: str, d: dict) -> None:
    p = OUT_DIR / f"{code.lower()}.declarative.json"
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  wrote {p.name}  ({len(d.get('lines', {}))} lines)")


# ===== Schedule 5 — Amounts for spouse, common-law partner, and dependants =====
sch5 = {
    "form_code": "Schedule_5",
    "title": "Amounts for Spouse or Common-Law Partner and Dependants",
    "form_type": "schedule",
    "feeds_form": "T1",
    "feeds_lines": ["30300", "30400", "30425", "30450", "30500"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "spouse_net_income":  {"title": "Net income of spouse / common-law partner",
                                 "type": "money", "source": {"kind": "manual_entry"}},
        "30300": {"title": "Spouse or common-law partner amount",
                   "type": "money",
                   "eligibility": {"marital_status_in": ["married", "common_law"]},
                   "source": {"kind": "computed",
                               "formula": "non_neg(indexed('spouse_amount') - filing('spouse_net_income'))",
                               "feeds_t1_line": "30300",
                               "comment": "ITA s.118(1)(a): up to spouse_amount, reduced dollar-for-dollar by spouse's net income."}},
        "eligible_dependant_net_income": {"title": "Net income of eligible dependant",
                                            "type": "money", "source": {"kind": "manual_entry"}},
        "30400": {"title": "Amount for an eligible dependant",
                   "type": "money",
                   "eligibility": {"has_eligible_dependant": True},
                   "source": {"kind": "computed",
                               "formula": "non_neg(indexed('eligible_dependant_amount') - filing('eligible_dependant_net_income'))",
                               "feeds_t1_line": "30400"}},
        "30425": {"title": "Canada caregiver amount for spouse or eligible dependant 18+",
                   "type": "money",
                   "source": {"kind": "computed",
                               "formula": "phased_amount based on dependant net income; cap @rates.federal.indexed_amounts.canada_caregiver_amount",
                               "feeds_t1_line": "30425"}},
        "30450": {"title": "Canada caregiver amount for other infirm dependants 18+",
                   "type": "money",
                   "source": {"kind": "computed", "feeds_t1_line": "30450"}},
        "30500": {"title": "Canada caregiver amount for infirm children under 18",
                   "type": "money",
                   "source": {"kind": "rate_lookup",
                               "ref": "@rates.federal.indexed_amounts.canada_caregiver_amount",
                               "feeds_t1_line": "30500"}},
    },
}
w("schedule_5", sch5)


# ===== Schedule 12 — Federal Multigenerational Home Renovation Tax Credit (older years had different content) =====
# Note: Schedule 12 has been used for AMT, MHRTC, etc. depending on year. We'll model the AMT version
# since AMT was significantly reformed for 2024+.
sch12 = {
    "form_code": "Schedule_12",
    "title": "Multigenerational Home Renovation Tax Credit (2023+) / AMT calculations (older)",
    "form_type": "schedule",
    "feeds_form": "T1",
    "feeds_lines": ["45355"],
    "applicable_years": list(range(2023, 2027)),
    "notes": "From 2023, line 45355 is for the Multigenerational Home Renovation Tax Credit. AMT moved to Form T691.",
    "lines": {
        "qualifying_expenses": {"title": "Qualifying renovation expenses (cap $50,000 per renovation)",
                                  "type": "money", "source": {"kind": "manual_entry"}},
        "45355": {"title": "Multigenerational Home Renovation Tax Credit",
                   "type": "money",
                   "source": {"kind": "computed",
                               "formula": "min(line('qualifying_expenses'), 50000) * 0.15",
                               "feeds_t1_line": "45355"}},
    },
}
w("schedule_12", sch12)


# ===== T1032 — Joint Election to Split Pension Income =====
t1032 = {
    "form_code": "T1032",
    "title": "Joint Election to Split Pension Income",
    "form_type": "election",
    "feeds_form": "T1",
    "feeds_lines": ["11600", "21000"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "transferring_spouse_eligible_pension":
            {"title": "Eligible pension income of transferring spouse",
              "type": "money", "source": {"kind": "manual_entry"}},
        "elected_split_amount":
            {"title": "Elected split-pension amount (max 50% of eligible pension)",
              "type": "money",
              "source": {"kind": "computed",
                          "formula": "min(0.5 * line('transferring_spouse_eligible_pension'), 0)"}},
        "11600": {"title": "Elected split-pension amount (received by receiving spouse)",
                   "type": "money",
                   "source": {"kind": "computed", "formula": "line('elected_split_amount')",
                               "feeds_t1_line": "11600"}},
        "21000": {"title": "Deduction for elected split-pension amount (transferring spouse)",
                   "type": "money",
                   "source": {"kind": "computed", "formula": "line('elected_split_amount')",
                               "feeds_t1_line": "21000"}},
    },
}
w("t1032", t1032)


# ===== T1206 — Tax on Split Income (TOSI) =====
t1206 = {
    "form_code": "T1206",
    "title": "Tax on Split Income (TOSI)",
    "form_type": "supporting_form",
    "feeds_form": "T1",
    "feeds_lines": ["40424"],
    "applicable_years": list(range(2018, 2027)),
    "notes": "TOSI applies the highest federal rate (33%) to split income of certain individuals (kiddie tax + adult split income).",
    "lines": {
        "split_income": {"title": "Total split income subject to TOSI",
                          "type": "money", "source": {"kind": "manual_entry"}},
        "40424": {"title": "Federal tax on split income",
                   "type": "money",
                   "source": {"kind": "computed",
                               "formula": "line_split_income * @rates.federal.tax_brackets[-1].rate (=33% top marginal)",
                               "feeds_t1_line": "40424"}},
    },
}
w("t1206", t1206)


# ===== RC381 — Inter-provincial Calculation for CPP/QPP Contributions and Overpayments =====
rc381 = {
    "form_code": "RC381",
    "title": "Inter-provincial Calculation for CPP/QPP Contributions and Overpayments",
    "form_type": "supporting_form",
    "feeds_form": "T1",
    "feeds_lines": ["22215", "30800", "31000", "42100", "44800"],
    "applicable_years": list(range(2018, 2027)),
    "notes": "Used when a person worked in both Quebec (QPP) and another province (CPP) in the year. Replaces Schedule 8 in those cases.",
    "lines": {
        "30800": {"title": "Combined CPP+QPP base contributions through employment",
                   "type": "money",
                   "source": {"kind": "computed", "feeds_t1_line": "30800"}},
        "31000": {"title": "Combined CPP+QPP contributions on self-employment",
                   "type": "money",
                   "source": {"kind": "computed", "feeds_t1_line": "31000"}},
        "22215": {"title": "Deduction for enhanced contributions on employment",
                   "type": "money",
                   "source": {"kind": "computed", "feeds_t1_line": "22215"}},
        "44800": {"title": "CPP/QPP overpayment (refundable)",
                   "type": "money",
                   "source": {"kind": "computed", "feeds_t1_line": "44800"}},
        "42100": {"title": "CPP contributions payable on self-employment",
                   "type": "money",
                   "source": {"kind": "computed", "formula": "line_31000",
                               "feeds_t1_line": "42100"}},
    },
}
w("rc381", rc381)


# ===== T691 — Alternative Minimum Tax =====
# AMT model (simplified): AMTI = taxable income + capital-gains add-back (regular includes 50%, AMT includes 100%)
# Then AMT = max(0, (AMTI - exemption) * rate - basic AMT credits).
# Line 41700 takes max(regular_net_federal_tax, AMT). Reformed for 2024 (Bill C-69):
# exemption raised to $173,205 (basic), rate to 20.5%.
t691 = {
    "form_code": "T691",
    "title": "Alternative Minimum Tax",
    "form_type": "supporting_form",
    "feeds_form": "T1",
    "feeds_lines": ["41700", "40427"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "capital_gains_addback": {
            "title": "Capital gains add-back (other 50% to make AMT inclusion 100%)",
            "type": "money",
            "source": {"kind": "computed",
                        "formula": "line('T1', 12700)",
                        "comment": "Regular line 12700 already at 50% inclusion; AMT requires 100%, so add back the other 50% (= same value as line 12700)."}},
        "amt_taxable_income": {
            "title": "Adjusted taxable income for AMT (AMTI)",
            "type": "money",
            "source": {"kind": "computed",
                        "formula": "line('T1', 26000) + line('capital_gains_addback')"}},
        "amt_exemption": {
            "title": "AMT basic exemption",
            "type": "money",
            "source": {"kind": "computed",
                        "formula": "rates.federal.amt.exemption"}},
        "amt_rate": {
            "title": "AMT rate (2024+: 20.5%, pre-2024: 15%)",
            "type": "decimal",
            "source": {"kind": "computed",
                        "formula": "rates.federal.amt.rate"}},
        "amt_basic_credits": {
            "title": "Basic AMT non-refundable credits (BPA + CPP + EI at AMT rate)",
            "type": "money",
            "source": {"kind": "computed",
                        "formula": "(line('T1', 30000) + line('T1', 30800) + line('T1', 31200)) * line('amt_rate')",
                        "comment": "Subset of regular non-refundable credits allowed against AMT."}},
        "amt_calculated": {
            "title": "AMT amount payable (before comparison with regular tax)",
            "type": "money",
            "source": {"kind": "computed",
                        "formula": "non_neg((line('amt_taxable_income') - line('amt_exemption')) * line('amt_rate') - line('amt_basic_credits'))"}},
        "amt_excess_over_regular": {
            "title": "AMT excess over regular net federal tax (the AMT addition)",
            "type": "money",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('amt_calculated') - line('regular_net_federal_tax'))",
                        "comment": "If positive, this gets added to line 41700 as the AMT delta. Generates a 7-year carryforward (line 40427)."}},
        "regular_net_federal_tax": {
            "title": "Regular net federal tax (T1 line 41700 BEFORE AMT comparison)",
            "type": "money",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('T1', 40400) - line('T1', 33800) - line('T1', 40425) - line('T1', 40500) - line('T1', 41200))",
                        "comment": "Mirrors the T1.41700 formula. Engine evaluates this independently to avoid cycle when T1.41700 references AMT."}},
        "40427": {"title": "Minimum tax carryover from prior years",
                   "type": "money", "source": {"kind": "manual_entry",
                                                  "comment": "User enters carryforward from prior AMT years (Form T691 line 40427)."}},
    },
}
w("t691", t691)


print("\nAll additional declaratives written.")
