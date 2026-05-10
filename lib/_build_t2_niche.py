"""Build niche T2 corporate schedules.

Schedules:
  T2_SCHEDULE_11   — Transactions with shareholders / officers (audit-relevant)
  T2_SCHEDULE_13   — Continuity of reserves
  T2_SCHEDULE_17   — Credit unions deductions
  T2_SCHEDULE_38   — Part VI tax on capital (financial institutions)
  T2_SCHEDULE_42   — Calculation of unused Part I tax credit
  T2_SCHEDULE_88   — Internet business activities (info)
  T2_SCHEDULE_91   — Designated investments (info)

These are mostly info / audit-trail schedules but build them for completeness.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


# =======================================================================
# Schedule 11 — Shareholder transactions (info)
# =======================================================================
sch_11 = {
    "form_code": "T2_SCHEDULE_11",
    "title": "Schedule 11 — Transactions with Shareholders, Officers, Employees",
    "form_type": "corp_schedule",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "loans_to_shareholders": {"title": "Loans to shareholders (s.15(2))",
                                   "type": "money", "section": "loans",
                                   "source": {"kind": "manual_entry",
                                              "comment": "Outstanding shareholder loans not repaid within 1 year — taxable to shareholder under s.15(2)."}},
        "loans_to_officers": {"title": "Loans to officers/employees",
                               "type": "money", "section": "loans",
                               "source": {"kind": "manual_entry"}},
        "interest_imputed_low_rate": {"title": "Imputed interest on low/zero-rate loans (s.80.4)",
                                       "type": "money", "section": "loans",
                                       "source": {"kind": "computed",
                                                  "formula": "(line('loans_to_shareholders') + line('loans_to_officers')) * filing('imputed_interest_rate')",
                                                  "comment": "If loan rate < prescribed rate, the difference is taxable benefit under s.80.4."}},
        "shareholder_appropriations": {"title": "Other shareholder appropriations",
                                        "type": "money", "section": "appropriations",
                                        "source": {"kind": "manual_entry"}},
    }
}


# =======================================================================
# Schedule 13 — Continuity of Reserves
# =======================================================================
sch_13 = {
    "form_code": "T2_SCHEDULE_13",
    "title": "Schedule 13 — Continuity of Reserves",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # Capital gains reserve (s.40(1)(a)(iii))
        "capital_gain_reserve_open": {"title": "Capital gain reserve opening",
                                       "type": "money", "section": "cg_reserve",
                                       "source": {"kind": "computed",
                                                  "formula": "state('corp_capital_gain_reserve')"}},
        "capital_gain_reserve_addition": {"title": "Capital gain reserve added this year",
                                            "type": "money", "section": "cg_reserve",
                                            "source": {"kind": "manual_entry"}},
        "capital_gain_reserve_used": {"title": "Reserve used (income inclusion)",
                                       "type": "money", "section": "cg_reserve",
                                       "source": {"kind": "manual_entry"}},
        "capital_gain_reserve_close": {"title": "Capital gain reserve closing",
                                        "type": "money", "section": "cg_reserve",
                                        "state_out_key": "corp_capital_gain_reserve",
                                        "source": {"kind": "computed",
                                                   "formula": "non_neg(line('capital_gain_reserve_open') + line('capital_gain_reserve_addition') - line('capital_gain_reserve_used'))"}},
        # Doubtful accounts reserve (s.20(1)(l))
        "doubtful_accounts_open": {"title": "Doubtful accounts reserve opening",
                                    "type": "money", "section": "doubtful",
                                    "source": {"kind": "computed",
                                               "formula": "state('corp_doubtful_accounts_reserve')"}},
        "doubtful_accounts_addition": {"title": "Doubtful accounts addition",
                                        "type": "money", "section": "doubtful",
                                        "source": {"kind": "manual_entry"}},
        "doubtful_accounts_close": {"title": "Doubtful accounts closing",
                                     "type": "money", "section": "doubtful",
                                     "state_out_key": "corp_doubtful_accounts_reserve",
                                     "source": {"kind": "computed",
                                                "formula": "non_neg(line('doubtful_accounts_open') + line('doubtful_accounts_addition'))"}},
        # Warranty reserve
        "warranty_reserve_open": {"title": "Warranty reserve opening",
                                   "type": "money", "section": "warranty",
                                   "source": {"kind": "computed",
                                              "formula": "state('corp_warranty_reserve')"}},
        "warranty_reserve_close": {"title": "Warranty reserve closing",
                                    "type": "money", "section": "warranty",
                                    "state_out_key": "corp_warranty_reserve",
                                    "source": {"kind": "computed",
                                               "formula": "filing('corp_warranty_reserve_close')"}},
    }
}


# =======================================================================
# Schedule 17 — Credit Unions Deductions
# Special deductions under s.137 for credit unions
# =======================================================================
sch_17 = {
    "form_code": "T2_SCHEDULE_17",
    "title": "Schedule 17 — Credit Unions Deductions",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "is_credit_union": {"title": "Is a credit union?",
                             "type": "boolean", "section": "input",
                             "source": {"kind": "computed",
                                        "formula": "filing('is_credit_union')"}},
        "patronage_dividends_paid": {"title": "Patronage dividends paid to members",
                                       "type": "money", "section": "input",
                                       "source": {"kind": "manual_entry"}},
        "credit_union_deduction": {"title": "Credit union deduction (s.137)",
                                    "type": "money", "section": "output",
                                    "source": {"kind": "computed",
                                               "formula": "if_else(line('is_credit_union'), line('patronage_dividends_paid'), 0)",
                                               "comment": "Patronage dividends fully deductible per s.137."}},
    }
}


# =======================================================================
# Schedule 38 — Part VI Tax on Capital (financial institutions)
# Banks, life insurers, savings/loan corps with capital > $1B
# =======================================================================
sch_38 = {
    "form_code": "T2_SCHEDULE_38",
    "title": "Schedule 38 — Part VI Tax on Capital of Financial Institutions",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["725"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "is_financial_institution": {"title": "Is a financial institution under s.190?",
                                       "type": "boolean", "section": "input",
                                       "source": {"kind": "computed",
                                                  "formula": "filing('is_financial_institution')"}},
        "taxable_capital_employed_canada": {"title": "Taxable capital employed in Canada",
                                              "type": "money", "section": "input",
                                              "source": {"kind": "manual_entry"}},
        "capital_deduction": {"title": "Capital deduction (typically $1B)",
                               "type": "money", "section": "calc",
                               "source": {"kind": "computed",
                                          "formula": "1000000000",
                                          "comment": "$1B capital deduction per s.190.15."}},
        "part_vi_tax": {"title": "Part VI tax (1.25% × excess capital)",
                         "type": "money", "section": "output",
                         "source": {"kind": "computed",
                                    "formula": "if_else(line('is_financial_institution'), non_neg(line('taxable_capital_employed_canada') - line('capital_deduction')) * 0.0125, 0)",
                                    "comment": "ITA s.190.1(1). 1.25% on capital > $1B for FIs."}},
    }
}


# =======================================================================
# Schedule 42 — Calculation of Unused Part I Tax Credit
# Carryforward of unused investment tax credit, foreign tax credit, etc.
# =======================================================================
sch_42 = {
    "form_code": "T2_SCHEDULE_42",
    "title": "Schedule 42 — Calculation of Unused Part I Tax Credit",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "itc_unused_cf_open": {"title": "ITC carryforward opening",
                                "type": "money", "section": "itc",
                                "source": {"kind": "computed",
                                           "formula": "state('corp_itc_cf')"}},
        "itc_used_this_year": {"title": "ITC used this year",
                                "type": "money", "section": "itc",
                                "source": {"kind": "computed",
                                           "formula": "line('T2_SCHEDULE_31', 'itc_claimed_current_year')"}},
        "itc_cf_close": {"title": "ITC CF closing",
                          "type": "money", "section": "itc",
                          "source": {"kind": "computed",
                                     "formula": "line('T2_SCHEDULE_31', 'close_corp_itc_cf')"}},
        "ftc_business_excess_cf": {"title": "Business FTC excess CF (10-year)",
                                    "type": "money", "section": "ftc",
                                    "source": {"kind": "computed",
                                               "formula": "line('T2_SCHEDULE_21', 'total_business_excess_cf')"}},
    }
}


# =======================================================================
# Schedule 88 — Internet Business Activities (info)
# Required for any corp earning > 0 from internet businesses since 2014
# =======================================================================
sch_88 = {
    "form_code": "T2_SCHEDULE_88",
    "title": "Schedule 88 — Internet Business Activities",
    "form_type": "corp_schedule",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "has_internet_business": {"title": "Earned income from internet business?",
                                    "type": "boolean", "section": "info",
                                    "source": {"kind": "computed",
                                               "formula": "filing('has_internet_business')"}},
        "internet_revenue_pct": {"title": "% of gross revenue from internet",
                                   "type": "pct", "section": "info",
                                   "source": {"kind": "computed",
                                              "formula": "filing('internet_revenue_pct')"}},
        "websites_disclosed": {"title": "Websites disclosed (count)",
                                 "type": "int", "section": "info",
                                 "source": {"kind": "computed",
                                            "formula": "filing('websites_disclosed')"}},
    }
}


# =======================================================================
# Schedule 91 — Designated Investments (info)
# =======================================================================
sch_91 = {
    "form_code": "T2_SCHEDULE_91",
    "title": "Schedule 91 — Designated Investments",
    "form_type": "corp_schedule",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "designated_property_amount": {"title": "Designated property at year-end",
                                        "type": "money", "section": "info",
                                        "source": {"kind": "manual_entry"}},
    }
}


SCHEDULES = [
    ("t2_schedule_11", sch_11),
    ("t2_schedule_13", sch_13),
    ("t2_schedule_17", sch_17),
    ("t2_schedule_38", sch_38),
    ("t2_schedule_42", sch_42),
    ("t2_schedule_88", sch_88),
    ("t2_schedule_91", sch_91),
]


if __name__ == "__main__":
    for filename, payload in SCHEDULES:
        p = OUT / f"{filename}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
