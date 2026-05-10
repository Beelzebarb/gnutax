"""Build Quebec CO-17 corporate return (parallel to federal T2 for QC corps).

QC corps file BOTH: federal T2 (with T2.720 = 0 since QC isn't CRA-admin)
AND CO-17 with Revenu Québec.

CO-17 has its own:
  - General rate: 11.5%
  - SBD rate: 3.2% (effective 8.3% reduction → 3.2% net)
  - SBD limit: $500,000
  - Provincial Schedule 8 equivalent (CCA)
  - Various QC tax credits

This is a simplified CO-17 capturing the main rate calc + key adjustments.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


co17 = {
    "form_code": "CO17",
    "title": "Quebec Corporate Tax Return (CO-17)",
    "form_type": "corporate_return_qc",
    "applicable_years": list(range(2018, 2027)),
    "eligibility": {"province": "QC"},
    "notes": (
        "Quebec corporate return filed with Revenu Québec. Parallel to federal T2. "
        "QC general rate 11.5% / SBD 3.2% / SBD limit $500,000. Federal T2 still "
        "filed but T2.720 (provincial tax) = 0 since QC self-administers."
    ),
    "lines": {
        # Identification
        "qc_business_number": {"title": "QC business number (NEQ)", "type": "string",
                               "section": "identification",
                               "source": {"kind": "manual_entry"}},
        # Income carryover from federal T2
        "fed_taxable_income": {"title": "Federal taxable income (T2.360)",
                               "type": "money", "section": "income",
                               "source": {"kind": "computed",
                                          "formula": "line('T2', 360)",
                                          "comment": "Starts from federal taxable income; QC may have its own adjustments."}},
        "qc_adjustments": {"title": "QC-specific adjustments (additions/deductions)",
                           "type": "money", "section": "income",
                           "source": {"kind": "manual_entry",
                                      "comment": "QC provincial-only addbacks/deductions."}},
        "qc_taxable_income": {"title": "QC taxable income",
                              "type": "money", "section": "income",
                              "source": {"kind": "computed",
                                         "formula": "non_neg(line('fed_taxable_income') + line('qc_adjustments'))"}},
        # ABI for SBD
        "qc_abi": {"title": "QC active business income",
                   "type": "money", "section": "tax_calc",
                   "source": {"kind": "computed",
                              "formula": "min(line('T2', 400), 500000)",
                              "comment": "Capped at SBD limit for the SBD calc."}},
        "qc_general_rate_income": {"title": "QC general-rate income",
                                   "type": "money", "section": "tax_calc",
                                   "source": {"kind": "computed",
                                              "formula": "non_neg(line('qc_taxable_income') - line('qc_abi'))"}},
        # Tax calc
        "qc_general_tax": {"title": "QC general corporate tax (11.5%)",
                           "type": "money", "section": "tax_calc",
                           "source": {"kind": "computed",
                                      "formula": "line('qc_general_rate_income') * rates.t2_corporate.provinces.QC.general"}},
        "qc_sbd_tax": {"title": "QC small-business tax (3.2%)",
                       "type": "money", "section": "tax_calc",
                       "source": {"kind": "computed",
                                  "formula": "line('qc_abi') * rates.t2_corporate.provinces.QC.sbd"}},
        "qc_basic_tax": {"title": "QC basic corporate tax",
                         "type": "money", "section": "tax_calc",
                         "source": {"kind": "computed",
                                    "formula": "line('qc_general_tax') + line('qc_sbd_tax')"}},
        # QC credits — wired to schedules where available
        "qc_credit_research_dev": {"title": "QC R&D refundable credit (CO-1029.8.36.SM)",
                                   "type": "money", "section": "credits",
                                   "source": {"kind": "computed",
                                              "formula": "line('CO_1029_8_36_SM', 'sr_ed_credit')",
                                              "comment": "Computed on CO-1029.8.36.SM schedule."}},
        "qc_credit_film": {"title": "QC film and television production credit",
                           "type": "money", "section": "credits",
                           "source": {"kind": "manual_entry",
                                      "comment": "Multiple QC film credits; manual for now (CO-1029.8.36.5/.6/.7)."}},
        "qc_credit_foreign_researcher": {"title": "QC foreign researcher tax holiday (CO-737.SI)",
                                          "type": "money", "section": "credits",
                                          "source": {"kind": "computed",
                                                     "formula": "line('CO_737_SI', 'deduction')"}},
        "qc_total_credits": {"title": "Total QC corporate credits",
                             "type": "money", "section": "credits",
                             "source": {"kind": "computed",
                                        "formula": "line('qc_credit_research_dev') + line('qc_credit_film') + line('qc_credit_foreign_researcher')"}},
        # Final
        "qc_total_tax_payable": {"title": "QC corporate tax payable",
                                 "type": "money", "section": "output",
                                 "source": {"kind": "computed",
                                            "formula": "non_neg(line('qc_basic_tax') - line('qc_total_credits'))"}},
        "qc_instalments_paid": {"title": "QC instalments paid",
                                "type": "money", "section": "output",
                                "source": {"kind": "manual_entry"}},
        "qc_balance_owing": {"title": "QC balance owing",
                             "type": "money", "section": "output",
                             "source": {"kind": "computed",
                                        "formula": "non_neg(line('qc_total_tax_payable') - line('qc_instalments_paid'))"}},
        "qc_refund": {"title": "QC refund",
                      "type": "money", "section": "output",
                      "source": {"kind": "computed",
                                 "formula": "non_neg(line('qc_instalments_paid') - line('qc_total_tax_payable'))"}},
    }
}


if __name__ == "__main__":
    p = OUT / "co17.declarative.json"
    p.write_text(json.dumps(co17, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {p.name}: {len(co17['lines'])} lines")
