"""Build Alberta AT1 corporate return (parallel to federal T2 for AB corps).

AB self-administers corporate tax. Files T2 federally (with T2.720 = 0) AND AT1 with
Alberta Tax and Revenue Administration.

AB rates:
  - General: 8% (lowest in Canada)
  - SBD: 2%
  - SBD limit: $500,000
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


at1 = {
    "form_code": "AT1",
    "title": "Alberta Corporate Income Tax Return (AT1)",
    "form_type": "corporate_return_ab",
    "applicable_years": list(range(2018, 2027)),
    "eligibility": {"province": "AB"},
    "notes": (
        "Alberta corporate return. AB rates: 8% general / 2% SBD / $500K limit. "
        "Filed with Alberta Tax and Revenue Administration. Federal T2 also filed."
    ),
    "lines": {
        "ab_business_number": {"title": "AB corporate access number (CAN)",
                               "type": "string", "section": "identification",
                               "source": {"kind": "manual_entry"}},
        "fed_taxable_income": {"title": "Federal taxable income (T2.360)",
                               "type": "money", "section": "income",
                               "source": {"kind": "computed",
                                          "formula": "line('T2', 360)"}},
        "ab_adjustments": {"title": "AB-specific adjustments",
                           "type": "money", "section": "income",
                           "source": {"kind": "manual_entry"}},
        "ab_taxable_income": {"title": "AB taxable income",
                              "type": "money", "section": "income",
                              "source": {"kind": "computed",
                                         "formula": "non_neg(line('fed_taxable_income') + line('ab_adjustments'))"}},
        "ab_abi": {"title": "AB active business income",
                   "type": "money", "section": "tax_calc",
                   "source": {"kind": "computed",
                              "formula": "min(line('T2', 400), 500000)"}},
        "ab_general_rate_income": {"title": "AB general-rate income",
                                   "type": "money", "section": "tax_calc",
                                   "source": {"kind": "computed",
                                              "formula": "non_neg(line('ab_taxable_income') - line('ab_abi'))"}},
        "ab_general_tax": {"title": "AB general corporate tax (8%)",
                           "type": "money", "section": "tax_calc",
                           "source": {"kind": "computed",
                                      "formula": "line('ab_general_rate_income') * rates.t2_corporate.provinces.AB.general"}},
        "ab_sbd_tax": {"title": "AB small-business tax (2%)",
                       "type": "money", "section": "tax_calc",
                       "source": {"kind": "computed",
                                  "formula": "line('ab_abi') * rates.t2_corporate.provinces.AB.sbd"}},
        "ab_basic_tax": {"title": "AB basic corporate tax",
                         "type": "money", "section": "tax_calc",
                         "source": {"kind": "computed",
                                    "formula": "line('ab_general_tax') + line('ab_sbd_tax')"}},
        "ab_royalty_credit": {"title": "AB royalty tax credit (Sch 5)",
                                "type": "money", "section": "credits",
                                "source": {"kind": "computed",
                                           "formula": "line('AT1_SCHEDULE_5', 'royalty_credit')"}},
        "ab_ftc": {"title": "AB foreign tax credit (Sch 13)",
                    "type": "money", "section": "credits",
                    "source": {"kind": "computed",
                               "formula": "line('AT1_SCHEDULE_13', 'ab_ftc')"}},
        "ab_ieg_credit": {"title": "AB Innovation Employment Grant (Sch 21)",
                            "type": "money", "section": "credits",
                            "source": {"kind": "computed",
                                       "formula": "line('AT1_SCHEDULE_21', 'ieg_credit')"}},
        "ab_credits": {"title": "Total AB corporate credits",
                       "type": "money", "section": "credits",
                       "source": {"kind": "computed",
                                  "formula": "line('ab_royalty_credit') + line('ab_ftc') + line('ab_ieg_credit')"}},
        "ab_total_tax_payable": {"title": "AB total tax payable",
                                 "type": "money", "section": "output",
                                 "source": {"kind": "computed",
                                            "formula": "non_neg(line('ab_basic_tax') - line('ab_credits'))"}},
        "ab_instalments_paid": {"title": "AB instalments paid",
                                "type": "money", "section": "output",
                                "source": {"kind": "manual_entry"}},
        "ab_balance_owing": {"title": "AB balance owing",
                             "type": "money", "section": "output",
                             "source": {"kind": "computed",
                                        "formula": "non_neg(line('ab_total_tax_payable') - line('ab_instalments_paid'))"}},
        "ab_refund": {"title": "AB refund",
                      "type": "money", "section": "output",
                      "source": {"kind": "computed",
                                 "formula": "non_neg(line('ab_instalments_paid') - line('ab_total_tax_payable'))"}},
    }
}


if __name__ == "__main__":
    p = OUT / "at1.declarative.json"
    p.write_text(json.dumps(at1, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {p.name}: {len(at1['lines'])} lines")
