"""Build the full corporate-schedule corpus for T2 (T2_SCHEDULE_*).

Naming: form_code prefixed with T2_ to prevent collision with T1 personal
schedules of the same number (Schedule_2/3/5/6/7/8/9 all exist on both).

Schedules built:
  T2_SCHEDULE_1   — Net income reconciliation (accounting → tax)
  T2_SCHEDULE_2   — Charitable donations and gifts (corp version)
  T2_SCHEDULE_3   — Dividends received + Part IV tax
  T2_SCHEDULE_4   — Loss continuity and application
  T2_SCHEDULE_5   — Tax calculation supplementary (provincial alloc)
  T2_SCHEDULE_6   — Capital gains and losses
  T2_SCHEDULE_7   — Aggregate Investment Income (AAII) + ABI calc
  T2_SCHEDULE_8   — Capital Cost Allowance (CCA)
  T2_SCHEDULE_9   — Related and associated corporations
  T2_SCHEDULE_14  — M&P profits deduction calc
  T2_SCHEDULE_23  — Associated corps SBD allocation
  T2_SCHEDULE_31  — Investment Tax Credit
  T2_SCHEDULE_33  — Taxable capital employed in Canada (large CCPC)
  T2_SCHEDULE_50  — Shareholder information (info-only)
  T2_SCHEDULE_53  — General Rate Income Pool (GRIP)
  T2_SCHEDULE_54  — Low Rate Income Pool (LRIP)
  T2_SCHEDULE_55  — Part III.1 excessive eligible dividend designation
  T2_SCHEDULE_89  — Refundable Dividend Tax on Hand (RDTOH)
  T2_SCHEDULE_100 — Balance sheet info (GIFI)
  T2_SCHEDULE_125 — Income statement info (GIFI)
  T2_SCHEDULE_141 — Notes checklist (GIFI)
  T2054           — Capital Dividend Account election

Every formula uses canonical DSL syntax. NO pseudo-code.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


sch_1 = {
    "form_code": "T2_SCHEDULE_1",
    "title": "Schedule 1 — Net income (loss) for income tax purposes",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["199", "299"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "addback_amortization_depreciation": {"title": "Amortization / depreciation per books",
                                              "type": "money", "section": "additions",
                                              "source": {"kind": "manual_entry"}},
        "addback_50pct_meals_entertainment": {"title": "Non-deductible 50% of meals/entertainment",
                                              "type": "money", "section": "additions",
                                              "source": {"kind": "computed",
                                                         "formula": "filing('meals_entertainment_total') * 0.5"}},
        "addback_capital_items_expensed": {"title": "Capital items expensed (added back)",
                                           "type": "money", "section": "additions",
                                           "source": {"kind": "manual_entry"}},
        "addback_provision_for_taxes": {"title": "Provision for income taxes (per books)",
                                        "type": "money", "section": "additions",
                                        "source": {"kind": "manual_entry"}},
        "addback_charitable_donations": {"title": "Charitable donations expensed (added back; deducted via Sch 2)",
                                         "type": "money", "section": "additions",
                                         "source": {"kind": "computed",
                                                    "formula": "filing('charitable_donations_per_books')"}},
        "addback_other": {"title": "Other tax additions",
                          "type": "money", "section": "additions",
                          "source": {"kind": "manual_entry"}},
        "total_additions": {"title": "Total additions (T2 line 199)",
                            "type": "money", "section": "additions_total",
                            "source": {"kind": "computed",
                                       "formula": (
                                           "line('addback_amortization_depreciation') + "
                                           "line('addback_50pct_meals_entertainment') + "
                                           "line('addback_capital_items_expensed') + "
                                           "line('addback_provision_for_taxes') + "
                                           "line('addback_charitable_donations') + "
                                           "line('addback_other')"
                                       ),
                                       "feeds_t2_line": "199"}},
        "deduct_cca": {"title": "CCA from Sch 8",
                       "type": "money", "section": "deductions",
                       "source": {"kind": "computed",
                                  "formula": "line('T2_SCHEDULE_8', 'total_cca_claimed')"}},
        "deduct_other": {"title": "Other tax deductions",
                         "type": "money", "section": "deductions",
                         "source": {"kind": "manual_entry"}},
        "total_deductions": {"title": "Total deductions (T2 line 299)",
                             "type": "money", "section": "deductions_total",
                             "source": {"kind": "computed",
                                        "formula": "line('deduct_cca') + line('deduct_other')",
                                        "feeds_t2_line": "299"}},
    }
}


sch_2 = {
    "form_code": "T2_SCHEDULE_2",
    "title": "Schedule 2 — Charitable Donations and Gifts (corporate)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["311"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "donations_current_year": {"title": "Donations made this year",
                                   "type": "money", "section": "input",
                                   "source": {"kind": "computed",
                                              "formula": "filing('charitable_donations_per_books')"}},
        "donations_carryforward": {"title": "Unused donations CF (5-yr expiry)",
                                   "type": "money", "section": "input",
                                   "source": {"kind": "computed",
                                              "formula": "state('corp_donations_cf')"}},
        "donations_available": {"title": "Total donations available",
                                "type": "money", "section": "calc",
                                "source": {"kind": "computed",
                                           "formula": "line('donations_current_year') + line('donations_carryforward')"}},
        "75pct_net_income_cap": {"title": "75% of net income cap",
                                 "type": "money", "section": "calc",
                                 "source": {"kind": "computed",
                                            "formula": "non_neg(line('T2', 300)) * 0.75",
                                            "comment": "ITA s.110.1(1)(a)."}},
        "total_donations_claimed": {"title": "Donations claimed (T2 line 311)",
                                    "type": "money", "section": "output",
                                    "source": {"kind": "computed",
                                               "formula": "min(line('donations_available'), line('75pct_net_income_cap'))",
                                               "feeds_t2_line": "311"}},
        "close_corp_donations_cf": {"title": "Closing donations CF",
                                    "type": "money", "section": "output",
                                    "state_out_key": "corp_donations_cf",
                                    "source": {"kind": "computed",
                                               "formula": "non_neg(line('donations_available') - line('total_donations_claimed'))"}}
    }
}


sch_3 = {
    "form_code": "T2_SCHEDULE_3",
    "title": "Schedule 3 — Dividends Received, Taxable Dividends Paid, and Part IV Tax",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["320", "712"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "div_from_connected_canadian": {"title": "Dividends from connected Cdn corps (>10%)",
                                        "type": "money", "section": "div_received",
                                        "source": {"kind": "manual_entry"}},
        "div_from_portfolio_canadian": {"title": "Dividends from portfolio Cdn corps (≤10%)",
                                        "type": "money", "section": "div_received",
                                        "source": {"kind": "manual_entry"}},
        "div_from_foreign_affiliate": {"title": "Dividends from foreign affiliates (s.113)",
                                       "type": "money", "section": "div_received",
                                       "source": {"kind": "manual_entry"}},
        "inter_corp_dividend_deduction": {"title": "Total dividend deduction (T2 line 320)",
                                          "type": "money", "section": "div_received_total",
                                          "source": {"kind": "computed",
                                                     "formula": "line('div_from_connected_canadian') + line('div_from_portfolio_canadian') + line('div_from_foreign_affiliate')",
                                                     "feeds_t2_line": "320"}},
        "part_iv_on_portfolio": {"title": "Part IV tax on portfolio dividends (38⅓%)",
                                 "type": "money", "section": "part_iv",
                                 "source": {"kind": "computed",
                                            "formula": "line('div_from_portfolio_canadian') * rates.t2_corporate.federal.part_iv_tax"}},
        "part_iv_on_connected": {"title": "Part IV tax on connected dividends (RDTOH-driven)",
                                 "type": "money", "section": "part_iv",
                                 "source": {"kind": "computed",
                                            "formula": "filing('connected_corp_dividend_refund_received')"}},
        "part_iv_tax_payable": {"title": "Total Part IV tax (T2 line 712)",
                                "type": "money", "section": "part_iv_total",
                                "source": {"kind": "computed",
                                           "formula": "line('part_iv_on_portfolio') + line('part_iv_on_connected')",
                                           "feeds_t2_line": "712"}},
    }
}


sch_4 = {
    "form_code": "T2_SCHEDULE_4",
    "title": "Schedule 4 — Continuity of Losses",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["331", "332", "333", "334", "335"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "noncap_loss_open": {"title": "Opening non-cap loss CF",
                             "type": "money", "section": "noncap_loss",
                             "source": {"kind": "computed",
                                        "formula": "state('corp_noncap_loss_cf')"}},
        "noncap_loss_claimed": {"title": "Non-cap loss claimed (T2 line 331)",
                                "type": "money", "section": "noncap_loss",
                                "source": {"kind": "computed",
                                           "formula": "min(line('noncap_loss_open'), non_neg(line('T2', 300)))",
                                           "feeds_t2_line": "331"}},
        "close_corp_noncap_loss_cf": {"title": "Closing non-cap loss CF",
                                      "type": "money", "section": "noncap_loss",
                                      "state_out_key": "corp_noncap_loss_cf",
                                      "source": {"kind": "computed",
                                                 "formula": "non_neg(line('noncap_loss_open') - line('noncap_loss_claimed'))"}},
        "capital_loss_open": {"title": "Opening net cap loss CF",
                              "type": "money", "section": "cap_loss",
                              "source": {"kind": "computed",
                                         "formula": "state('corp_capital_loss_cf')"}},
        "taxable_capital_gains_this_year": {"title": "Taxable capital gains this year",
                                            "type": "money", "section": "cap_loss",
                                            "source": {"kind": "computed",
                                                       "formula": "line('T2_SCHEDULE_6', 'taxable_capital_gains')"}},
        "capital_loss_claimed": {"title": "Cap loss claimed (T2 line 332)",
                                 "type": "money", "section": "cap_loss",
                                 "source": {"kind": "computed",
                                            "formula": "min(line('capital_loss_open'), line('taxable_capital_gains_this_year'))",
                                            "feeds_t2_line": "332"}},
        "close_corp_capital_loss_cf": {"title": "Closing cap loss CF",
                                       "type": "money", "section": "cap_loss",
                                       "state_out_key": "corp_capital_loss_cf",
                                       "source": {"kind": "computed",
                                                  "formula": "non_neg(line('capital_loss_open') - line('capital_loss_claimed'))"}},
        "restricted_farm_loss_claimed": {"title": "Restricted farm loss claimed (T2 line 333)",
                                         "type": "money", "section": "other_loss",
                                         "source": {"kind": "computed",
                                                    "formula": "min(state('corp_restricted_farm_loss_cf'), non_neg(line('T2', 300)))",
                                                    "feeds_t2_line": "333"}},
        "farm_loss_claimed": {"title": "Farm loss claimed (T2 line 334)",
                              "type": "money", "section": "other_loss",
                              "source": {"kind": "computed",
                                         "formula": "min(state('corp_farm_loss_cf'), non_neg(line('T2', 300)))",
                                         "feeds_t2_line": "334"}},
        "lp_loss_claimed": {"title": "LP loss claimed (T2 line 335)",
                            "type": "money", "section": "other_loss",
                            "source": {"kind": "computed",
                                       "formula": "min(state('corp_lp_loss_cf'), non_neg(line('T2', 300)))",
                                       "feeds_t2_line": "335"}},
    }
}


sch_5 = {
    "form_code": "T2_SCHEDULE_5",
    "title": "Schedule 5 — Tax Calculation Supplementary (provincial allocation)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["390"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "revenue_total": {"title": "Total gross revenue",
                          "type": "money", "section": "input",
                          "source": {"kind": "manual_entry"}},
        "wages_total": {"title": "Total wages and salaries",
                        "type": "money", "section": "input",
                        "source": {"kind": "manual_entry"}},
        "revenue_at_pe_in_filing_prov": {"title": "Revenue at PE in primary province",
                                          "type": "money", "section": "input",
                                          "source": {"kind": "manual_entry"}},
        "wages_at_pe_in_filing_prov": {"title": "Wages at PE in primary province",
                                       "type": "money", "section": "input",
                                       "source": {"kind": "manual_entry"}},
        "allocation_ratio": {"title": "Allocation ratio for primary province",
                             "type": "pct", "section": "calc",
                             "source": {"kind": "computed",
                                        "formula": (
                                            "if_else(filing('single_pe'), 1.0, "
                                            "(line('revenue_at_pe_in_filing_prov') / max(1, line('revenue_total')) + "
                                            "line('wages_at_pe_in_filing_prov') / max(1, line('wages_total'))) * 0.5)"
                                        ),
                                        "comment": "Reg 402: 50% revenue ratio + 50% wages ratio. If single PE, 100%."}},
        "390": {"title": "Income allocated to primary province (T2 line 390)",
                "type": "money", "section": "output",
                "source": {"kind": "computed",
                           "formula": "line('T2', 360) * line('allocation_ratio')",
                           "feeds_t2_line": "390"}},
    }
}


sch_6 = {
    "form_code": "T2_SCHEDULE_6",
    "title": "Schedule 6 — Capital Gains / Losses (corporate)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "proceeds_disposition": {"title": "Total proceeds of disposition",
                                 "type": "money", "section": "input",
                                 "source": {"kind": "manual_entry"}},
        "acb_total": {"title": "Total adjusted cost base (ACB)",
                      "type": "money", "section": "input",
                      "source": {"kind": "manual_entry"}},
        "expenses_of_disposition": {"title": "Outlays and expenses of disposition",
                                    "type": "money", "section": "input",
                                    "source": {"kind": "manual_entry"}},
        "net_capital_gain_loss": {"title": "Net capital gain (loss)",
                                  "type": "money", "section": "calc",
                                  "source": {"kind": "computed",
                                             "formula": "line('proceeds_disposition') - line('acb_total') - line('expenses_of_disposition')"}},
        "taxable_capital_gains": {"title": "Taxable capital gains (50% inclusion)",
                                  "type": "money", "section": "output",
                                  "source": {"kind": "computed",
                                             "formula": "non_neg(line('net_capital_gain_loss')) * rates.t2_corporate.federal.capital_gains_inclusion"}},
        "allowable_capital_loss": {"title": "Allowable capital loss",
                                   "type": "money", "section": "output",
                                   "source": {"kind": "computed",
                                              "formula": "non_neg(-line('net_capital_gain_loss')) * rates.t2_corporate.federal.capital_gains_inclusion"}},
    }
}


sch_7 = {
    "form_code": "T2_SCHEDULE_7",
    "title": "Schedule 7 — Aggregate Investment Income & Active Business Income",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["400", "440"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "aii_interest_income": {"title": "Interest income",
                                "type": "money", "section": "aaii",
                                "source": {"kind": "manual_entry"}},
        "aii_taxable_capital_gains": {"title": "Taxable capital gains (from Sch 6)",
                                      "type": "money", "section": "aaii",
                                      "source": {"kind": "computed",
                                                 "formula": "line('T2_SCHEDULE_6', 'taxable_capital_gains')"}},
        "aii_rental_net": {"title": "Net rental income",
                           "type": "money", "section": "aaii",
                           "source": {"kind": "manual_entry"}},
        "aii_royalties": {"title": "Royalties",
                          "type": "money", "section": "aaii",
                          "source": {"kind": "manual_entry"}},
        "aii_other_property_income": {"title": "Other income from property",
                                      "type": "money", "section": "aaii",
                                      "source": {"kind": "manual_entry"}},
        "aggregate_investment_income": {"title": "Aggregate investment income (T2 line 440)",
                                        "type": "money", "section": "aaii_total",
                                        "source": {"kind": "computed",
                                                   "formula": (
                                                       "line('aii_interest_income') + "
                                                       "line('aii_taxable_capital_gains') + "
                                                       "line('aii_rental_net') + "
                                                       "line('aii_royalties') + "
                                                       "line('aii_other_property_income')"
                                                   ),
                                                   "feeds_t2_line": "440"}},
        "aaii_reduction": {"title": "Business limit reduction for passive income",
                           "type": "money", "section": "aaii_total",
                           "source": {"kind": "computed",
                                      "formula": "min(500000, max(0, (line('aggregate_investment_income') - 50000) * 5))"}},
        "active_business_income_canada": {"title": "Active business income from Canada (T2 line 400)",
                                          "type": "money", "section": "abi",
                                          "source": {"kind": "computed",
                                                     "formula": "non_neg(line('T2', 300) - line('aggregate_investment_income') - filing('foreign_business_income_amount'))",
                                                     "feeds_t2_line": "400"}},
    }
}


sch_8 = {
    "form_code": "T2_SCHEDULE_8",
    "title": "Schedule 8 — Capital Cost Allowance (CCA)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["8050"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "uccc_class_8_open": {"title": "Class 8 UCC opening",
                              "type": "money", "section": "class_8",
                              "source": {"kind": "computed",
                                         "formula": "state('corp_class_8_ucc')"}},
        "additions_class_8": {"title": "Class 8 additions",
                              "type": "money", "section": "class_8",
                              "source": {"kind": "manual_entry"}},
        "dispositions_class_8": {"title": "Class 8 dispositions",
                                 "type": "money", "section": "class_8",
                                 "source": {"kind": "manual_entry"}},
        "uccc_class_8_for_cca": {"title": "Class 8 UCC for CCA (AccII 1.5x)",
                                 "type": "money", "section": "class_8",
                                 "source": {"kind": "computed",
                                            "formula": "line('uccc_class_8_open') + line('additions_class_8') * 1.5 - line('dispositions_class_8')"}},
        "cca_class_8": {"title": "Class 8 CCA (20%)",
                        "type": "money", "section": "class_8",
                        "source": {"kind": "computed",
                                   "formula": "non_neg(line('uccc_class_8_for_cca')) * 0.20"}},
        "uccc_class_8_close": {"title": "Class 8 UCC closing",
                               "type": "money", "section": "class_8",
                               "state_out_key": "corp_class_8_ucc",
                               "source": {"kind": "computed",
                                          "formula": "non_neg(line('uccc_class_8_open') + line('additions_class_8') - line('dispositions_class_8') - line('cca_class_8'))"}},
        "uccc_class_53_open": {"title": "Class 53 UCC opening (M&P)",
                               "type": "money", "section": "class_53",
                               "source": {"kind": "computed",
                                          "formula": "state('corp_class_53_ucc')"}},
        "additions_class_53": {"title": "Class 53 additions",
                               "type": "money", "section": "class_53",
                               "source": {"kind": "manual_entry"}},
        "cca_class_53": {"title": "Class 53 CCA (50% AccII)",
                         "type": "money", "section": "class_53",
                         "source": {"kind": "computed",
                                    "formula": "non_neg(line('uccc_class_53_open') + line('additions_class_53') * 1.5) * 0.50"}},
        "uccc_class_53_close": {"title": "Class 53 UCC closing",
                                "type": "money", "section": "class_53",
                                "state_out_key": "corp_class_53_ucc",
                                "source": {"kind": "computed",
                                           "formula": "non_neg(line('uccc_class_53_open') + line('additions_class_53') - line('cca_class_53'))"}},
        "total_cca_claimed": {"title": "Total CCA claimed (T2 line 8050)",
                              "type": "money", "section": "total",
                              "source": {"kind": "computed",
                                         "formula": "line('cca_class_8') + line('cca_class_53')",
                                         "feeds_t2_line": "8050"}},
    }
}


sch_9 = {
    "form_code": "T2_SCHEDULE_9",
    "title": "Schedule 9 — Related and Associated Corporations",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "is_associated_with_other_corps": {"title": "Associated with other corps?",
                                           "type": "boolean", "section": "input",
                                           "source": {"kind": "computed",
                                                      "formula": "filing('has_associated_corps')"}},
        "associated_corp_count": {"title": "Number of associated corps",
                                  "type": "int", "section": "input",
                                  "source": {"kind": "computed",
                                             "formula": "filing('associated_corp_count')"}},
    }
}


sch_14 = {
    "form_code": "T2_SCHEDULE_14",
    "title": "Schedule 14 — M&P Profits Deduction",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["616"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "mp_capital_cost": {"title": "Cost of M&P capital",
                            "type": "money", "section": "input",
                            "source": {"kind": "manual_entry"}},
        "mp_labour_cost": {"title": "Cost of M&P labour",
                           "type": "money", "section": "input",
                           "source": {"kind": "manual_entry"}},
        "total_capital_cost": {"title": "Total capital cost",
                               "type": "money", "section": "input",
                               "source": {"kind": "manual_entry"}},
        "total_labour_cost": {"title": "Total labour cost",
                              "type": "money", "section": "input",
                              "source": {"kind": "manual_entry"}},
        "mp_profits_ratio": {"title": "M&P profits ratio",
                             "type": "pct", "section": "calc",
                             "source": {"kind": "computed",
                                        "formula": (
                                            "if_else(line('total_capital_cost') + line('total_labour_cost') > 0, "
                                            "(line('mp_capital_cost') + line('mp_labour_cost')) / "
                                            "(line('total_capital_cost') + line('total_labour_cost')), 0)"
                                        )}},
        "zero_emission_mp_deduction": {"title": "Zero-emission tech mfg deduction (s.125.2, 7.5%)",
                                        "type": "money", "section": "output",
                                        "source": {"kind": "computed",
                                                   "formula": "if_else(filing('is_zero_emission_mfg'), line('T2', 555) * line('mp_profits_ratio') * 0.075, 0)",
                                                   "feeds_t2_line": "616"}},
    }
}


sch_23 = {
    "form_code": "T2_SCHEDULE_23",
    "title": "Schedule 23 — Associated Corps Business Limit Allocation",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["415"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "this_corp_allocated_pct": {"title": "Pct of business limit allocated to this corp",
                                    "type": "pct", "section": "input",
                                    "source": {"kind": "computed",
                                               "formula": "filing('sbd_allocation_pct')"}},
        "allocated_business_limit": {"title": "Allocated business limit (T2 line 415)",
                                     "type": "money", "section": "output",
                                     "source": {"kind": "computed",
                                                "formula": (
                                                    "if_else(filing('has_associated_corps'), "
                                                    "rates.t2_corporate.federal.sbd_limit * line('this_corp_allocated_pct'), "
                                                    "rates.t2_corporate.federal.sbd_limit)"
                                                ),
                                                "feeds_t2_line": "415"}},
    }
}


sch_31 = {
    "form_code": "T2_SCHEDULE_31",
    "title": "Schedule 31 — Investment Tax Credit (corporate)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["638"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "qualifying_expenditures": {"title": "Qualifying expenditures",
                                    "type": "money", "section": "input",
                                    "source": {"kind": "manual_entry"}},
        "itc_open": {"title": "Opening ITC carryforward",
                     "type": "money", "section": "input",
                     "source": {"kind": "computed",
                                "formula": "state('corp_itc_cf')"}},
        "itc_rate": {"title": "ITC rate",
                     "type": "pct", "section": "calc",
                     "source": {"kind": "computed",
                                "formula": "if_else(filing('itc_sr_ed_eligible_corp'), 0.35, 0.10)"}},
        "itc_earned": {"title": "ITC earned this year",
                       "type": "money", "section": "calc",
                       "source": {"kind": "computed",
                                  "formula": "line('qualifying_expenditures') * line('itc_rate')"}},
        "itc_claimed_current_year": {"title": "ITC claimed (T2 line 638)",
                                     "type": "money", "section": "output",
                                     "source": {"kind": "computed",
                                                "formula": "min(line('itc_earned') + line('itc_open'), line('T2', 360) * 0.5)",
                                                "feeds_t2_line": "638"}},
        "close_corp_itc_cf": {"title": "Closing ITC CF",
                              "type": "money", "section": "output",
                              "state_out_key": "corp_itc_cf",
                              "source": {"kind": "computed",
                                         "formula": "non_neg(line('itc_open') + line('itc_earned') - line('itc_claimed_current_year'))"}},
    }
}


sch_33 = {
    "form_code": "T2_SCHEDULE_33",
    "title": "Schedule 33 — Taxable Capital Employed in Canada",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["417"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "taxable_capital": {"title": "Taxable capital employed in Canada",
                            "type": "money", "section": "input",
                            "source": {"kind": "computed",
                                       "formula": "filing('taxable_capital_employed')"}},
        "large_ccpc_reduction": {"title": "SBD reduction for taxable capital >$10M (T2 line 417)",
                                 "type": "money", "section": "output",
                                 "source": {"kind": "computed",
                                            "formula": (
                                                "min(rates.t2_corporate.federal.sbd_limit, "
                                                "max(0, (line('taxable_capital') - 10000000) / 40000000) * "
                                                "rates.t2_corporate.federal.sbd_limit)"
                                            ),
                                            "feeds_t2_line": "417"}},
    }
}


sch_50 = {
    "form_code": "T2_SCHEDULE_50",
    "title": "Schedule 50 — Shareholder Information",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "shareholder_disclosure": {"title": "Top-10 shareholder disclosure (info-only)",
                                   "type": "string", "section": "info",
                                   "source": {"kind": "info_only"}},
    }
}


sch_53 = {
    "form_code": "T2_SCHEDULE_53",
    "title": "Schedule 53 — General Rate Income Pool (GRIP)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "grip_open": {"title": "Opening GRIP balance",
                      "type": "money", "section": "input",
                      "source": {"kind": "computed",
                                 "formula": "state('corp_grip')"}},
        "grip_addition_this_year": {"title": "GRIP addition this year",
                                    "type": "money", "section": "calc",
                                    "source": {"kind": "computed",
                                               "formula": "non_neg(line('T2_SCHEDULE_7', 'active_business_income_canada') - min(line('T2', 400), line('T2', 415))) * 0.72"}},
        "eligible_dividends_paid": {"title": "Eligible dividends designated this year",
                                    "type": "money", "section": "calc",
                                    "source": {"kind": "manual_entry"}},
        "grip_close": {"title": "Closing GRIP",
                       "type": "money", "section": "output",
                       "state_out_key": "corp_grip",
                       "source": {"kind": "computed",
                                  "formula": "line('grip_open') + line('grip_addition_this_year') - line('eligible_dividends_paid')"}},
        "max_eligible_dividend_payable": {"title": "Max eligible dividend payable without Part III.1 tax",
                                          "type": "money", "section": "output",
                                          "source": {"kind": "computed",
                                                     "formula": "line('grip_open') + line('grip_addition_this_year')"}},
        "excess_eligible_designation": {"title": "Excess eligible div designation",
                                        "type": "money", "section": "output",
                                        "source": {"kind": "computed",
                                                   "formula": "non_neg(line('eligible_dividends_paid') - line('max_eligible_dividend_payable'))"}},
    }
}


sch_54 = {
    "form_code": "T2_SCHEDULE_54",
    "title": "Schedule 54 — Low Rate Income Pool (LRIP)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "lrip_open": {"title": "Opening LRIP balance",
                      "type": "money", "section": "input",
                      "source": {"kind": "computed",
                                 "formula": "state('corp_lrip')"}},
        "lrip_additions": {"title": "LRIP additions",
                           "type": "money", "section": "calc",
                           "source": {"kind": "manual_entry"}},
        "non_eligible_dividends_paid": {"title": "Non-eligible dividends paid",
                                        "type": "money", "section": "calc",
                                        "source": {"kind": "manual_entry"}},
        "lrip_close": {"title": "Closing LRIP",
                       "type": "money", "section": "output",
                       "state_out_key": "corp_lrip",
                       "source": {"kind": "computed",
                                  "formula": "non_neg(line('lrip_open') + line('lrip_additions') - line('non_eligible_dividends_paid'))"}},
    }
}


sch_55 = {
    "form_code": "T2_SCHEDULE_55",
    "title": "Schedule 55 — Part III.1 Tax",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["710"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "excessive_designation": {"title": "Excessive eligible div designation",
                                  "type": "money", "section": "input",
                                  "source": {"kind": "computed",
                                             "formula": "line('T2_SCHEDULE_53', 'excess_eligible_designation')"}},
        "rate": {"title": "Tax rate",
                 "type": "pct", "section": "calc",
                 "source": {"kind": "computed",
                            "formula": "if_else(filing('part_iii_1_election'), 0.30, 0.20)"}},
        "part_iii_1_tax": {"title": "Part III.1 tax (T2 line 710)",
                           "type": "money", "section": "output",
                           "source": {"kind": "computed",
                                      "formula": "line('excessive_designation') * line('rate')",
                                      "feeds_t2_line": "710"}},
    }
}


sch_89 = {
    "form_code": "T2_SCHEDULE_89",
    "title": "Schedule 89 — Refundable Dividend Tax on Hand (RDTOH)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "erdtoh_open": {"title": "Opening ERDTOH",
                        "type": "money", "section": "erdtoh",
                        "source": {"kind": "computed",
                                   "formula": "state('corp_erdtoh')"}},
        "erdtoh_additions": {"title": "ERDTOH additions",
                             "type": "money", "section": "erdtoh",
                             "source": {"kind": "manual_entry"}},
        "dividends_paid_eligible": {"title": "Eligible dividends paid",
                                    "type": "money", "section": "erdtoh",
                                    "source": {"kind": "manual_entry"}},
        "refund_from_erdtoh": {"title": "Refund from ERDTOH",
                               "type": "money", "section": "erdtoh",
                               "source": {"kind": "computed",
                                          "formula": "min(line('erdtoh_open') + line('erdtoh_additions'), line('dividends_paid_eligible') * rates.t2_corporate.federal.rdtoh_refund_rate)"}},
        "erdtoh_close": {"title": "Closing ERDTOH",
                         "type": "money", "section": "erdtoh",
                         "state_out_key": "corp_erdtoh",
                         "source": {"kind": "computed",
                                    "formula": "non_neg(line('erdtoh_open') + line('erdtoh_additions') - line('refund_from_erdtoh'))"}},
        "nerdtoh_open": {"title": "Opening NERDTOH",
                         "type": "money", "section": "nerdtoh",
                         "source": {"kind": "computed",
                                    "formula": "state('corp_nerdtoh')"}},
        "nerdtoh_additions": {"title": "NERDTOH additions (ART + Part IV non-elig)",
                              "type": "money", "section": "nerdtoh",
                              "source": {"kind": "computed",
                                         "formula": "line('T2', 604) + filing('part_iv_non_eligible_addition')"}},
        "dividends_paid_non_eligible": {"title": "Non-eligible dividends paid",
                                        "type": "money", "section": "nerdtoh",
                                        "source": {"kind": "manual_entry"}},
        "refund_from_nerdtoh": {"title": "Refund from NERDTOH",
                                "type": "money", "section": "nerdtoh",
                                "source": {"kind": "computed",
                                           "formula": "min(line('nerdtoh_open') + line('nerdtoh_additions'), line('dividends_paid_non_eligible') * rates.t2_corporate.federal.rdtoh_refund_rate)"}},
        "nerdtoh_close": {"title": "Closing NERDTOH",
                          "type": "money", "section": "nerdtoh",
                          "state_out_key": "corp_nerdtoh",
                          "source": {"kind": "computed",
                                     "formula": "non_neg(line('nerdtoh_open') + line('nerdtoh_additions') - line('refund_from_nerdtoh'))"}},
        "dividend_refund_total": {"title": "Total dividend refund",
                                  "type": "money", "section": "output",
                                  "source": {"kind": "computed",
                                             "formula": "line('refund_from_erdtoh') + line('refund_from_nerdtoh')"}},
    }
}


sch_100 = {
    "form_code": "T2_SCHEDULE_100",
    "title": "Schedule 100 — Balance Sheet Information (GIFI)",
    "form_type": "corp_schedule",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "total_assets": {"title": "Total assets",
                         "type": "money", "section": "balance_sheet",
                         "source": {"kind": "manual_entry"}},
        "total_liabilities": {"title": "Total liabilities",
                              "type": "money", "section": "balance_sheet",
                              "source": {"kind": "manual_entry"}},
        "total_equity": {"title": "Total equity",
                         "type": "money", "section": "balance_sheet",
                         "source": {"kind": "manual_entry"}},
    }
}


sch_125 = {
    "form_code": "T2_SCHEDULE_125",
    "title": "Schedule 125 — Income Statement Information (GIFI)",
    "form_type": "corp_schedule",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "total_revenue": {"title": "Total revenue",
                          "type": "money", "section": "income_statement",
                          "source": {"kind": "manual_entry"}},
        "total_expenses": {"title": "Total expenses",
                           "type": "money", "section": "income_statement",
                           "source": {"kind": "manual_entry"}},
        "net_income_per_fs": {"title": "Net income per F/S",
                              "type": "money", "section": "income_statement",
                              "source": {"kind": "computed",
                                         "formula": "line('total_revenue') - line('total_expenses')"}},
    }
}


sch_141 = {
    "form_code": "T2_SCHEDULE_141",
    "title": "Schedule 141 — Notes Checklist (GIFI)",
    "form_type": "corp_schedule",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "notes_completed": {"title": "Notes section completed?",
                            "type": "boolean", "section": "info",
                            "source": {"kind": "manual_entry"}},
    }
}


t2054 = {
    "form_code": "T2054",
    "title": "T2054 — Election for a Capital Dividend",
    "form_type": "corp_election",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "cda_open": {"title": "Opening CDA balance",
                     "type": "money", "section": "input",
                     "source": {"kind": "computed",
                                "formula": "state('corp_cda')"}},
        "cda_additions_capital_gains": {"title": "Additions: 50% of net capital gains",
                                        "type": "money", "section": "additions",
                                        "source": {"kind": "computed",
                                                   "formula": "line('T2_SCHEDULE_6', 'net_capital_gain_loss') * 0.5"}},
        "cda_additions_life_insurance": {"title": "Additions: life insurance proceeds (death benefit - ACB)",
                                         "type": "money", "section": "additions",
                                         "source": {"kind": "manual_entry"}},
        "capital_dividends_paid": {"title": "Capital dividends paid",
                                   "type": "money", "section": "output",
                                   "source": {"kind": "manual_entry"}},
        "cda_close": {"title": "Closing CDA balance",
                      "type": "money", "section": "output",
                      "state_out_key": "corp_cda",
                      "source": {"kind": "computed",
                                 "formula": "line('cda_open') + line('cda_additions_capital_gains') + line('cda_additions_life_insurance') - line('capital_dividends_paid')"}},
        "excess_election_part_iii_tax": {"title": "Excess election Part III tax (60%)",
                                          "type": "money", "section": "output",
                                          "source": {"kind": "computed",
                                                     "formula": "non_neg(line('capital_dividends_paid') - (line('cda_open') + line('cda_additions_capital_gains') + line('cda_additions_life_insurance'))) * 0.60"}},
    }
}


SCHEDULES = [
    ("t2_schedule_1", sch_1),
    ("t2_schedule_2", sch_2),
    ("t2_schedule_3", sch_3),
    ("t2_schedule_4", sch_4),
    ("t2_schedule_5", sch_5),
    ("t2_schedule_6", sch_6),
    ("t2_schedule_7", sch_7),
    ("t2_schedule_8", sch_8),
    ("t2_schedule_9", sch_9),
    ("t2_schedule_14", sch_14),
    ("t2_schedule_23", sch_23),
    ("t2_schedule_31", sch_31),
    ("t2_schedule_33", sch_33),
    ("t2_schedule_50", sch_50),
    ("t2_schedule_53", sch_53),
    ("t2_schedule_54", sch_54),
    ("t2_schedule_55", sch_55),
    ("t2_schedule_89", sch_89),
    ("t2_schedule_100", sch_100),
    ("t2_schedule_125", sch_125),
    ("t2_schedule_141", sch_141),
    ("t2054", t2054),
]


if __name__ == "__main__":
    for filename, payload in SCHEDULES:
        p = OUT / f"{filename}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
