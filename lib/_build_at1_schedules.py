"""Build Alberta AT1 schedules.

Reference: Alberta Tax and Revenue Administration AT1 schedules.

Schedules built:
  AT1_SCHEDULE_1   — Alberta SBD calculation
  AT1_SCHEDULE_2   — Allocation of taxable income to AB
  AT1_SCHEDULE_3   — CCA (AB)
  AT1_SCHEDULE_5   — Royalty Tax Credit
  AT1_SCHEDULE_13  — Foreign Tax Credit
  AT1_SCHEDULE_15  — Charitable donations
  AT1_SCHEDULE_17  — Aggregate Investment Income
  AT1_SCHEDULE_21  — Innovation Employment Grant (IEG) successor

AB rates:
  general: 8% (lowest in Canada)
  SBD: 2%
  SBD limit: $500,000

AB R&D credit: 8% Innovation Employment Grant (IEG)
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


# =======================================================================
# AT1_SCHEDULE_1 — Alberta SBD calculation
# =======================================================================
at1_sch_1 = {
    "form_code": "AT1_SCHEDULE_1",
    "title": "AT1 Schedule 1 — Alberta Small Business Deduction",
    "form_type": "at1_schedule",
    "feeds_form": "AT1",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "ab_abi": {"title": "AB active business income",
                    "type": "money", "section": "input",
                    "source": {"kind": "computed",
                               "formula": "min(line('AT1', 'ab_abi'), 500000)"}},
        "ab_business_limit": {"title": "AB business limit",
                               "type": "money", "section": "input",
                               "source": {"kind": "computed",
                                          "formula": "if_else(filing('has_associated_corps'), 500000 * filing('ab_sbd_allocation_pct'), 500000)"}},
        "ab_sbd_amount": {"title": "AB SBD amount (min(ABI, limit) × 2%)",
                           "type": "money", "section": "output",
                           "source": {"kind": "computed",
                                      "formula": "min(line('ab_abi'), line('ab_business_limit')) * 0.02"}},
    }
}


# =======================================================================
# AT1_SCHEDULE_2 — Allocation of taxable income
# =======================================================================
at1_sch_2 = {
    "form_code": "AT1_SCHEDULE_2",
    "title": "AT1 Schedule 2 — Allocation of Taxable Income to AB",
    "form_type": "at1_schedule",
    "feeds_form": "AT1",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "ab_revenue_total": {"title": "Total revenue (worldwide)",
                              "type": "money", "section": "input",
                              "source": {"kind": "manual_entry"}},
        "ab_wages_total": {"title": "Total wages (worldwide)",
                            "type": "money", "section": "input",
                            "source": {"kind": "manual_entry"}},
        "ab_revenue_at_ab_pe": {"title": "Revenue at AB PE",
                                 "type": "money", "section": "input",
                                 "source": {"kind": "manual_entry"}},
        "ab_wages_at_ab_pe": {"title": "Wages at AB PE",
                               "type": "money", "section": "input",
                               "source": {"kind": "manual_entry"}},
        "ab_allocation_ratio": {"title": "AB allocation ratio (Reg 402)",
                                 "type": "pct", "section": "calc",
                                 "source": {"kind": "computed",
                                            "formula": (
                                                "if_else(filing('ab_single_pe'), 1.0, "
                                                "(line('ab_revenue_at_ab_pe') / max(1, line('ab_revenue_total')) + "
                                                "line('ab_wages_at_ab_pe') / max(1, line('ab_wages_total'))) * 0.5)"
                                            )}},
        "ab_taxable_income_allocated": {"title": "Taxable income allocated to AB",
                                         "type": "money", "section": "output",
                                         "source": {"kind": "computed",
                                                    "formula": "line('AT1', 'ab_taxable_income') * line('ab_allocation_ratio')"}},
    }
}


# =======================================================================
# AT1_SCHEDULE_3 — Alberta CCA
# =======================================================================
at1_sch_3 = {
    "form_code": "AT1_SCHEDULE_3",
    "title": "AT1 Schedule 3 — Capital Cost Allowance (AB)",
    "form_type": "at1_schedule",
    "feeds_form": "AT1",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "ab_uccc_class_8_open": {"title": "Class 8 UCC opening (AB)",
                                  "type": "money", "section": "class_8",
                                  "source": {"kind": "computed",
                                             "formula": "state('ab_corp_class_8_ucc')"}},
        "ab_additions_class_8": {"title": "Class 8 additions",
                                  "type": "money", "section": "class_8",
                                  "source": {"kind": "manual_entry"}},
        "ab_dispositions_class_8": {"title": "Class 8 dispositions",
                                     "type": "money", "section": "class_8",
                                     "source": {"kind": "manual_entry"}},
        "ab_cca_class_8": {"title": "Class 8 CCA (20% AccII)",
                            "type": "money", "section": "class_8",
                            "source": {"kind": "computed",
                                       "formula": "non_neg(line('ab_uccc_class_8_open') + line('ab_additions_class_8') * 1.5 - line('ab_dispositions_class_8')) * 0.20"}},
        "ab_uccc_class_8_close": {"title": "Class 8 UCC closing",
                                   "type": "money", "section": "class_8",
                                   "state_out_key": "ab_corp_class_8_ucc",
                                   "source": {"kind": "computed",
                                              "formula": "non_neg(line('ab_uccc_class_8_open') + line('ab_additions_class_8') - line('ab_dispositions_class_8') - line('ab_cca_class_8'))"}},
        "ab_total_cca": {"title": "Total AB CCA",
                          "type": "money", "section": "total",
                          "source": {"kind": "computed",
                                     "formula": "line('ab_cca_class_8')"}},
    }
}


# =======================================================================
# AT1_SCHEDULE_5 — Royalty Tax Credit (oil & gas / mining)
# =======================================================================
at1_sch_5 = {
    "form_code": "AT1_SCHEDULE_5",
    "title": "AT1 Schedule 5 — Royalty Tax Credit",
    "form_type": "at1_schedule",
    "feeds_form": "AT1",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "qualifying_royalties": {"title": "Qualifying royalties paid to AB Crown",
                                  "type": "money", "section": "input",
                                  "source": {"kind": "manual_entry"}},
        "royalty_rate": {"title": "Royalty credit rate (was 25%, now 0% for many)",
                          "type": "pct", "section": "calc",
                          "source": {"kind": "computed",
                                     "formula": "filing('ab_royalty_credit_rate')",
                                     "comment": "Filer enters; varies by program/year."}},
        "royalty_credit": {"title": "AB royalty tax credit",
                            "type": "money", "section": "output",
                            "source": {"kind": "computed",
                                       "formula": "line('qualifying_royalties') * line('royalty_rate')"}},
    }
}


# =======================================================================
# AT1_SCHEDULE_13 — AB Foreign Tax Credit
# =======================================================================
at1_sch_13 = {
    "form_code": "AT1_SCHEDULE_13",
    "title": "AT1 Schedule 13 — Foreign Tax Credit (AB)",
    "form_type": "at1_schedule",
    "feeds_form": "AT1",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "ab_foreign_business_income": {"title": "AB-allocable foreign business income",
                                         "type": "money", "section": "input",
                                         "source": {"kind": "computed",
                                                    "formula": "filing('ab_foreign_business_income')"}},
        "ab_foreign_tax_paid": {"title": "Foreign tax paid (AB-allocable)",
                                 "type": "money", "section": "input",
                                 "source": {"kind": "computed",
                                            "formula": "filing('ab_foreign_tax_paid')"}},
        "ab_canadian_cap": {"title": "AB tax cap on foreign income",
                             "type": "money", "section": "calc",
                             "source": {"kind": "computed",
                                        "formula": "line('ab_foreign_business_income') / max(1, line('AT1', 'ab_taxable_income')) * line('AT1', 'ab_basic_tax')"}},
        "ab_ftc": {"title": "AB FTC (lesser of paid or cap)",
                    "type": "money", "section": "output",
                    "source": {"kind": "computed",
                               "formula": "min(line('ab_foreign_tax_paid'), line('ab_canadian_cap'))"}},
    }
}


# =======================================================================
# AT1_SCHEDULE_15 — Charitable Donations (AB mirrors federal)
# =======================================================================
at1_sch_15 = {
    "form_code": "AT1_SCHEDULE_15",
    "title": "AT1 Schedule 15 — Charitable Donations (AB)",
    "form_type": "at1_schedule",
    "feeds_form": "AT1",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "ab_donations": {"title": "AB donations (mirrors federal)",
                          "type": "money", "section": "input",
                          "source": {"kind": "computed",
                                     "formula": "line('T2_SCHEDULE_2', 'total_donations_claimed')",
                                     "comment": "AB follows federal Sch 2 amount; no separate AB cap."}},
    }
}


# =======================================================================
# AT1_SCHEDULE_17 — AB Aggregate Investment Income
# =======================================================================
at1_sch_17 = {
    "form_code": "AT1_SCHEDULE_17",
    "title": "AT1 Schedule 17 — AB Aggregate Investment Income",
    "form_type": "at1_schedule",
    "feeds_form": "AT1",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "ab_aaii": {"title": "AB-allocable AAII",
                     "type": "money", "section": "input",
                     "source": {"kind": "computed",
                                "formula": "line('T2', 440) * line('AT1_SCHEDULE_2', 'ab_allocation_ratio')"}},
        "ab_aaii_reduction": {"title": "AB SBD reduction for passive income",
                               "type": "money", "section": "calc",
                               "source": {"kind": "computed",
                                          "formula": "min(500000, max(0, (line('ab_aaii') - 50000) * 5))",
                                          "comment": "AB mirrors federal s.125(5.1) reduction."}},
    }
}


# =======================================================================
# AT1_SCHEDULE_21 — AB Innovation Employment Grant (IEG)
# 8% on incremental SR&ED + 12% on top of base; refundable for SMEs
# =======================================================================
at1_sch_21 = {
    "form_code": "AT1_SCHEDULE_21",
    "title": "AT1 Schedule 21 — Innovation Employment Grant",
    "form_type": "at1_schedule",
    "feeds_form": "AT1",
    "applicable_years": list(range(2020, 2027)),  # IEG started 2021
    "lines": {
        "current_sr_ed": {"title": "Current-year SR&ED expenditures (AB)",
                           "type": "money", "section": "input",
                           "source": {"kind": "manual_entry"}},
        "average_base_period": {"title": "Average base period SR&ED (3-yr)",
                                 "type": "money", "section": "input",
                                 "source": {"kind": "manual_entry"}},
        "base_amount": {"title": "Base amount (8% on first $4M)",
                         "type": "money", "section": "calc",
                         "source": {"kind": "computed",
                                    "formula": "min(line('current_sr_ed'), 4000000) * 0.08"}},
        "incremental_amount": {"title": "Incremental amount (12% above base)",
                                "type": "money", "section": "calc",
                                "source": {"kind": "computed",
                                           "formula": "non_neg(line('current_sr_ed') - line('average_base_period')) * 0.12"}},
        "ieg_credit": {"title": "AB Innovation Employment Grant",
                        "type": "money", "section": "output",
                        "source": {"kind": "computed",
                                   "formula": "line('base_amount') + line('incremental_amount')"}},
    }
}


SCHEDULES = [
    ("at1_schedule_1", at1_sch_1),
    ("at1_schedule_2", at1_sch_2),
    ("at1_schedule_3", at1_sch_3),
    ("at1_schedule_5", at1_sch_5),
    ("at1_schedule_13", at1_sch_13),
    ("at1_schedule_15", at1_sch_15),
    ("at1_schedule_17", at1_sch_17),
    ("at1_schedule_21", at1_sch_21),
]


if __name__ == "__main__":
    for filename, payload in SCHEDULES:
        p = OUT / f"{filename}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
