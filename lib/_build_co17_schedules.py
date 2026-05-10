"""Build Quebec CO-17 schedules.

Reference: Revenu Québec CO-17.A and related forms.

Schedules built:
  CO17_ANNEXE_A   — Identification (info only)
  CO17_ANNEXE_B   — Associated corporations
  CO17_ANNEXE_C   — CCA (Quebec)
  CO17_ANNEXE_E   — Allocation of taxable income (if multi-PE in QC)
  CO17_ANNEXE_T   — Tax holiday for new corporations (CO-737.SI)
  CO_771          — SBD calculation for QC
  CO_1029_8_36_SM — SR&ED tax credit (Quebec)
  CO_1029_8_36_IN — Innovation tax credit
  CO_737_SI       — Foreign experts/researchers tax holiday

QC corporate rates:
  general: 11.5%
  SBD:     3.25% (effective; varies by sector)
  SBD limit: $500,000

Quebec R&D credit rate: 14% (large) / 30% (CCPC SME)
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


# =======================================================================
# CO17_ANNEXE_C — Quebec CCA (mirrors federal Reg Sch II classes)
# QC follows federal CCA rules with minor differences (e.g. Class 14.1)
# =======================================================================
annexe_c = {
    "form_code": "CO17_ANNEXE_C",
    "title": "CO-17 Annexe C — Capital Cost Allowance (Quebec)",
    "form_type": "co17_schedule",
    "feeds_form": "CO17",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # Class 8 (20%) — same as federal
        "qc_uccc_class_8_open": {"title": "Class 8 UCC opening (QC)",
                                  "type": "money", "section": "class_8",
                                  "source": {"kind": "computed",
                                             "formula": "state('qc_corp_class_8_ucc')"}},
        "qc_additions_class_8": {"title": "Class 8 additions",
                                  "type": "money", "section": "class_8",
                                  "source": {"kind": "manual_entry"}},
        "qc_dispositions_class_8": {"title": "Class 8 dispositions",
                                     "type": "money", "section": "class_8",
                                     "source": {"kind": "manual_entry"}},
        "qc_cca_class_8": {"title": "Class 8 CCA (20% AccII)",
                            "type": "money", "section": "class_8",
                            "source": {"kind": "computed",
                                       "formula": "non_neg(line('qc_uccc_class_8_open') + line('qc_additions_class_8') * 1.5 - line('qc_dispositions_class_8')) * 0.20"}},
        "qc_uccc_class_8_close": {"title": "Class 8 UCC closing",
                                   "type": "money", "section": "class_8",
                                   "state_out_key": "qc_corp_class_8_ucc",
                                   "source": {"kind": "computed",
                                              "formula": "non_neg(line('qc_uccc_class_8_open') + line('qc_additions_class_8') - line('qc_dispositions_class_8') - line('qc_cca_class_8'))"}},
        # Class 53 (50% AccII) — M&P
        "qc_uccc_class_53_open": {"title": "Class 53 UCC opening (M&P)",
                                   "type": "money", "section": "class_53",
                                   "source": {"kind": "computed",
                                              "formula": "state('qc_corp_class_53_ucc')"}},
        "qc_additions_class_53": {"title": "Class 53 additions",
                                   "type": "money", "section": "class_53",
                                   "source": {"kind": "manual_entry"}},
        "qc_cca_class_53": {"title": "Class 53 CCA (50% AccII)",
                             "type": "money", "section": "class_53",
                             "source": {"kind": "computed",
                                        "formula": "non_neg(line('qc_uccc_class_53_open') + line('qc_additions_class_53') * 1.5) * 0.50"}},
        "qc_uccc_class_53_close": {"title": "Class 53 UCC closing",
                                    "type": "money", "section": "class_53",
                                    "state_out_key": "qc_corp_class_53_ucc",
                                    "source": {"kind": "computed",
                                               "formula": "non_neg(line('qc_uccc_class_53_open') + line('qc_additions_class_53') - line('qc_cca_class_53'))"}},
        "qc_total_cca": {"title": "Total QC CCA claimed",
                          "type": "money", "section": "total",
                          "source": {"kind": "computed",
                                     "formula": "line('qc_cca_class_8') + line('qc_cca_class_53')"}},
    }
}


# =======================================================================
# CO17_ANNEXE_E — Allocation of taxable income (if PE in multiple jurisdictions)
# QC version of federal Schedule 5
# =======================================================================
annexe_e = {
    "form_code": "CO17_ANNEXE_E",
    "title": "CO-17 Annexe E — Allocation of Taxable Income to QC",
    "form_type": "co17_schedule",
    "feeds_form": "CO17",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "qc_revenue_total": {"title": "Total revenue (worldwide)",
                              "type": "money", "section": "input",
                              "source": {"kind": "manual_entry"}},
        "qc_wages_total": {"title": "Total wages and salaries (worldwide)",
                            "type": "money", "section": "input",
                            "source": {"kind": "manual_entry"}},
        "qc_revenue_at_qc_pe": {"title": "Revenue at QC PE",
                                 "type": "money", "section": "input",
                                 "source": {"kind": "manual_entry"}},
        "qc_wages_at_qc_pe": {"title": "Wages at QC PE",
                               "type": "money", "section": "input",
                               "source": {"kind": "manual_entry"}},
        "qc_allocation_ratio": {"title": "QC allocation ratio (Reg 402 mirror)",
                                 "type": "pct", "section": "calc",
                                 "source": {"kind": "computed",
                                            "formula": (
                                                "if_else(filing('qc_single_pe'), 1.0, "
                                                "(line('qc_revenue_at_qc_pe') / max(1, line('qc_revenue_total')) + "
                                                "line('qc_wages_at_qc_pe') / max(1, line('qc_wages_total'))) * 0.5)"
                                            )}},
        "qc_taxable_income_allocated": {"title": "QC taxable income allocated",
                                         "type": "money", "section": "output",
                                         "source": {"kind": "computed",
                                                    "formula": "line('CO17', 'qc_taxable_income') * line('qc_allocation_ratio')"}},
    }
}


# =======================================================================
# CO_737_SI — Foreign experts / researchers tax holiday
# Eligible foreign professionals get up to 100% deduction in Y1, decreasing
# 25 pts/year over 5 years (100/100/75/50/37.5/25/0).
# Filer enters credit amount; we just hold it.
# =======================================================================
co_737_si = {
    "form_code": "CO_737_SI",
    "title": "CO-737.SI — Tax Holiday for Foreign Researchers",
    "form_type": "co17_schedule",
    "feeds_form": "CO17",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "salary_to_qualifying_researcher": {"title": "Salary paid to qualifying foreign researcher",
                                             "type": "money", "section": "input",
                                             "source": {"kind": "manual_entry"}},
        "year_of_employment": {"title": "Year of employment with QC employer (1-5)",
                                "type": "int", "section": "input",
                                "source": {"kind": "computed",
                                           "formula": "filing('qc_foreign_researcher_year')"}},
        "exemption_pct": {"title": "Exemption percentage by year",
                          "type": "pct", "section": "calc",
                          "source": {"kind": "computed",
                                     "formula": (
                                         "if_else(line('year_of_employment') <= 2, 1.0, "
                                         "if_else(line('year_of_employment') == 3, 0.75, "
                                         "if_else(line('year_of_employment') == 4, 0.50, "
                                         "if_else(line('year_of_employment') == 5, 0.25, 0))))"
                                     )}},
        "deduction": {"title": "Deduction amount",
                      "type": "money", "section": "output",
                      "source": {"kind": "computed",
                                 "formula": "line('salary_to_qualifying_researcher') * line('exemption_pct')"}},
    }
}


# =======================================================================
# CO_1029_8_36_SM — Quebec SR&ED Tax Credit
# QC SR&ED rate: 30% for CCPC SMEs (assets < $50M), 14% for large corps
# Refundable for CCPCs.
# =======================================================================
co_1029_sm = {
    "form_code": "CO_1029_8_36_SM",
    "title": "CO-1029.8.36.SM — Quebec SR&ED Tax Credit",
    "form_type": "co17_schedule",
    "feeds_form": "CO17",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "sr_ed_qualifying_expenditures": {"title": "QC SR&ED qualifying expenditures",
                                            "type": "money", "section": "input",
                                            "source": {"kind": "manual_entry"}},
        "is_qc_ccpc_sme": {"title": "QC CCPC SME (assets < $50M)?",
                            "type": "boolean", "section": "input",
                            "source": {"kind": "computed",
                                       "formula": "filing('qc_ccpc_sme')"}},
        "sr_ed_rate": {"title": "QC SR&ED rate (30% SME / 14% large)",
                        "type": "pct", "section": "calc",
                        "source": {"kind": "computed",
                                   "formula": "if_else(line('is_qc_ccpc_sme'), 0.30, 0.14)"}},
        "sr_ed_credit": {"title": "QC SR&ED credit",
                          "type": "money", "section": "output",
                          "source": {"kind": "computed",
                                     "formula": "line('sr_ed_qualifying_expenditures') * line('sr_ed_rate')"}},
    }
}


# =======================================================================
# CO_771 — Quebec Small Business Deduction calculation
# QC SBD rates depend on hours/sector criteria (5500+ hours threshold)
# =======================================================================
co_771 = {
    "form_code": "CO_771",
    "title": "CO-771 — Quebec Small Business Deduction",
    "form_type": "co17_schedule",
    "feeds_form": "CO17",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "qc_abi": {"title": "QC active business income",
                    "type": "money", "section": "input",
                    "source": {"kind": "computed",
                               "formula": "min(line('CO17', 'qc_abi'), 500000)"}},
        "qualifying_hours": {"title": "Total qualifying hours (full-time equiv)",
                              "type": "int", "section": "input",
                              "source": {"kind": "computed",
                                         "formula": "filing('qc_qualifying_hours')",
                                         "comment": "Need 5500+ hours/year for full SBD rate."}},
        "sbd_rate_eff": {"title": "Effective SBD rate (3.2-4%)",
                          "type": "pct", "section": "calc",
                          "source": {"kind": "computed",
                                     "formula": "if_else(line('qualifying_hours') >= 5500, 0.0325, 0.0)"}},
        "sbd_amount": {"title": "QC SBD amount",
                        "type": "money", "section": "output",
                        "source": {"kind": "computed",
                                   "formula": "line('qc_abi') * line('sbd_rate_eff')"}},
    }
}


# =======================================================================
# CO17_ANNEXE_T — Tax holiday for new corporations
# 5-year SBD income exemption for qualifying new corps.
# =======================================================================
annexe_t = {
    "form_code": "CO17_ANNEXE_T",
    "title": "CO-17 Annexe T — Tax Holiday for New Corporations",
    "form_type": "co17_schedule",
    "feeds_form": "CO17",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "is_qualifying_new_corp": {"title": "Qualifying new corp (first 5 years)?",
                                    "type": "boolean", "section": "input",
                                    "source": {"kind": "computed",
                                               "formula": "filing('qc_qualifying_new_corp')"}},
        "year_of_operation": {"title": "Year of operation (1-5)",
                               "type": "int", "section": "input",
                               "source": {"kind": "computed",
                                          "formula": "filing('qc_year_of_operation')"}},
        "sbd_income_exempted": {"title": "SBD income exempted",
                                 "type": "money", "section": "output",
                                 "source": {"kind": "computed",
                                            "formula": "if_else(line('is_qualifying_new_corp') and line('year_of_operation') <= 5, line('CO17', 'qc_abi') * 0.0325, 0)",
                                            "comment": "Exempts QC SBD tax for 5 years on qualifying new corps."}},
    }
}


# =======================================================================
# CO17_ANNEXE_B — Associated corporations (info)
# =======================================================================
annexe_b = {
    "form_code": "CO17_ANNEXE_B",
    "title": "CO-17 Annexe B — Associated Corporations",
    "form_type": "co17_schedule",
    "feeds_form": "CO17",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "associated_count_qc": {"title": "Number of associated corps (QC)",
                                 "type": "int", "section": "info",
                                 "source": {"kind": "computed",
                                            "formula": "filing('associated_corp_count')"}},
        "qc_sbd_allocation_pct": {"title": "QC SBD allocation pct",
                                   "type": "pct", "section": "info",
                                   "source": {"kind": "computed",
                                              "formula": "filing('qc_sbd_allocation_pct')"}},
    }
}


SCHEDULES = [
    ("co17_annexe_b", annexe_b),
    ("co17_annexe_c", annexe_c),
    ("co17_annexe_e", annexe_e),
    ("co17_annexe_t", annexe_t),
    ("co_737_si", co_737_si),
    ("co_771", co_771),
    ("co_1029_8_36_sm", co_1029_sm),
]


if __name__ == "__main__":
    for filename, payload in SCHEDULES:
        p = OUT / f"{filename}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
