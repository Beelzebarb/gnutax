"""Build advanced corporate forms — closing the remaining gaps.

Forms built:
  T2_SCHEDULE_21  — Federal Foreign Income Tax Credits (per-country)
  T2_SCHEDULE_27  — M&P profits deduction calc (Reg 5202 detail)
  T2_SURPLUS      — Surplus accounts for foreign affiliate dividends (s.113)
  T2_SCHEDULE_100 — Expanded GIFI balance sheet with account categories
  T2_SCHEDULE_125 — Expanded GIFI income statement with line categories

Plus updates to T2 main to read from these instead of filing flags.

ITA references:
  s.126(1)/(2)   — non-business / business foreign tax credit
  s.113(1)(a)    — exempt surplus dividend deduction (full)
  s.113(1)(b)    — taxable surplus deduction (with FAT factor)
  s.113(1)(c)    — hybrid surplus
  s.113(1)(d)    — pre-acquisition surplus (full deduction)
  Reg 5202        — M&P profits proportions (capital + labour)
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


# =======================================================================
# T2_SCHEDULE_21 — Federal Foreign Income Tax Credits (per-country)
# 5 country slots; non-business and business FTC computed separately per
# ITA s.126(1) and s.126(2). Business excess can carry 3 yrs back / 10 yrs
# forward (s.126(2.21)). Non-business is use-it-or-lose-it.
# =======================================================================
def country_ftc_lines(idx: int) -> dict:
    return {
        f"country_{idx}_foreign_income_business": {
            "title": f"Country {idx} — Foreign business income",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                       "formula": f"filing('corp_foreign_business_income_country_{idx}')"}
        },
        f"country_{idx}_foreign_tax_business": {
            "title": f"Country {idx} — Foreign business tax paid",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                       "formula": f"filing('corp_foreign_business_tax_country_{idx}')"}
        },
        f"country_{idx}_foreign_income_nonbus": {
            "title": f"Country {idx} — Foreign non-business income",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                       "formula": f"filing('corp_foreign_nonbus_income_country_{idx}')"}
        },
        f"country_{idx}_foreign_tax_nonbus": {
            "title": f"Country {idx} — Foreign non-business tax paid",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                       "formula": f"filing('corp_foreign_nonbus_tax_country_{idx}')"}
        },
        # Canadian tax cap proxies (per s.126(1)(a) and s.126(2)(a))
        f"country_{idx}_canadian_cap_business": {
            "title": f"Country {idx} — Canadian tax on this business income (proportional)",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                       "formula": (
                           f"line('country_{idx}_foreign_income_business') / "
                           f"max(1, line('T2', 360)) * "
                           f"(line('T2', 550) - line('T2', 608) - line('T2', 430))"
                       ),
                       "comment": "Cap = foreign biz income / total TI × federal tax (post-abatement-and-SBD)."}
        },
        f"country_{idx}_canadian_cap_nonbus": {
            "title": f"Country {idx} — Canadian tax on this non-business income",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                       "formula": (
                           f"line('country_{idx}_foreign_income_nonbus') / "
                           f"max(1, line('T2', 360)) * line('T2', 550)"
                       ),
                       "comment": "Cap on non-bus FTC: non-bus income / TI × base Part I tax (line 550)."}
        },
        f"country_{idx}_ftc_business": {
            "title": f"Country {idx} — Business FTC (lesser of foreign tax or cap)",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                       "formula": (
                           f"min(line('country_{idx}_foreign_tax_business'), "
                           f"line('country_{idx}_canadian_cap_business'))"
                       )}
        },
        f"country_{idx}_ftc_nonbus": {
            "title": f"Country {idx} — Non-business FTC",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                       "formula": (
                           f"min(line('country_{idx}_foreign_tax_nonbus'), "
                           f"line('country_{idx}_canadian_cap_nonbus'))"
                       )}
        },
        f"country_{idx}_business_excess": {
            "title": f"Country {idx} — Business excess (CF)",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                       "formula": (
                           f"non_neg(line('country_{idx}_foreign_tax_business') - "
                           f"line('country_{idx}_ftc_business'))"
                       )}
        },
    }


sch_21 = {
    "form_code": "T2_SCHEDULE_21",
    "title": "Schedule 21 — Federal Foreign Income Tax Credits (corporate)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "feeds_lines": ["632", "636"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {}
}
for i in range(1, 6):
    sch_21["lines"].update(country_ftc_lines(i))
# Totals
sch_21["lines"]["total_business_ftc"] = {
    "title": "Total business FTC (T2 line 636)",
    "type": "money", "section": "totals",
    "source": {"kind": "computed",
               "formula": (
                   "line('country_1_ftc_business') + line('country_2_ftc_business') + "
                   "line('country_3_ftc_business') + line('country_4_ftc_business') + "
                   "line('country_5_ftc_business')"
               ),
               "feeds_t2_line": "636"}
}
sch_21["lines"]["total_nonbusiness_ftc"] = {
    "title": "Total non-business FTC (T2 line 632)",
    "type": "money", "section": "totals",
    "source": {"kind": "computed",
               "formula": (
                   "line('country_1_ftc_nonbus') + line('country_2_ftc_nonbus') + "
                   "line('country_3_ftc_nonbus') + line('country_4_ftc_nonbus') + "
                   "line('country_5_ftc_nonbus')"
               ),
               "feeds_t2_line": "632"}
}
sch_21["lines"]["total_business_excess_cf"] = {
    "title": "Business FTC excess (carryforward)",
    "type": "money", "section": "totals",
    "state_out_key": "corp_ftc_business_cf",
    "source": {"kind": "computed",
               "formula": (
                   "line('country_1_business_excess') + line('country_2_business_excess') + "
                   "line('country_3_business_excess') + line('country_4_business_excess') + "
                   "line('country_5_business_excess')"
               ),
               "comment": "ITA s.126(2.21). 10-year forward carryforward."}
}


# =======================================================================
# T2_SCHEDULE_27 — M&P Profits Calculation (Reg 5202)
# Reg 5202: Active-business M&P profits = ABI × (M&P labour + 100/85 × M&P capital)
#                                              ÷ (Total labour + Total capital)
# (Reg 5202(2)(a) defines "qualified activities" — usually limited to mfg.)
# =======================================================================
sch_27 = {
    "form_code": "T2_SCHEDULE_27",
    "title": "Schedule 27 — M&P Profits Calculation (Reg 5202)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "mp_labour_cost": {"title": "M&P labour cost (qualified activities)",
                           "type": "money", "section": "mp_inputs",
                           "source": {"kind": "manual_entry"}},
        "mp_capital_cost": {"title": "M&P capital cost",
                            "type": "money", "section": "mp_inputs",
                            "source": {"kind": "manual_entry"}},
        "total_labour_cost": {"title": "Total labour cost",
                              "type": "money", "section": "mp_inputs",
                              "source": {"kind": "manual_entry"}},
        "total_capital_cost": {"title": "Total capital cost",
                               "type": "money", "section": "mp_inputs",
                               "source": {"kind": "manual_entry"}},
        # Reg 5202: numerator uses (100/85) gross-up on capital
        "numerator": {"title": "Numerator (M&P labour + 100/85 × M&P capital)",
                      "type": "money", "section": "calc",
                      "source": {"kind": "computed",
                                 "formula": "line('mp_labour_cost') + line('mp_capital_cost') * (100/85)"}},
        "denominator": {"title": "Denominator (Total labour + Total capital)",
                        "type": "money", "section": "calc",
                        "source": {"kind": "computed",
                                   "formula": "line('total_labour_cost') + line('total_capital_cost')"}},
        "mp_profits_ratio": {"title": "M&P profits ratio (Reg 5202)",
                             "type": "pct", "section": "calc",
                             "source": {"kind": "computed",
                                        "formula": (
                                            "if_else(line('denominator') > 0, "
                                            "min(1.0, line('numerator') / line('denominator')), 0)"
                                        ),
                                        "comment": "Capped at 1.0 (cannot exceed 100% of ABI)."}},
        "mp_profits": {"title": "M&P profits (ratio × ABI)",
                       "type": "money", "section": "output",
                       "source": {"kind": "computed",
                                  "formula": "line('T2', 555) * line('mp_profits_ratio')"}},
    }
}


# =======================================================================
# T2_SURPLUS — Foreign affiliate surplus accounts (s.113)
# ITA s.113(1)(a) exempt surplus → 100% deduction
# ITA s.113(1)(b) taxable surplus → deduct dividend × (1/(1-FAT))
#                                   where FAT = foreign accrual tax factor
# ITA s.113(1)(c) hybrid surplus → 50% deduction if elected
# ITA s.113(1)(d) pre-acquisition surplus → 100% deduction
# =======================================================================
surplus = {
    "form_code": "T2_SURPLUS",
    "title": "Foreign Affiliate Surplus Accounts (s.113)",
    "form_type": "corp_schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # Account balances (state-tracked)
        "exempt_surplus_open": {"title": "Opening exempt surplus",
                                "type": "money", "section": "balances",
                                "source": {"kind": "computed",
                                           "formula": "state('corp_exempt_surplus')"}},
        "taxable_surplus_open": {"title": "Opening taxable surplus",
                                 "type": "money", "section": "balances",
                                 "source": {"kind": "computed",
                                            "formula": "state('corp_taxable_surplus')"}},
        "hybrid_surplus_open": {"title": "Opening hybrid surplus",
                                "type": "money", "section": "balances",
                                "source": {"kind": "computed",
                                           "formula": "state('corp_hybrid_surplus')"}},
        "pre_acquisition_surplus_open": {"title": "Opening pre-acquisition surplus",
                                          "type": "money", "section": "balances",
                                          "source": {"kind": "computed",
                                                     "formula": "state('corp_pre_acq_surplus')"}},
        # Dividends received (categorized by surplus pool)
        "dividend_from_exempt_surplus": {"title": "Dividend from exempt surplus",
                                         "type": "money", "section": "dividends",
                                         "source": {"kind": "manual_entry"}},
        "dividend_from_taxable_surplus": {"title": "Dividend from taxable surplus",
                                          "type": "money", "section": "dividends",
                                          "source": {"kind": "manual_entry"}},
        "dividend_from_hybrid_surplus": {"title": "Dividend from hybrid surplus",
                                         "type": "money", "section": "dividends",
                                         "source": {"kind": "manual_entry"}},
        "dividend_from_pre_acquisition_surplus": {"title": "Dividend from pre-acquisition surplus",
                                                   "type": "money", "section": "dividends",
                                                   "source": {"kind": "manual_entry"}},
        # FAT factor (foreign accrual tax)
        "fat_factor": {"title": "FAT factor (taxable surplus deduction multiplier)",
                       "type": "pct", "section": "factors",
                       "source": {"kind": "computed",
                                  "formula": "filing('corp_fat_factor')",
                                  "comment": "FAT factor for taxable surplus. Typically 1/(1 - effective foreign tax rate)."}},
        # s.113 deductions
        "deduction_exempt": {"title": "s.113(1)(a) deduction — exempt surplus (100%)",
                             "type": "money", "section": "deductions",
                             "source": {"kind": "computed",
                                        "formula": "line('dividend_from_exempt_surplus')"}},
        "deduction_taxable": {"title": "s.113(1)(b) deduction — taxable surplus (× FAT)",
                              "type": "money", "section": "deductions",
                              "source": {"kind": "computed",
                                         "formula": "line('dividend_from_taxable_surplus') * line('fat_factor')",
                                         "comment": "Effective: deduction = dividend / (1 - foreign tax rate)."}},
        "deduction_hybrid_50pct": {"title": "s.113(1)(c) deduction — hybrid surplus (50% if elected)",
                                   "type": "money", "section": "deductions",
                                   "source": {"kind": "computed",
                                              "formula": "line('dividend_from_hybrid_surplus') * 0.5"}},
        "deduction_pre_acquisition": {"title": "s.113(1)(d) deduction — pre-acquisition surplus (100%)",
                                       "type": "money", "section": "deductions",
                                       "source": {"kind": "computed",
                                                  "formula": "line('dividend_from_pre_acquisition_surplus')"}},
        "total_s113_deduction": {"title": "Total s.113 deduction (feeds T2.320 component)",
                                  "type": "money", "section": "output",
                                  "source": {"kind": "computed",
                                             "formula": (
                                                 "line('deduction_exempt') + line('deduction_taxable') + "
                                                 "line('deduction_hybrid_50pct') + line('deduction_pre_acquisition')"
                                             )}},
        # Closing surplus balances
        "exempt_surplus_close": {"title": "Closing exempt surplus",
                                 "type": "money", "section": "balances_close",
                                 "state_out_key": "corp_exempt_surplus",
                                 "source": {"kind": "computed",
                                            "formula": "non_neg(line('exempt_surplus_open') - line('dividend_from_exempt_surplus'))"}},
        "taxable_surplus_close": {"title": "Closing taxable surplus",
                                  "type": "money", "section": "balances_close",
                                  "state_out_key": "corp_taxable_surplus",
                                  "source": {"kind": "computed",
                                             "formula": "non_neg(line('taxable_surplus_open') - line('dividend_from_taxable_surplus'))"}},
        "hybrid_surplus_close": {"title": "Closing hybrid surplus",
                                 "type": "money", "section": "balances_close",
                                 "state_out_key": "corp_hybrid_surplus",
                                 "source": {"kind": "computed",
                                            "formula": "non_neg(line('hybrid_surplus_open') - line('dividend_from_hybrid_surplus'))"}},
        "pre_acquisition_surplus_close": {"title": "Closing pre-acquisition surplus",
                                          "type": "money", "section": "balances_close",
                                          "state_out_key": "corp_pre_acq_surplus",
                                          "source": {"kind": "computed",
                                                     "formula": "non_neg(line('pre_acquisition_surplus_open') - line('dividend_from_pre_acquisition_surplus'))"}},
    }
}


# =======================================================================
# T2_SCHEDULE_100 — Expanded GIFI Balance Sheet
# CRA GIFI specifies ~750 account codes; we capture the major totals.
# =======================================================================
sch_100_full = {
    "form_code": "T2_SCHEDULE_100",
    "title": "Schedule 100 — Balance Sheet Information (GIFI)",
    "form_type": "corp_schedule",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # Current assets
        "cash": {"title": "Cash and equivalents (GIFI 1000-1059)",
                 "type": "money", "section": "current_assets",
                 "source": {"kind": "manual_entry"}},
        "accounts_receivable": {"title": "Accounts receivable (GIFI 1060-1066)",
                                "type": "money", "section": "current_assets",
                                "source": {"kind": "manual_entry"}},
        "inventory": {"title": "Inventory (GIFI 1120-1133)",
                      "type": "money", "section": "current_assets",
                      "source": {"kind": "manual_entry"}},
        "other_current_assets": {"title": "Other current assets",
                                  "type": "money", "section": "current_assets",
                                  "source": {"kind": "manual_entry"}},
        "total_current_assets": {"title": "Total current assets",
                                  "type": "money", "section": "current_assets",
                                  "source": {"kind": "computed",
                                             "formula": "line('cash') + line('accounts_receivable') + line('inventory') + line('other_current_assets')"}},
        # Long-term assets
        "fixed_assets_gross": {"title": "Fixed assets at cost (GIFI 1600-1929)",
                               "type": "money", "section": "long_term_assets",
                               "source": {"kind": "manual_entry"}},
        "accumulated_depreciation": {"title": "Accumulated depreciation",
                                      "type": "money", "section": "long_term_assets",
                                      "source": {"kind": "manual_entry"}},
        "fixed_assets_net": {"title": "Fixed assets net of depreciation",
                             "type": "money", "section": "long_term_assets",
                             "source": {"kind": "computed",
                                        "formula": "line('fixed_assets_gross') - line('accumulated_depreciation')"}},
        "intangibles": {"title": "Intangible assets (GIFI 1930-1939)",
                        "type": "money", "section": "long_term_assets",
                        "source": {"kind": "manual_entry"}},
        "investments_long_term": {"title": "Long-term investments (GIFI 2000-2099)",
                                   "type": "money", "section": "long_term_assets",
                                   "source": {"kind": "manual_entry"}},
        "total_long_term_assets": {"title": "Total long-term assets",
                                    "type": "money", "section": "long_term_assets",
                                    "source": {"kind": "computed",
                                               "formula": "line('fixed_assets_net') + line('intangibles') + line('investments_long_term')"}},
        "total_assets": {"title": "Total assets (GIFI 2599)",
                         "type": "money", "section": "totals",
                         "source": {"kind": "computed",
                                    "formula": "line('total_current_assets') + line('total_long_term_assets')"}},
        # Liabilities
        "accounts_payable": {"title": "Accounts payable (GIFI 2600-2629)",
                             "type": "money", "section": "current_liabilities",
                             "source": {"kind": "manual_entry"}},
        "current_taxes_payable": {"title": "Income taxes payable (GIFI 2680-2685)",
                                   "type": "money", "section": "current_liabilities",
                                   "source": {"kind": "manual_entry"}},
        "short_term_debt": {"title": "Short-term debt",
                            "type": "money", "section": "current_liabilities",
                            "source": {"kind": "manual_entry"}},
        "other_current_liabilities": {"title": "Other current liabilities",
                                       "type": "money", "section": "current_liabilities",
                                       "source": {"kind": "manual_entry"}},
        "total_current_liabilities": {"title": "Total current liabilities",
                                       "type": "money", "section": "current_liabilities",
                                       "source": {"kind": "computed",
                                                  "formula": "line('accounts_payable') + line('current_taxes_payable') + line('short_term_debt') + line('other_current_liabilities')"}},
        "long_term_debt": {"title": "Long-term debt (GIFI 2920-2949)",
                           "type": "money", "section": "long_term_liabilities",
                           "source": {"kind": "manual_entry"}},
        "deferred_taxes": {"title": "Deferred income taxes",
                           "type": "money", "section": "long_term_liabilities",
                           "source": {"kind": "manual_entry"}},
        "total_long_term_liabilities": {"title": "Total long-term liabilities",
                                         "type": "money", "section": "long_term_liabilities",
                                         "source": {"kind": "computed",
                                                    "formula": "line('long_term_debt') + line('deferred_taxes')"}},
        "total_liabilities": {"title": "Total liabilities (GIFI 3499)",
                              "type": "money", "section": "totals",
                              "source": {"kind": "computed",
                                         "formula": "line('total_current_liabilities') + line('total_long_term_liabilities')"}},
        # Equity
        "common_shares": {"title": "Common shares (GIFI 3500-3580)",
                          "type": "money", "section": "equity",
                          "source": {"kind": "manual_entry"}},
        "retained_earnings": {"title": "Retained earnings (GIFI 3660)",
                              "type": "money", "section": "equity",
                              "source": {"kind": "manual_entry"}},
        "other_equity": {"title": "Other equity",
                         "type": "money", "section": "equity",
                         "source": {"kind": "manual_entry"}},
        "total_equity": {"title": "Total equity (GIFI 3620)",
                         "type": "money", "section": "totals",
                         "source": {"kind": "computed",
                                    "formula": "line('common_shares') + line('retained_earnings') + line('other_equity')"}},
        # Balance check (info only — should be 0)
        "balance_check": {"title": "Balance sheet check (assets - liab - equity, should = 0)",
                          "type": "money", "section": "info",
                          "source": {"kind": "computed",
                                     "formula": "line('total_assets') - line('total_liabilities') - line('total_equity')"}},
    }
}


# =======================================================================
# T2_SCHEDULE_125 — Expanded GIFI Income Statement
# =======================================================================
sch_125_full = {
    "form_code": "T2_SCHEDULE_125",
    "title": "Schedule 125 — Income Statement Information (GIFI)",
    "form_type": "corp_schedule",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # Revenue
        "sales_revenue": {"title": "Sales / trading revenue (GIFI 8000-8089)",
                          "type": "money", "section": "revenue",
                          "source": {"kind": "manual_entry"}},
        "other_operating_revenue": {"title": "Other operating revenue",
                                    "type": "money", "section": "revenue",
                                    "source": {"kind": "manual_entry"}},
        "non_operating_revenue": {"title": "Non-operating revenue (interest, dividends)",
                                  "type": "money", "section": "revenue",
                                  "source": {"kind": "manual_entry"}},
        "total_revenue": {"title": "Total revenue (GIFI 8299)",
                          "type": "money", "section": "revenue_total",
                          "source": {"kind": "computed",
                                     "formula": "line('sales_revenue') + line('other_operating_revenue') + line('non_operating_revenue')"}},
        # Cost of goods sold
        "cogs_materials": {"title": "Cost of goods sold — materials",
                           "type": "money", "section": "cogs",
                           "source": {"kind": "manual_entry"}},
        "cogs_labour": {"title": "Cost of goods sold — labour",
                        "type": "money", "section": "cogs",
                        "source": {"kind": "manual_entry"}},
        "cogs_other": {"title": "Cost of goods sold — other",
                       "type": "money", "section": "cogs",
                       "source": {"kind": "manual_entry"}},
        "total_cogs": {"title": "Total cost of goods sold",
                       "type": "money", "section": "cogs_total",
                       "source": {"kind": "computed",
                                  "formula": "line('cogs_materials') + line('cogs_labour') + line('cogs_other')"}},
        "gross_profit": {"title": "Gross profit (revenue - COGS)",
                         "type": "money", "section": "gross_profit",
                         "source": {"kind": "computed",
                                    "formula": "line('total_revenue') - line('total_cogs')"}},
        # Operating expenses
        "salaries_wages": {"title": "Salaries and wages (admin)",
                           "type": "money", "section": "opex",
                           "source": {"kind": "manual_entry"}},
        "rent_occupancy": {"title": "Rent / occupancy",
                           "type": "money", "section": "opex",
                           "source": {"kind": "manual_entry"}},
        "amortization_depreciation": {"title": "Amortization / depreciation (per books)",
                                      "type": "money", "section": "opex",
                                      "source": {"kind": "manual_entry",
                                                 "comment": "Book amortization; replaced with CCA on Sch 8 via Sch 1 addback."}},
        "interest_expense": {"title": "Interest expense",
                             "type": "money", "section": "opex",
                             "source": {"kind": "manual_entry"}},
        "professional_fees": {"title": "Professional fees",
                              "type": "money", "section": "opex",
                              "source": {"kind": "manual_entry"}},
        "meals_entertainment_total": {"title": "Meals + entertainment (50% non-deductible)",
                                       "type": "money", "section": "opex",
                                       "source": {"kind": "manual_entry"}},
        "charitable_donations_per_books": {"title": "Charitable donations (added back via Sch 1)",
                                            "type": "money", "section": "opex",
                                            "source": {"kind": "manual_entry"}},
        "income_tax_provision": {"title": "Income tax expense (per books)",
                                  "type": "money", "section": "opex",
                                  "source": {"kind": "manual_entry"}},
        "other_opex": {"title": "Other operating expenses",
                       "type": "money", "section": "opex",
                       "source": {"kind": "manual_entry"}},
        "total_expenses": {"title": "Total expenses",
                           "type": "money", "section": "expenses_total",
                           "source": {"kind": "computed",
                                      "formula": (
                                          "line('total_cogs') + line('salaries_wages') + "
                                          "line('rent_occupancy') + line('amortization_depreciation') + "
                                          "line('interest_expense') + line('professional_fees') + "
                                          "line('meals_entertainment_total') + line('charitable_donations_per_books') + "
                                          "line('income_tax_provision') + line('other_opex')"
                                      )}},
        # Net income per books
        "net_income_per_fs": {"title": "Net income (loss) per F/S (GIFI 9999)",
                              "type": "money", "section": "net_income",
                              "source": {"kind": "computed",
                                         "formula": "line('total_revenue') - line('total_expenses')"}},
    }
}


# =======================================================================
# T2_SCHEDULE_141 — Notes Checklist (GIFI)
# =======================================================================
sch_141 = {
    "form_code": "T2_SCHEDULE_141",
    "title": "Schedule 141 — Notes Checklist (GIFI)",
    "form_type": "corp_schedule",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "auditor_review_status": {"title": "Auditor / Reviewer status",
                                  "type": "string", "section": "notes",
                                  "source": {"kind": "manual_entry"}},
        "no_compilation_engagement": {"title": "No compilation engagement?",
                                       "type": "boolean", "section": "notes",
                                       "source": {"kind": "manual_entry"}},
        "audited_by": {"title": "Audited by (firm)",
                       "type": "string", "section": "notes",
                       "source": {"kind": "manual_entry"}},
        "qualifications": {"title": "Audit qualifications",
                           "type": "string", "section": "notes",
                           "source": {"kind": "manual_entry"}},
        "notes_to_fs_count": {"title": "Number of notes to F/S",
                              "type": "int", "section": "notes",
                              "source": {"kind": "manual_entry"}},
    }
}


SCHEDULES = [
    ("t2_schedule_21", sch_21),
    ("t2_schedule_27", sch_27),
    ("t2_surplus", surplus),
    ("t2_schedule_100", sch_100_full),
    ("t2_schedule_125", sch_125_full),
    ("t2_schedule_141", sch_141),
]


if __name__ == "__main__":
    for filename, payload in SCHEDULES:
        p = OUT / f"{filename}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
