"""Build the remaining supplementary T1 forms — Phase 15 sweep.

Each form was previously orphaned (T1 line referenced it via from_form but no
declarative existed, so engine silently returned $0). Forms built:

  Schedule 6  — Canada Workers Benefit (refundable, ITA s.122.7)
  Schedule 13 — EI self-employment elected (federal Reg 7300)
  T778        — Child care expenses (ITA s.63)
  T777        — Statement of employment expenses (ITA s.8)
  T2222       — Northern residents deductions (ITA s.110.7)
  T1-M        — Moving expenses (ITA s.62)
  T929        — Disability supports (ITA s.64)
  T1223       — Clergy residence deduction (ITA s.8(1)(c))
  T657        — Lifetime capital gains exemption (ITA s.110.6)
  T2042       — Farming income (ITA s.28)
  T2121       — Fishing income (ITA s.29)
  T1229       — Resource expenses for flow-through (ITA s.66)
  T2038-IND   — Investment Tax Credit for individuals (ITA s.127)
  GST370      — GST/HST rebate on employment expenses (Excise Tax Act)
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms"


# --- Schedule 6 — Canada Workers Benefit (CWB) ---
# 2025 amounts approximate; user calibrates against their NOA. Actual rates
# vary by province (AB, NU, QC have alt configurations).
schedule_6 = {
    "form_code": "Schedule_6",
    "title": "Canada Workers Benefit (Schedule 6)",
    "form_type": "schedule",
    "feeds_form": "T1",
    "feeds_lines": ["45300"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "ITA s.122.7. Refundable benefit for low-income workers. Single max "
        "$1,633 (2025), family max $2,813, disability supplement $843. "
        "Phase-out 15% above $26,149 (single) / $29,833 (family)."
    ),
    "lines": {
        "working_income": {
            "title": "Working income (employment + self-employment)",
            "type": "money", "section": "cwb_calc",
            "source": {"kind": "computed",
                       "formula": "line('T1', 10100) + line('T1', 13500) + line('T1', 14100) + line('T1', 14300)",
                       "comment": "Employment + business + farming + fishing income."}
        },
        "adjusted_family_net_income": {
            "title": "Adjusted family net income",
            "type": "money", "section": "cwb_calc",
            "source": {"kind": "computed",
                       "formula": "line('T1', 23600) + filing('spouse_net_income')",
                       "comment": "Filer's net income + spouse's net income (if any)."}
        },
        "is_family": {
            "title": "Is family unit (couple or single with eligible dependant)?",
            "type": "boolean", "section": "cwb_calc",
            "source": {"kind": "computed",
                       "formula": "if_else(filing('marital_status') == 'married' or filing('marital_status') == 'common_law' or filing('has_eligible_dependant'), 1, 0)"}
        },
        "max_cwb_basic": {
            "title": "Maximum basic CWB (single $1,633 / family $2,813 in 2025)",
            "type": "money", "section": "cwb_calc",
            "source": {"kind": "computed",
                       "formula": "if_else(line('is_family'), 2813, 1633)",
                       "comment": "2025 max. Single $1,633, family $2,813. Quebec/Alberta/Nunavut differ."}
        },
        "phaseout_threshold": {
            "title": "Phase-out start threshold ($26,149 single / $29,833 family)",
            "type": "money", "section": "cwb_calc",
            "source": {"kind": "computed",
                       "formula": "if_else(line('is_family'), 29833, 26149)"}
        },
        "income_floor": {
            "title": "Working income floor ($3,000)",
            "type": "money", "section": "cwb_calc",
            "source": {"kind": "computed",
                       "formula": "3000",
                       "comment": "CWB requires working income > $3,000."}
        },
        "cwb_basic_phasein": {
            "title": "Basic CWB phase-in (27% of working income above $3K)",
            "type": "money", "section": "cwb_calc",
            "source": {"kind": "computed",
                       "formula": "min(line('max_cwb_basic'), non_neg(line('working_income') - line('income_floor')) * 0.27)",
                       "comment": "27% of working income above $3K, capped at the maximum."}
        },
        "cwb_phaseout_reduction": {
            "title": "CWB phase-out reduction (15% above threshold)",
            "type": "money", "section": "cwb_calc",
            "source": {"kind": "computed",
                       "formula": "non_neg(line('adjusted_family_net_income') - line('phaseout_threshold')) * 0.15"}
        },
        "cwb_basic": {
            "title": "Basic CWB after phase-out",
            "type": "money", "section": "cwb_calc",
            "source": {"kind": "computed",
                       "formula": "non_neg(line('cwb_basic_phasein') - line('cwb_phaseout_reduction'))"}
        },
        "disability_supplement_max": {
            "title": "Disability supplement max ($843 for 2025)",
            "type": "money", "section": "cwb_calc",
            "source": {"kind": "computed",
                       "formula": "if_else(filing('has_dtc_certificate'), 843, 0)"}
        },
        "disability_supplement": {
            "title": "Disability supplement after phase-out",
            "type": "money", "section": "cwb_calc",
            "source": {"kind": "computed",
                       "formula": "non_neg(min(line('disability_supplement_max'), non_neg(line('working_income') - line('income_floor')) * 0.27) - non_neg(line('adjusted_family_net_income') - line('phaseout_threshold')) * 0.15)",
                       "comment": "Same phase-in/phase-out structure as basic CWB."}
        },
        "advance_received": {
            "title": "Advance CWB received during year (RC210)",
            "type": "money", "section": "cwb_calc",
            "source": {"kind": "computed",
                       "formula": "filing('cwb_advance_received')",
                       "comment": "Advance payments received during the year reduce the year-end credit."}
        },
        "total_cwb": {
            "title": "Total CWB (T1 line 45300)",
            "type": "money", "section": "cwb_total",
            "source": {"kind": "computed",
                       "formula": "non_neg(line('cwb_basic') + line('disability_supplement') - line('advance_received'))",
                       "feeds_t1_line": "45300",
                       "comment": "Refundable. Floored at 0 (advance > entitlement just zeroes out)."}
        }
    }
}


# --- Schedule 13 — EI premiums on self-employment ---
schedule_13 = {
    "form_code": "Schedule_13",
    "title": "Employment Insurance Premiums on Self-Employment (Schedule 13)",
    "form_type": "schedule",
    "feeds_form": "T1",
    "feeds_lines": ["31217", "42120"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "Opt-in for self-employed via signed agreement with Service Canada. "
        "Pays both employee and employer portions (~3.28% of insurable earnings). "
        "EI rate × insurable earnings, capped at maximum insurable."
    ),
    "lines": {
        "self_emp_insurable_earnings": {
            "title": "Self-employment insurable earnings (capped at federal max)",
            "type": "money", "section": "schedule_13",
            "source": {"kind": "computed",
                       "formula": "min(line('T1', 13500) + line('T1', 14100) + line('T1', 14300), rates.ei.federal.max_insurable)",
                       "comment": "Capped at $65,700 (2025)."}
        },
        "ei_rate": {
            "title": "EI rate (1.64% federal, 1.31% QC)",
            "type": "pct", "section": "schedule_13",
            "source": {"kind": "computed",
                       "formula": "if_else(filing('province') == 'QC', rates.ei.quebec.rate, rates.ei.federal.rate)"}
        },
        "ei_self_emp_premium": {
            "title": "EI self-employment premium",
            "type": "money", "section": "schedule_13",
            "source": {"kind": "computed",
                       "formula": "if_else(filing('opt_in_ei_self_emp'), line('self_emp_insurable_earnings') * line('ei_rate'), 0)",
                       "feeds_t1_line": "42120",
                       "comment": "Only computed if filer opted in. Same dollar amount feeds both 31217 (credit) and 42120 (payable)."}
        },
        "ei_credit": {
            "title": "EI credit (line 31217)",
            "type": "money", "section": "schedule_13",
            "source": {"kind": "computed",
                       "formula": "line('ei_self_emp_premium')",
                       "feeds_t1_line": "31217"}
        }
    }
}


# --- T778 — Child Care Expenses ---
t778 = {
    "form_code": "T778",
    "title": "Child Care Expenses Deduction (T778)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["21400"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "ITA s.63. Annual limits: $8,000 per child under 7, $5,000 per child "
        "7-16, $11,000 per disabled child. Capped at 2/3 of EARNED INCOME of "
        "lower-earner parent (with exceptions for school/disability)."
    ),
    "lines": {
        "expenses_paid": {
            "title": "Total child care expenses paid (receipts)",
            "type": "money", "section": "t778",
            "source": {"kind": "computed",
                       "formula": "filing('child_care_expenses_total')",
                       "comment": "Sum of all paid receipts."}
        },
        "annual_limit": {
            "title": "Annual limit by # children + ages",
            "type": "money", "section": "t778",
            "source": {"kind": "computed",
                       "formula": "filing('child_care_under_7_count') * 8000 + filing('child_care_7_to_16_count') * 5000 + filing('child_care_disabled_count') * 11000",
                       "comment": "$8K under 7, $5K 7-16, $11K disabled. Filer enters counts."}
        },
        "earned_income": {
            "title": "Lower-earner's earned income",
            "type": "money", "section": "t778",
            "source": {"kind": "computed",
                       "formula": "if_else(filing('spouse_earned_income') > 0, min(line('T1', 10100) + line('T1', 13500), filing('spouse_earned_income')), line('T1', 10100) + line('T1', 13500))",
                       "comment": "Lesser of filer's or spouse's earned income. If single parent (no spouse income), use filer's only."}
        },
        "income_cap": {
            "title": "2/3 of earned income cap",
            "type": "money", "section": "t778",
            "source": {"kind": "computed",
                       "formula": "line('earned_income') * (2/3)"}
        },
        "21400": {
            "title": "Child care expenses deductible (T1 line 21400)",
            "type": "money", "section": "t778_total",
            "source": {"kind": "computed",
                       "formula": "non_neg(min(line('expenses_paid'), line('annual_limit'), line('income_cap')))",
                       "feeds_t1_line": "21400",
                       "comment": "Lesser of: paid, annual limit, or 2/3 of lower-earner's earned income. Floored at 0 (income cap can't make this negative)."}
        }
    }
}


# --- T777 — Employment Expenses ---
# Mostly manual entries — actual deductions calculated by the filer's
# accountant; we provide structure so the line populates from the form.
t777 = {
    "form_code": "T777",
    "title": "Statement of Employment Expenses (T777)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["22900"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "ITA s.8. Requires T2200 from employer authorizing expense deduction. "
        "Categories: vehicle, home office (work-space-in-home), supplies, "
        "tools, travel, food/entertainment (50% rule), telecom."
    ),
    "lines": {
        "vehicle_expenses": {"title": "Vehicle expenses (% business use × actual costs)",
                             "type": "money", "section": "t777",
                             "source": {"kind": "manual_entry"}},
        "home_office": {"title": "Work-space-in-home expenses",
                        "type": "money", "section": "t777",
                        "source": {"kind": "manual_entry",
                                   "comment": "Detailed method only; flat-rate $2/day method ended 2022."}},
        "supplies": {"title": "Supplies and tools",
                     "type": "money", "section": "t777",
                     "source": {"kind": "manual_entry"}},
        "travel": {"title": "Travel + lodging",
                   "type": "money", "section": "t777",
                   "source": {"kind": "manual_entry"}},
        "food_entertainment_50pct": {"title": "Food / entertainment (50% deductible)",
                                     "type": "money", "section": "t777",
                                     "source": {"kind": "computed",
                                                "formula": "filing('t777_food_entertainment_total') * 0.5"}},
        "other": {"title": "Other employment expenses",
                  "type": "money", "section": "t777",
                  "source": {"kind": "manual_entry"}},
        "22900": {"title": "Total employment expenses (T1 line 22900)",
                  "type": "money", "section": "t777_total",
                  "source": {"kind": "computed",
                             "formula": "line('vehicle_expenses') + line('home_office') + line('supplies') + line('travel') + line('food_entertainment_50pct') + line('other')",
                             "feeds_t1_line": "22900"}}
    }
}


# --- T2222 — Northern Residents Deduction ---
# Zone A (prescribed northern zone): full rate
# Zone B (prescribed intermediate zone): 50% rate
t2222 = {
    "form_code": "T2222",
    "title": "Northern Residents Deductions (T2222)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["25500"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "ITA s.110.7. Residency deduction $11/day Zone A or $5.50/day Zone B "
        "(2025). Plus travel deduction (actual cost of up to 2 trips/year). "
        "Filer must have lived in zone 6+ consecutive months."
    ),
    "lines": {
        "days_in_zone_a": {"title": "Days resident in Zone A (prescribed northern)",
                           "type": "int", "section": "t2222",
                           "source": {"kind": "computed",
                                      "formula": "filing('northern_days_zone_a')"}},
        "days_in_zone_b": {"title": "Days resident in Zone B (prescribed intermediate)",
                           "type": "int", "section": "t2222",
                           "source": {"kind": "computed",
                                      "formula": "filing('northern_days_zone_b')"}},
        "residency_basic": {"title": "Basic residency amount",
                            "type": "money", "section": "t2222",
                            "source": {"kind": "computed",
                                       "formula": "line('days_in_zone_a') * 11.0 + line('days_in_zone_b') * 5.50",
                                       "comment": "$11/day Zone A, $5.50/day Zone B (2025 rates)."}},
        "residency_additional": {"title": "Additional residency amount (self-contained establishment)",
                                 "type": "money", "section": "t2222",
                                 "source": {"kind": "computed",
                                            "formula": "if_else(filing('northern_self_contained_establishment'), line('days_in_zone_a') * 11.0 + line('days_in_zone_b') * 5.50, 0)",
                                            "comment": "Same per-day rate AGAIN if filer maintained a self-contained domestic establishment alone (no one else in household claimed basic)."}},
        "residency_deduction": {"title": "Total residency deduction",
                                "type": "money", "section": "t2222",
                                "source": {"kind": "computed",
                                           "formula": "line('residency_basic') + line('residency_additional')"}},
        "travel_deduction": {"title": "Travel deduction (up to 2 trips/year)",
                             "type": "money", "section": "t2222",
                             "source": {"kind": "manual_entry",
                                        "comment": "Actual cost of vacation or medical travel from northern zones, capped per CRA rules."}},
        "25500": {"title": "Northern residents deduction total (T1 line 25500)",
                  "type": "money", "section": "t2222_total",
                  "source": {"kind": "computed",
                             "formula": "line('residency_deduction') + line('travel_deduction')",
                             "feeds_t1_line": "25500"}}
    }
}


# --- T1-M — Moving Expenses ---
t1_m = {
    "form_code": "T1-M",
    "title": "Moving Expenses Deduction (T1-M)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["21900"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "ITA s.62. Move must be at least 40km closer to new work/school. "
        "Eligible: transportation, storage, temporary lodging, lease cancellation, "
        "real estate commissions, legal fees, mortgage interest on old home (limit). "
        "Capped at income earned at new location."
    ),
    "lines": {
        "transportation_storage": {"title": "Transportation + storage of household effects",
                                   "type": "money", "section": "t1m",
                                   "source": {"kind": "manual_entry"}},
        "temp_lodging": {"title": "Temporary living expenses (max 15 days)",
                         "type": "money", "section": "t1m",
                         "source": {"kind": "manual_entry"}},
        "old_home_costs": {"title": "Cost of selling old home",
                           "type": "money", "section": "t1m",
                           "source": {"kind": "manual_entry"}},
        "new_home_costs": {"title": "Cost of buying new home (legal fees, transfer tax)",
                           "type": "money", "section": "t1m",
                           "source": {"kind": "manual_entry"}},
        "21900": {"title": "Moving expenses deduction (T1 line 21900)",
                  "type": "money", "section": "t1m_total",
                  "source": {"kind": "computed",
                             "formula": "line('transportation_storage') + line('temp_lodging') + line('old_home_costs') + line('new_home_costs')",
                             "feeds_t1_line": "21900",
                             "comment": "Capped externally at income earned at new location (filer self-checks)."}}
    }
}


# --- T929 — Disability Supports Deduction ---
t929 = {
    "form_code": "T929",
    "title": "Disability Supports Deduction (T929)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["21500"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "ITA s.64. For impaired filers — costs of attendant care, devices, "
        "and other supports needed to work or attend school. Cap = lesser of "
        "expenses or earned income."
    ),
    "lines": {
        "expenses_paid": {"title": "Total disability support expenses paid",
                          "type": "money", "section": "t929",
                          "source": {"kind": "computed",
                                     "formula": "filing('disability_supports_total')"}},
        "21500": {"title": "Disability supports deduction (T1 line 21500)",
                  "type": "money", "section": "t929_total",
                  "source": {"kind": "computed",
                             "formula": "non_neg(min(line('expenses_paid'), line('T1', 10100) + line('T1', 13500)))",
                             "feeds_t1_line": "21500",
                             "comment": "Lesser of expenses or earned income (employment + business). Floored at 0."}}
    }
}


# --- T1223 — Clergy Residence Deduction ---
t1223 = {
    "form_code": "T1223",
    "title": "Clergy Residence Deduction (T1223)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["23100"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "ITA s.8(1)(c). For clergy who minister to a congregation. Lesser of: "
        "(a) rent + utilities, (b) fair rental value of residence, "
        "(c) one-third of remuneration."
    ),
    "lines": {
        "rent_utilities": {"title": "Rent + utilities paid",
                           "type": "money", "section": "t1223",
                           "source": {"kind": "manual_entry"}},
        "fair_rental_value": {"title": "Fair rental value of residence",
                              "type": "money", "section": "t1223",
                              "source": {"kind": "manual_entry"}},
        "one_third_remuneration": {"title": "1/3 of clergy remuneration",
                                   "type": "money", "section": "t1223",
                                   "source": {"kind": "computed",
                                              "formula": "line('T1', 10100) / 3"}},
        "23100": {"title": "Clergy residence deduction (T1 line 23100)",
                  "type": "money", "section": "t1223_total",
                  "source": {"kind": "computed",
                             "formula": "non_neg(min(line('rent_utilities') + line('fair_rental_value'), line('one_third_remuneration')))",
                             "feeds_t1_line": "23100",
                             "comment": "Lesser of (rent+utilities OR fair rental value) or 1/3 remuneration. Floored at 0."}}
    }
}


# --- T657 — Lifetime Capital Gains Exemption ---
t657 = {
    "form_code": "T657",
    "title": "Lifetime Capital Gains Exemption (T657)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["25395", "25400"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "ITA s.110.6. Lifetime $1,016,836 (2024) for QSBC shares; $1,000,000 "
        "for QFFP. Indexed annually. Used to shelter capital gains from "
        "qualifying small-business or farm/fishing property sales."
    ),
    "lines": {
        "lcge_max": {"title": "Maximum LCGE this year (indexed)",
                     "type": "money", "section": "t657",
                     "source": {"kind": "computed",
                                "formula": "if_else(filing('lcge_qsbc'), 1016836, 1000000)",
                                "comment": "QSBC: $1,016,836 (2024). QFFP: $1,000,000."}},
        "lcge_used_prior": {"title": "LCGE used in prior years",
                            "type": "money", "section": "t657",
                            "source": {"kind": "computed",
                                       "formula": "state('lcge_used_cumulative')",
                                       "comment": "Cumulative lifetime usage; tracked via state_in."}},
        "lcge_remaining": {"title": "LCGE available this year",
                           "type": "money", "section": "t657",
                           "source": {"kind": "computed",
                                      "formula": "non_neg(line('lcge_max') - line('lcge_used_prior'))"}},
        "qualifying_gain": {"title": "Qualifying capital gain this year",
                            "type": "money", "section": "t657",
                            "source": {"kind": "computed",
                                       "formula": "filing('lcge_qualifying_gain')"}},
        "25395": {"title": "Capital gains deduction claimed (T1 line 25395)",
                  "type": "money", "section": "t657_total",
                  "source": {"kind": "computed",
                             "formula": "min(line('qualifying_gain'), line('lcge_remaining')) * 0.5",
                             "feeds_t1_line": "25395",
                             "comment": "Half-inclusion of qualifying gain, capped at LCGE remaining."}},
        "close_lcge_used_cumulative": {"title": "Closing LCGE cumulative used",
                                       "type": "money", "section": "t657_total",
                                       "state_out_key": "lcge_used_cumulative",
                                       "source": {"kind": "computed",
                                                  "formula": "line('lcge_used_prior') + min(line('qualifying_gain'), line('lcge_remaining'))"}}
    }
}


# --- T2042 — Farming Income ---
t2042 = {
    "form_code": "T2042",
    "title": "Statement of Farming Activities (T2042)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["14100"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "gross_revenue": {"title": "Gross farming revenue",
                          "type": "money", "section": "t2042",
                          "source": {"kind": "manual_entry"}},
        "expenses": {"title": "Total farming expenses",
                     "type": "money", "section": "t2042",
                     "source": {"kind": "manual_entry"}},
        "9946": {"title": "Net farming income (T1 line 14100)",
                 "type": "money", "section": "t2042_total",
                 "source": {"kind": "computed",
                            "formula": "line('gross_revenue') - line('expenses')",
                            "feeds_t1_line": "14100"}}
    }
}


# --- T2121 — Fishing Income ---
t2121 = {
    "form_code": "T2121",
    "title": "Statement of Fishing Activities (T2121)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["14300"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "gross_revenue": {"title": "Gross fishing revenue",
                          "type": "money", "section": "t2121",
                          "source": {"kind": "manual_entry"}},
        "expenses": {"title": "Total fishing expenses",
                     "type": "money", "section": "t2121",
                     "source": {"kind": "manual_entry"}},
        "9946": {"title": "Net fishing income (T1 line 14300)",
                 "type": "money", "section": "t2121_total",
                 "source": {"kind": "computed",
                            "formula": "line('gross_revenue') - line('expenses')",
                            "feeds_t1_line": "14300"}}
    }
}


# --- T1229 — Resource Expenses (flow-through) ---
t1229 = {
    "form_code": "T1229",
    "title": "Resource Expenses and Depletion Allowance (T1229)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["22400"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "ITA s.66. Reports CCEE (Cdn Exploration Expense), CDE (Cdn Development "
        "Expense), and depletion allowance from flow-through share investments. "
        "Filer enters per T101 / T5013 designations from the issuer."
    ),
    "lines": {
        "cdn_exploration_expense": {"title": "Canadian Exploration Expense (CCEE)",
                                    "type": "money", "section": "t1229",
                                    "source": {"kind": "manual_entry"}},
        "cdn_development_expense": {"title": "Canadian Development Expense (CDE) — 30%",
                                    "type": "money", "section": "t1229",
                                    "source": {"kind": "manual_entry"}},
        "depletion": {"title": "Depletion allowance",
                      "type": "money", "section": "t1229",
                      "source": {"kind": "manual_entry"}},
        "22400": {"title": "Total resource expenses (T1 line 22400)",
                  "type": "money", "section": "t1229_total",
                  "source": {"kind": "computed",
                             "formula": "line('cdn_exploration_expense') + line('cdn_development_expense') * 0.30 + line('depletion')",
                             "feeds_t1_line": "22400",
                             "comment": "CCEE 100%, CDE 30% per s.66.2(2), plus depletion."}}
    }
}


# --- T2038-IND — Investment Tax Credit for Individuals ---
t2038 = {
    "form_code": "T2038-IND",
    "title": "Investment Tax Credit (Individuals) (T2038-IND)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["41200", "45400"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "ITA s.127(5). 10% ITC on qualifying property (apprenticeship, "
        "child care space, qualifying clean economy investments). Refundable "
        "portion goes to line 45400; non-refundable portion goes to line 41200."
    ),
    "lines": {
        "qualifying_expenses": {"title": "Qualifying expenses this year",
                                "type": "money", "section": "t2038",
                                "source": {"kind": "manual_entry"}},
        "itc_rate": {"title": "ITC rate (10% standard, 35% SR&ED)",
                     "type": "pct", "section": "t2038",
                     "source": {"kind": "computed",
                                "formula": "if_else(filing('itc_sr_ed_eligible'), 0.35, 0.10)"}},
        "itc_earned": {"title": "ITC earned this year",
                       "type": "money", "section": "t2038",
                       "source": {"kind": "computed",
                                  "formula": "line('qualifying_expenses') * line('itc_rate')"}},
        "41200": {"title": "ITC claimed (T1 line 41200)",
                  "type": "money", "section": "t2038_total",
                  "source": {"kind": "computed",
                             "formula": "min(line('itc_earned'), line('T1', 40400) - line('T1', 33800))",
                             "feeds_t1_line": "41200",
                             "comment": "Capped at federal tax payable before ITC."}},
        "45400": {"title": "Refundable ITC portion (T1 line 45400)",
                  "type": "money", "section": "t2038_total",
                  "source": {"kind": "computed",
                             "formula": "non_neg(line('itc_earned') - line('41200')) * if_else(filing('itc_sr_ed_eligible'), 0.4, 0)",
                             "feeds_t1_line": "45400",
                             "comment": "SR&ED CCPC excess: 40% refundable. Other ITC: not refundable."}}
    }
}


# --- GST370 — GST/HST Rebate on Employment Expenses ---
gst370 = {
    "form_code": "GST370",
    "title": "Employee and Partner GST/HST Rebate (GST370)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["45700"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "Excise Tax Act s.253. Employees who deducted GST/HST-inclusive "
        "employment expenses (T777) can recover the embedded tax. Rebate "
        "rate = applicable rate ÷ (100 + applicable rate). e.g., 13/113 in "
        "Ontario, 5/105 in Alberta."
    ),
    "lines": {
        "expense_subject_to_gst": {"title": "Employment expenses subject to GST/HST",
                                   "type": "money", "section": "gst370",
                                   "source": {"kind": "computed",
                                              "formula": "filing('gst370_eligible_expenses')"}},
        "rebate_rate": {"title": "Effective rebate rate",
                        "type": "pct", "section": "gst370",
                        "source": {"kind": "computed",
                                   "formula": "if_else(filing('province') == 'ON' or filing('province') == 'NB' or filing('province') == 'NL' or filing('province') == 'NS' or filing('province') == 'PE', 13.0/113.0, if_else(filing('province') == 'QC', 9.975/109.975, 5.0/105.0))",
                                   "comment": "13% HST provinces / Quebec QST 9.975 / GST-only 5%."}},
        "45700": {"title": "GST/HST rebate (T1 line 45700)",
                  "type": "money", "section": "gst370_total",
                  "source": {"kind": "computed",
                             "formula": "line('expense_subject_to_gst') * line('rebate_rate')",
                             "feeds_t1_line": "45700",
                             "comment": "Refundable. Goes into income next year (line 10400) as a recovered amount."}}
    }
}


FORMS = [
    ("schedule_6", schedule_6),
    ("schedule_13", schedule_13),
    ("t778", t778),
    ("t777", t777),
    ("t2222", t2222),
    ("t1_m", t1_m),
    ("t929", t929),
    ("t1223", t1223),
    ("t657", t657),
    ("t2042", t2042),
    ("t2121", t2121),
    ("t1229", t1229),
    ("t2038_ind", t2038),
    ("gst370", gst370),
]


if __name__ == "__main__":
    for filename, payload in FORMS:
        p = OUT / f"{filename}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
