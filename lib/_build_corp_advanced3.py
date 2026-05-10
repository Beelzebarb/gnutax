"""Advanced corporate forms — pass 3 (deeper niches).

Forms built:
  T2_SCHEDULE_19   — Non-resident shareholder information (info-only)
  T2_SCHEDULE_25   — Foreign affiliate investments inventory
  T2_SCHEDULE_28   — Election not to be a CCPC (s.89(11))
  T2_SCHEDULE_32   — Detailed SR&ED expenditures with PMD labour gross-up
  T2_SCHEDULE_35   — Detailed taxable capital (financial institutions)
  T2_SCHEDULE_73   — Income inclusion for life insurance corporations
  T2_SCHEDULE_74   — Foreign branch income inclusion (for non-resident corps)
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


# =======================================================================
# Schedule 19 — Non-resident shareholder information
# Info schedule — disclosure of shareholders > 25% holding non-residents
# =======================================================================
sch_19 = {
    "form_code": "T2_SCHEDULE_19",
    "title": "Schedule 19 — Non-Resident Shareholder Information",
    "form_type": "corp_schedule",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "non_resident_shareholders_count": {"title": "Number of non-resident shareholders >25%",
                                              "type": "int", "section": "info",
                                              "source": {"kind": "computed",
                                                         "formula": "filing('non_resident_shareholders_count')"}},
        "non_resident_ownership_pct": {"title": "Total ownership pct held by non-residents",
                                         "type": "pct", "section": "info",
                                         "source": {"kind": "computed",
                                                    "formula": "filing('non_resident_ownership_pct')"}},
        "specified_non_resident_flag": {"title": "Has 'specified non-resident' shareholder?",
                                          "type": "boolean", "section": "info",
                                          "source": {"kind": "computed",
                                                     "formula": "if_else(line('non_resident_ownership_pct') >= 0.25, 1, 0)",
                                                     "comment": "Triggers thin-cap rules (Sch 43) per s.18(5)."}},
    }
}


# =======================================================================
# Schedule 25 — Foreign affiliate investments inventory
# Lists each foreign affiliate, ownership %, dividend received from each
# =======================================================================
sch_25 = {
    "form_code": "T2_SCHEDULE_25",
    "title": "Schedule 25 — Foreign Affiliate Investments",
    "form_type": "corp_schedule",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "fa_count": {"title": "Number of foreign affiliates (FA)",
                      "type": "int", "section": "info",
                      "source": {"kind": "computed",
                                 "formula": "filing('foreign_affiliates_count')"}},
        "controlled_fa_count": {"title": "Number of controlled foreign affiliates (CFA)",
                                 "type": "int", "section": "info",
                                 "source": {"kind": "computed",
                                            "formula": "filing('controlled_foreign_affiliates_count')"}},
        "total_acb_fa_shares": {"title": "Total ACB of foreign affiliate shares",
                                 "type": "money", "section": "balances",
                                 "source": {"kind": "manual_entry"}},
        "total_dividends_received_fa": {"title": "Total dividends received from FAs (s.113 sources)",
                                          "type": "money", "section": "income",
                                          "source": {"kind": "computed",
                                                     "formula": (
                                                         "line('T2_SURPLUS', 'dividend_from_exempt_surplus') + "
                                                         "line('T2_SURPLUS', 'dividend_from_taxable_surplus') + "
                                                         "line('T2_SURPLUS', 'dividend_from_hybrid_surplus') + "
                                                         "line('T2_SURPLUS', 'dividend_from_pre_acquisition_surplus')"
                                                     )}},
        "fapi_inclusion": {"title": "FAPI inclusion (Foreign Accrual Property Income)",
                            "type": "money", "section": "income",
                            "source": {"kind": "computed",
                                       "formula": "filing('fapi_inclusion_amount')",
                                       "comment": "ITA s.91(1). FAPI of CFAs included in income whether or not distributed."}},
    }
}


# =======================================================================
# Schedule 28 — Election Not to Be a CCPC (s.89(11))
# When a CCPC elects NOT to be a CCPC for tax-purposes, it loses SBD,
# but escapes RDTOH/Part IV regime. Often used to convert tracking pools.
# =======================================================================
sch_28 = {
    "form_code": "T2_SCHEDULE_28",
    "title": "Schedule 28 — Election Not to Be a CCPC",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "election_made": {"title": "Election made under s.89(11) not to be CCPC?",
                            "type": "boolean", "section": "input",
                            "source": {"kind": "computed",
                                       "formula": "filing('election_not_ccpc_s89_11')"}},
        "effective_corporation_type": {"title": "Effective corporation type after election",
                                         "type": "string", "section": "calc",
                                         "source": {"kind": "computed",
                                                    "formula": "if_else(line('election_made'), 'NON_CCPC_ELECTED', filing('corporation_type'))"}},
        "lost_sbd_amount": {"title": "SBD lost due to election",
                             "type": "money", "section": "calc",
                             "source": {"kind": "computed",
                                        "formula": "if_else(line('election_made'), line('T2_SCHEDULE_7', 'active_business_income_canada') * 0.19, 0)",
                                        "comment": "ITA s.125(1) cannot be claimed by elected non-CCPC."}},
        "election_irrevocable": {"title": "Election irrevocable for current and future years",
                                   "type": "boolean", "section": "info",
                                   "source": {"kind": "computed",
                                              "formula": "line('election_made')"}},
    }
}


# =======================================================================
# Schedule 32 — Detailed SR&ED Expenditures
# ITA s.37(1) qualifying expenditures + s.37(1.4) PMD labour gross-up:
#   - PMD: Prescribed Method to Determine = (65%) × salary, replacing capital
#     proxy for SR&ED qualifying calculation purposes
# =======================================================================
sch_32 = {
    "form_code": "T2_SCHEDULE_32",
    "title": "Schedule 32 — Detailed SR&ED Expenditures",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # Section A — Direct expenditures
        "salary_sr_ed": {"title": "Section A — Salary and wages directly engaged in SR&ED",
                          "type": "money", "section": "section_a",
                          "source": {"kind": "manual_entry"}},
        "materials_sr_ed": {"title": "Section A — Cost of materials consumed/transformed",
                             "type": "money", "section": "section_a",
                             "source": {"kind": "manual_entry"}},
        "third_party_payments": {"title": "Section A — Third-party SR&ED payments",
                                   "type": "money", "section": "section_a",
                                   "source": {"kind": "manual_entry"}},
        "lease_costs": {"title": "Section A — Lease costs of SR&ED equipment",
                         "type": "money", "section": "section_a",
                         "source": {"kind": "manual_entry"}},
        # Section B — Capital
        "capital_sr_ed_legacy": {"title": "Section B — Capital expenditures (pre-2014, legacy)",
                                   "type": "money", "section": "section_b",
                                   "source": {"kind": "manual_entry",
                                              "comment": "Capital SR&ED no longer qualifying post-2014."}},
        # Section C — PMD labour gross-up (s.37(1.4))
        "pmd_labour_gross_up": {"title": "Section C — PMD labour gross-up (65% × salary, s.37(1.4))",
                                  "type": "money", "section": "section_c",
                                  "source": {"kind": "computed",
                                             "formula": "line('salary_sr_ed') * 0.65",
                                             "comment": "Prescribed Method of Determining: replaces specific capital tracking with 65% of salary."}},
        # Total qualifying SR&ED expenditures (feeds Sch 31)
        "total_qualifying_expenditures": {"title": "Total qualifying SR&ED expenditures (feeds Sch 31)",
                                            "type": "money", "section": "totals",
                                            "source": {"kind": "computed",
                                                       "formula": (
                                                           "line('salary_sr_ed') + line('materials_sr_ed') + "
                                                           "line('third_party_payments') + line('lease_costs') + "
                                                           "line('pmd_labour_gross_up')"
                                                       ),
                                                       "comment": "ITA s.37(1) qualifying SR&ED. Feeds Sch 31 ITC calc + provincial SR&ED."}},
    }
}


# =======================================================================
# Schedule 35 — Detailed Taxable Capital (Financial Institutions)
# More detailed than Sch 38 — captures asset categories per s.181.3
# =======================================================================
sch_35 = {
    "form_code": "T2_SCHEDULE_35",
    "title": "Schedule 35 — Taxable Capital Detail (Financial Institutions)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "long_term_debt": {"title": "Long-term debt",
                            "type": "money", "section": "capital_components",
                            "source": {"kind": "manual_entry"}},
        "capital_stock": {"title": "Capital stock (paid-up + premium)",
                           "type": "money", "section": "capital_components",
                           "source": {"kind": "manual_entry"}},
        "retained_earnings": {"title": "Retained earnings",
                                "type": "money", "section": "capital_components",
                                "source": {"kind": "manual_entry"}},
        "contributed_surplus": {"title": "Contributed surplus",
                                  "type": "money", "section": "capital_components",
                                  "source": {"kind": "manual_entry"}},
        "reserves_for_capital": {"title": "Other reserves for capital purposes",
                                   "type": "money", "section": "capital_components",
                                   "source": {"kind": "manual_entry"}},
        "investment_allowance": {"title": "Investment allowance (deductions per s.181.3(3))",
                                   "type": "money", "section": "deductions",
                                   "source": {"kind": "manual_entry"}},
        "taxable_capital_employed_canada": {"title": "Taxable capital employed in Canada (FI)",
                                              "type": "money", "section": "output",
                                              "source": {"kind": "computed",
                                                         "formula": (
                                                             "line('long_term_debt') + line('capital_stock') + "
                                                             "line('retained_earnings') + line('contributed_surplus') + "
                                                             "line('reserves_for_capital') - line('investment_allowance')"
                                                         ),
                                                         "comment": "Per s.181.3. Feeds Sch 38 Part VI tax calc."}},
    }
}


# =======================================================================
# Schedule 73 — Life Insurance Corporations Income Inclusion
# ITA s.138 — special rules for life insurance corp tax base
# =======================================================================
sch_73 = {
    "form_code": "T2_SCHEDULE_73",
    "title": "Schedule 73 — Life Insurance Corporations",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "is_life_insurer": {"title": "Is a life insurance corporation?",
                              "type": "boolean", "section": "input",
                              "source": {"kind": "computed",
                                         "formula": "filing('is_life_insurer')"}},
        "policyholder_premiums": {"title": "Net premium income from policyholders",
                                    "type": "money", "section": "input",
                                    "source": {"kind": "manual_entry"}},
        "investment_income_segregated": {"title": "Investment income from segregated funds (excluded)",
                                           "type": "money", "section": "input",
                                           "source": {"kind": "manual_entry"}},
        "investment_income_general": {"title": "Investment income from general fund (taxable)",
                                        "type": "money", "section": "input",
                                        "source": {"kind": "manual_entry"}},
        "claim_reserves": {"title": "Claim reserves deductible (s.138(3))",
                            "type": "money", "section": "deductions",
                            "source": {"kind": "manual_entry"}},
        "policy_dividends": {"title": "Policy dividends paid (deductible)",
                              "type": "money", "section": "deductions",
                              "source": {"kind": "manual_entry"}},
        "life_insurer_taxable_income": {"title": "Life insurer taxable income (s.138 method)",
                                          "type": "money", "section": "output",
                                          "source": {"kind": "computed",
                                                     "formula": (
                                                         "if_else(line('is_life_insurer'), "
                                                         "line('policyholder_premiums') + line('investment_income_general') - "
                                                         "line('claim_reserves') - line('policy_dividends'), 0)"
                                                     )}},
    }
}


# =======================================================================
# Schedule 74 — Foreign Branch Income Inclusion
# For non-resident corps with a branch in Canada, branch income is taxed
# under Part I + branch tax under Part XIV.
# =======================================================================
sch_74 = {
    "form_code": "T2_SCHEDULE_74",
    "title": "Schedule 74 — Foreign Branch Income",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "is_non_resident_corp": {"title": "Non-resident corp with Canadian branch?",
                                   "type": "boolean", "section": "input",
                                   "source": {"kind": "computed",
                                              "formula": "filing('is_non_resident_corp')"}},
        "branch_revenue": {"title": "Canadian branch gross revenue",
                            "type": "money", "section": "input",
                            "source": {"kind": "manual_entry"}},
        "branch_expenses": {"title": "Canadian branch expenses",
                              "type": "money", "section": "input",
                              "source": {"kind": "manual_entry"}},
        "branch_net_income": {"title": "Canadian branch net income (taxable Part I)",
                                "type": "money", "section": "calc",
                                "source": {"kind": "computed",
                                           "formula": "non_neg(line('branch_revenue') - line('branch_expenses'))"}},
        "branch_repatriation_to_parent": {"title": "Amount repatriated to head office",
                                            "type": "money", "section": "input",
                                            "source": {"kind": "manual_entry",
                                                       "comment": "Subject to 25% branch tax (or treaty rate) under Part XIV."}},
        "treaty_branch_tax_rate": {"title": "Treaty branch tax rate (5-15%) or default 25%",
                                     "type": "pct", "section": "calc",
                                     "source": {"kind": "computed",
                                                "formula": "filing('branch_tax_rate_treaty')",
                                                "comment": "Default 25% per s.219; reduced under most treaties (US 5%, others 5-15%)."}},
        "branch_tax_payable": {"title": "Branch tax payable (Part XIV) — feeds T2.728",
                                "type": "money", "section": "output",
                                "source": {"kind": "computed",
                                           "formula": "if_else(line('is_non_resident_corp'), line('branch_repatriation_to_parent') * line('treaty_branch_tax_rate'), 0)",
                                           "feeds_t2_line": "728"}},
    }
}


SCHEDULES = [
    ("t2_schedule_19", sch_19),
    ("t2_schedule_25", sch_25),
    ("t2_schedule_28", sch_28),
    ("t2_schedule_32", sch_32),
    ("t2_schedule_35", sch_35),
    ("t2_schedule_73", sch_73),
    ("t2_schedule_74", sch_74),
]


if __name__ == "__main__":
    for filename, payload in SCHEDULES:
        p = OUT / f"{filename}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
