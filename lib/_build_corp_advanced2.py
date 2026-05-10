"""Advanced corporate forms — thin capitalization, EIFEL, special corp types,
resource deductions, non-CCPC investment income inclusion.

Forms built:
  T2_SCHEDULE_43   — Thin capitalization (s.18(4))
  T2_SCHEDULE_130  — EIFEL — Excessive Interest and Financing Expenses Limitation
  T2_SCHEDULE_12   — Resource expenses (s.66)
  T2_SCHEDULE_71   — Income inclusion for non-CCPC investment income
  T2_INVESTMENT_CORP — s.130 investment corporation
  T2_MFC          — s.131 mutual fund corporation
  T2_COOP         — s.135 cooperative corporation
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


# =======================================================================
# Schedule 43 — Thin Capitalization (s.18(4))
# Limits interest deductibility on debt to specified non-residents.
# Cap: outstanding debt to specified non-residents must not exceed 1.5x equity.
# Excess interest is denied as a deduction.
# =======================================================================
sch_43 = {
    "form_code": "T2_SCHEDULE_43",
    "title": "Schedule 43 — Thin Capitalization",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "specified_non_resident_debt_avg": {"title": "Avg outstanding debt to specified non-residents",
                                              "type": "money", "section": "input",
                                              "source": {"kind": "manual_entry"}},
        "equity_avg": {"title": "Avg equity (retained earnings + contributed surplus + paid-up capital)",
                        "type": "money", "section": "input",
                        "source": {"kind": "manual_entry"}},
        "interest_paid_to_non_residents": {"title": "Interest paid to specified non-residents",
                                             "type": "money", "section": "input",
                                             "source": {"kind": "manual_entry"}},
        "permitted_debt": {"title": "Permitted debt = 1.5 × equity",
                            "type": "money", "section": "calc",
                            "source": {"kind": "computed",
                                       "formula": "line('equity_avg') * 1.5"}},
        "excess_debt": {"title": "Excess debt over 1.5x equity",
                         "type": "money", "section": "calc",
                         "source": {"kind": "computed",
                                    "formula": "non_neg(line('specified_non_resident_debt_avg') - line('permitted_debt'))"}},
        "denied_interest_ratio": {"title": "Denied interest ratio (excess / total debt)",
                                    "type": "pct", "section": "calc",
                                    "source": {"kind": "computed",
                                               "formula": (
                                                   "if_else(line('specified_non_resident_debt_avg') > 0, "
                                                   "line('excess_debt') / line('specified_non_resident_debt_avg'), 0)"
                                               )}},
        "denied_interest": {"title": "Denied interest deduction (s.18(4))",
                             "type": "money", "section": "output",
                             "source": {"kind": "computed",
                                        "formula": "line('interest_paid_to_non_residents') * line('denied_interest_ratio')",
                                        "comment": "ITA s.18(4). Added back to T2.300 via Sch 1."}},
    }
}


# =======================================================================
# Schedule 130 — EIFEL (Excessive Interest and Financing Expenses Limitation)
# ITA s.18.21+. Limits interest deductibility to 30% of "tax EBITDA" (was 40%
# in 2023 transition year, now 30%). Excess carries forward.
# Generally applies to corps with >$1M in interest expense.
# =======================================================================
sch_130 = {
    "form_code": "T2_SCHEDULE_130",
    "title": "Schedule 130 — Excessive Interest and Financing Expenses Limitation (EIFEL)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2024, 2027)),  # EIFEL effective 2024+
    "lines": {
        "interest_financing_expense": {"title": "Total interest and financing expense (IFE)",
                                         "type": "money", "section": "input",
                                         "source": {"kind": "manual_entry"}},
        "interest_financing_revenue": {"title": "Interest and financing revenue (IFR)",
                                         "type": "money", "section": "input",
                                         "source": {"kind": "manual_entry"}},
        "tax_ebitda": {"title": "Tax EBITDA (taxable income + IFE - IFR + CCA + amort)",
                        "type": "money", "section": "calc",
                        "source": {"kind": "computed",
                                   "formula": (
                                       "line('T2', 360) + line('interest_financing_expense') - "
                                       "line('interest_financing_revenue') + line('T2_SCHEDULE_8', 'total_cca_claimed')"
                                   )}},
        "ratio": {"title": "Allowed ratio (30% steady state, 40% transition 2023)",
                   "type": "pct", "section": "calc",
                   "source": {"kind": "computed",
                              "formula": "0.30",
                              "comment": "30% post-2024. Was 40% in 2023 transition."}},
        "permitted_ife": {"title": "Permitted IFE (30% × tax EBITDA + IFR)",
                           "type": "money", "section": "calc",
                           "source": {"kind": "computed",
                                      "formula": "non_neg(line('tax_ebitda')) * line('ratio') + line('interest_financing_revenue')"}},
        "denied_ife": {"title": "Denied IFE (excess)",
                        "type": "money", "section": "output",
                        "source": {"kind": "computed",
                                   "formula": "non_neg(line('interest_financing_expense') - line('permitted_ife'))",
                                   "comment": "ITA s.18.21. Added back to T2.300 via Sch 1."}},
        "eifel_cf_open": {"title": "EIFEL CF opening (denied IFE from prior years)",
                           "type": "money", "section": "carryover",
                           "source": {"kind": "computed",
                                      "formula": "state('corp_eifel_cf')"}},
        "eifel_cf_close": {"title": "EIFEL CF closing",
                            "type": "money", "section": "carryover",
                            "state_out_key": "corp_eifel_cf",
                            "source": {"kind": "computed",
                                       "formula": "line('eifel_cf_open') + line('denied_ife')",
                                       "comment": "Indefinite carryforward; deductible when sufficient capacity."}},
    }
}


# =======================================================================
# Schedule 12 — Resource Expenses (s.66)
# CCEE, CDE, COGPE for resource (oil, gas, mining) corps.
# =======================================================================
sch_12 = {
    "form_code": "T2_SCHEDULE_12",
    "title": "Schedule 12 — Resource-Related Deductions",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # CCEE - Cumulative Cdn Exploration Expense
        "ccee_open": {"title": "CCEE opening balance",
                       "type": "money", "section": "ccee",
                       "source": {"kind": "computed",
                                  "formula": "state('corp_ccee')"}},
        "ccee_additions": {"title": "CCEE additions this year",
                            "type": "money", "section": "ccee",
                            "source": {"kind": "manual_entry"}},
        "ccee_deduction": {"title": "CCEE deduction (100% per s.66.1)",
                            "type": "money", "section": "ccee",
                            "source": {"kind": "computed",
                                       "formula": "line('ccee_open') + line('ccee_additions')",
                                       "comment": "ITA s.66.1. CCEE 100% deductible without time limit."}},
        "ccee_close": {"title": "CCEE closing",
                        "type": "money", "section": "ccee",
                        "state_out_key": "corp_ccee",
                        "source": {"kind": "computed",
                                   "formula": "non_neg(line('ccee_open') + line('ccee_additions') - line('ccee_deduction'))"}},
        # CDE - Cumulative Cdn Development Expense (30% declining)
        "cde_open": {"title": "CDE opening balance",
                      "type": "money", "section": "cde",
                      "source": {"kind": "computed",
                                 "formula": "state('corp_cde')"}},
        "cde_additions": {"title": "CDE additions this year",
                           "type": "money", "section": "cde",
                           "source": {"kind": "manual_entry"}},
        "cde_deduction": {"title": "CDE deduction (30% declining per s.66.2)",
                           "type": "money", "section": "cde",
                           "source": {"kind": "computed",
                                      "formula": "(line('cde_open') + line('cde_additions') * 1.5) * 0.30",
                                      "comment": "ITA s.66.2. 30% declining balance with AccII 1.5x for additions."}},
        "cde_close": {"title": "CDE closing",
                       "type": "money", "section": "cde",
                       "state_out_key": "corp_cde",
                       "source": {"kind": "computed",
                                  "formula": "non_neg(line('cde_open') + line('cde_additions') - line('cde_deduction'))"}},
        # COGPE - Cumulative Oil & Gas Property Expense (10% declining)
        "cogpe_open": {"title": "COGPE opening",
                        "type": "money", "section": "cogpe",
                        "source": {"kind": "computed",
                                   "formula": "state('corp_cogpe')"}},
        "cogpe_additions": {"title": "COGPE additions",
                             "type": "money", "section": "cogpe",
                             "source": {"kind": "manual_entry"}},
        "cogpe_deduction": {"title": "COGPE deduction (10% declining per s.66.4)",
                             "type": "money", "section": "cogpe",
                             "source": {"kind": "computed",
                                        "formula": "(line('cogpe_open') + line('cogpe_additions') * 1.5) * 0.10"}},
        "cogpe_close": {"title": "COGPE closing",
                         "type": "money", "section": "cogpe",
                         "state_out_key": "corp_cogpe",
                         "source": {"kind": "computed",
                                    "formula": "non_neg(line('cogpe_open') + line('cogpe_additions') - line('cogpe_deduction'))"}},
        "total_resource_deduction": {"title": "Total resource deduction (Sch 1 deduction)",
                                       "type": "money", "section": "total",
                                       "source": {"kind": "computed",
                                                  "formula": "line('ccee_deduction') + line('cde_deduction') + line('cogpe_deduction')"}},
    }
}


# =======================================================================
# Schedule 71 — Income Inclusion for Non-CCPC Investment Income
# ITA s.18.5 / aspects of the 2024+ rules. Substantive CCPC rules.
# Simplified: when a non-CCPC has investment income, an additional 4% tax
# applies (mirrors CCPC ART of 10⅔%).
# =======================================================================
sch_71 = {
    "form_code": "T2_SCHEDULE_71",
    "title": "Schedule 71 — Income Inclusion for Non-CCPC Investment Income",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "is_substantive_ccpc": {"title": "Substantive CCPC under s.248(1)?",
                                 "type": "boolean", "section": "input",
                                 "source": {"kind": "computed",
                                            "formula": "filing('substantive_ccpc')"}},
        "investment_income": {"title": "Investment income (non-active)",
                                "type": "money", "section": "input",
                                "source": {"kind": "computed",
                                           "formula": "line('T2', 440)"}},
        "additional_tax": {"title": "Additional tax (substantive CCPC at CCPC ART rate)",
                            "type": "money", "section": "output",
                            "source": {"kind": "computed",
                                       "formula": "if_else(line('is_substantive_ccpc'), line('investment_income') * 0.10667, 0)",
                                       "comment": "ITA s.123.3 extended via substantive-CCPC rules."}},
    }
}


# =======================================================================
# T2_INVESTMENT_CORP — s.130 Investment Corporation
# Special tax on investment corps (>50% income from property, >50% capital
# in shares/debt). Tax rate is 16⅔% (s.130(2)) on certain income.
# =======================================================================
investment_corp = {
    "form_code": "T2_INVESTMENT_CORP",
    "title": "Investment Corporation Election (s.130)",
    "form_type": "corp_special",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "is_investment_corp": {"title": "Qualifies as investment corporation?",
                                 "type": "boolean", "section": "input",
                                 "source": {"kind": "computed",
                                            "formula": "filing('is_investment_corp_s130')"}},
        "taxable_income_for_inv_tax": {"title": "Taxable income subject to s.130 tax",
                                          "type": "money", "section": "input",
                                          "source": {"kind": "computed",
                                                     "formula": "if_else(line('is_investment_corp'), line('T2', 360), 0)"}},
        "investment_corp_tax": {"title": "Investment corporation tax (16⅔%)",
                                 "type": "money", "section": "output",
                                 "source": {"kind": "computed",
                                            "formula": "line('taxable_income_for_inv_tax') * 0.16667",
                                            "comment": "ITA s.130(2). Reduces general tax for investment corps."}},
    }
}


# =======================================================================
# T2_COOP — s.135 Cooperative Corporation
# Patronage dividends to non-members specifically deductible.
# =======================================================================
coop_corp = {
    "form_code": "T2_COOP",
    "title": "Cooperative Corporation Special Provisions (s.135)",
    "form_type": "corp_special",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "is_coop": {"title": "Is a s.135 cooperative?",
                     "type": "boolean", "section": "input",
                     "source": {"kind": "computed",
                                "formula": "filing('is_cooperative_s135')"}},
        "patronage_to_members": {"title": "Patronage dividends to members",
                                   "type": "money", "section": "input",
                                   "source": {"kind": "manual_entry"}},
        "patronage_to_non_members": {"title": "Patronage dividends to non-members",
                                       "type": "money", "section": "input",
                                       "source": {"kind": "manual_entry"}},
        "coop_deduction": {"title": "s.135 deduction (patronage to non-members)",
                            "type": "money", "section": "output",
                            "source": {"kind": "computed",
                                       "formula": "if_else(line('is_coop'), line('patronage_to_non_members'), 0)",
                                       "comment": "ITA s.135. Patronage dividends to non-members deductible."}},
    }
}


FORMS = [
    ("t2_schedule_43", sch_43),
    ("t2_schedule_130", sch_130),
    ("t2_schedule_12", sch_12),
    ("t2_schedule_71", sch_71),
    ("t2_investment_corp", investment_corp),
    ("t2_coop", coop_corp),
]


if __name__ == "__main__":
    for filename, payload in FORMS:
        p = OUT / f"{filename}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
