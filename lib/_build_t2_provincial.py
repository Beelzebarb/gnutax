"""Build provincial T2 corporate forms — one per province + the dispatcher.

CRA-administered provinces (11 of 13): NL, NS, NB, PE, ON, MB, SK, BC, YT, NT, NU
  These use Schedule 5 (federal T2 supplementary) for tax calc.
  The CRA collects + remits.

Self-administered:
  QC: files CO-17 separately (built elsewhere).
  AB: files AT1 separately (built elsewhere).

Each provincial form computes:
  - Provincial taxable income (from Sch 5 allocation, line 390)
  - Provincial general tax + provincial SBD
  - Provincial tax credits (refundable + non-refundable)

Form_code naming: FORM_T2_CORP_<PROV>
The dispatcher form FORM_T2_CORP routes T2.720 to whichever province applies.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"

CRA_ADMIN = ["NL", "NS", "NB", "PE", "ON", "MB", "SK", "BC", "YT", "NT", "NU"]


def make_provincial(prov_code: str) -> dict:
    """Build a basic provincial T2 form for CRA-admin provinces."""
    return {
        "form_code": f"FORM_T2_CORP_{prov_code}",
        "title": f"Provincial Corporate Tax — {prov_code}",
        "form_type": "provincial_corp",
        "feeds_form": "T2",
        "applicable_years": list(range(2018, 2027)),
        "eligibility": {"province": prov_code},
        "lines": {
            "provincial_taxable_income": {"title": f"{prov_code} taxable income (from Sch 5)",
                                          "type": "money", "section": "tax_calc",
                                          "source": {"kind": "computed",
                                                     "formula": "line('T2_SCHEDULE_5', '390')",
                                                     "comment": f"Allocated to {prov_code} per Reg 402."}},
            "abi_in_prov": {"title": f"{prov_code} ABI (allocated, SBD-eligible)",
                            "type": "money", "section": "tax_calc",
                            "source": {"kind": "computed",
                                       "formula": "min(line('T2', 400), line('T2', 405), line('T2', 426)) * line('T2_SCHEDULE_5', 'allocation_ratio')",
                                       "comment": "ABI eligible for provincial SBD = min of (federal ABI, federal TI for SBD, AAII-reduced biz limit) × provincial allocation ratio."}},
            "general_rate_income": {"title": f"{prov_code} general-rate income",
                                    "type": "money", "section": "tax_calc",
                                    "source": {"kind": "computed",
                                               "formula": "non_neg(line('provincial_taxable_income') - line('abi_in_prov'))"}},
            "provincial_general_tax": {"title": f"{prov_code} general corporate tax",
                                       "type": "money", "section": "tax_calc",
                                       "source": {"kind": "computed",
                                                  "formula": f"line('general_rate_income') * rates.t2_corporate.provinces.{prov_code}.general"}},
            "provincial_sbd_tax": {"title": f"{prov_code} small-business tax",
                                   "type": "money", "section": "tax_calc",
                                   "source": {"kind": "computed",
                                              "formula": f"line('abi_in_prov') * rates.t2_corporate.provinces.{prov_code}.sbd"}},
            "total_provincial_tax": {"title": f"{prov_code} total provincial corporate tax",
                                     "type": "money", "section": "output",
                                     "source": {"kind": "computed",
                                                "formula": "line('provincial_general_tax') + line('provincial_sbd_tax')"}},
            "refundable_credits_total": {"title": f"{prov_code} refundable corporate tax credits",
                                         "type": "money", "section": "output",
                                         "source": {"kind": "manual_entry",
                                                    "comment": "Province-specific refundable credits (e.g. ON Cdn film, BC SR&ED)."}}
        }
    }


# Dispatcher form — T2.720 reads from this; this delegates to the right
# provincial form based on filing('province').
dispatcher = {
    "form_code": "FORM_T2_CORP",
    "title": "Provincial Corporate Tax — dispatcher",
    "form_type": "provincial_corp_dispatcher",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "total_provincial_tax": {"title": "Total provincial tax payable (province-specific)",
                                 "type": "money", "section": "output",
                                 "source": {"kind": "computed",
                                            "formula": (
                                                "if_else(filing('province') == 'ON', line('FORM_T2_CORP_ON', 'total_provincial_tax'), "
                                                "if_else(filing('province') == 'BC', line('FORM_T2_CORP_BC', 'total_provincial_tax'), "
                                                "if_else(filing('province') == 'NL', line('FORM_T2_CORP_NL', 'total_provincial_tax'), "
                                                "if_else(filing('province') == 'NS', line('FORM_T2_CORP_NS', 'total_provincial_tax'), "
                                                "if_else(filing('province') == 'NB', line('FORM_T2_CORP_NB', 'total_provincial_tax'), "
                                                "if_else(filing('province') == 'PE', line('FORM_T2_CORP_PE', 'total_provincial_tax'), "
                                                "if_else(filing('province') == 'MB', line('FORM_T2_CORP_MB', 'total_provincial_tax'), "
                                                "if_else(filing('province') == 'SK', line('FORM_T2_CORP_SK', 'total_provincial_tax'), "
                                                "if_else(filing('province') == 'YT', line('FORM_T2_CORP_YT', 'total_provincial_tax'), "
                                                "if_else(filing('province') == 'NT', line('FORM_T2_CORP_NT', 'total_provincial_tax'), "
                                                "if_else(filing('province') == 'NU', line('FORM_T2_CORP_NU', 'total_provincial_tax'), "
                                                "0)))))))))))"
                                            ),
                                            "comment": "Routes to province-specific form. QC and AB return 0 (separate returns CO-17 / AT1)."}},
        "refundable_credits_total": {"title": "Total provincial refundable credits",
                                     "type": "money", "section": "output",
                                     "source": {"kind": "computed",
                                                "formula": (
                                                    "if_else(filing('province') == 'ON', line('FORM_T2_CORP_ON', 'refundable_credits_total'), "
                                                    "if_else(filing('province') == 'BC', line('FORM_T2_CORP_BC', 'refundable_credits_total'), "
                                                    "if_else(filing('province') == 'NL', line('FORM_T2_CORP_NL', 'refundable_credits_total'), "
                                                    "if_else(filing('province') == 'NS', line('FORM_T2_CORP_NS', 'refundable_credits_total'), "
                                                    "if_else(filing('province') == 'NB', line('FORM_T2_CORP_NB', 'refundable_credits_total'), "
                                                    "if_else(filing('province') == 'PE', line('FORM_T2_CORP_PE', 'refundable_credits_total'), "
                                                    "if_else(filing('province') == 'MB', line('FORM_T2_CORP_MB', 'refundable_credits_total'), "
                                                    "if_else(filing('province') == 'SK', line('FORM_T2_CORP_SK', 'refundable_credits_total'), "
                                                    "if_else(filing('province') == 'YT', line('FORM_T2_CORP_YT', 'refundable_credits_total'), "
                                                    "if_else(filing('province') == 'NT', line('FORM_T2_CORP_NT', 'refundable_credits_total'), "
                                                    "if_else(filing('province') == 'NU', line('FORM_T2_CORP_NU', 'refundable_credits_total'), "
                                                    "0)))))))))))"
                                                )}},
    }
}


if __name__ == "__main__":
    for prov in CRA_ADMIN:
        f = make_provincial(prov)
        p = OUT / f"form_t2_corp_{prov.lower()}.declarative.json"
        p.write_text(json.dumps(f, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(f['lines'])} lines")
    p = OUT / "form_t2_corp_dispatcher.declarative.json"
    p.write_text(json.dumps(dispatcher, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {p.name}: dispatcher")
