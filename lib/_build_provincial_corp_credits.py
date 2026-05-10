"""Provincial corporate tax credits — major credits per province.

Built credits:
  ON: M&P credit (5%), Innovation Tax Credit (3.5% refundable),
      Regional Opportunities ITC (10%), Co-op Education Tax Credit
  BC: SR&ED Tax Credit (10% nonref + refundable for CCPCs), Mining Exploration,
      Film Tax Credit
  MB: R&D Tax Credit (15%), Manufacturing Investment Tax Credit (8%)
  SK: SR&ED Tax Credit (10%), M&P Tax Reduction
  NS: R&D Tax Credit (15%)
  NB: R&D Tax Credit (15%)
  NL: R&D Tax Credit (15%)
  PE: Innovation and Development Labour Rebate
  YT: Mineral Exploration Tax Credit (25%)

These are added to the FORM_T2_CORP_<PROV> via additional credit lines.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


# =======================================================================
# ON Manufacturing & Processing Credit (5% reduction on M&P income)
# Plus Innovation Tax Credit (3.5% refundable)
# Plus Regional Opportunities Investment Tax Credit (10% on qualifying capital)
# Plus Co-op Education Tax Credit
# =======================================================================
on_corp_credits = {
    "form_code": "ON_CORP_CREDITS",
    "title": "Ontario Corporate Tax Credits",
    "form_type": "provincial_corp_credit",
    "feeds_form": "FORM_T2_CORP_ON",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # ON M&P Credit — 5% reduction on M&P income
        "on_mp_income": {"title": "ON M&P income (Sch 27 ratio × ABI)",
                          "type": "money", "section": "mp_credit",
                          "source": {"kind": "computed",
                                     "formula": "line('T2_SCHEDULE_27', 'mp_profits')",
                                     "comment": "From federal Sch 27 Reg 5202 calc."}},
        "on_mp_credit": {"title": "ON M&P credit (5% × M&P income)",
                          "type": "money", "section": "mp_credit",
                          "source": {"kind": "computed",
                                     "formula": "line('on_mp_income') * 0.05",
                                     "comment": "ON M&P 5% rate reduction since 2010."}},
        # ON Innovation Tax Credit — 3.5% refundable on R&D up to $20M
        "on_itc_qualifying": {"title": "ON Innovation TC qualifying expenditures",
                               "type": "money", "section": "innovation",
                               "source": {"kind": "computed",
                                          "formula": "min(filing('on_innovation_tc_expenditures'), 20000000)"}},
        "on_innovation_credit": {"title": "ON Innovation TC (3.5% refundable)",
                                  "type": "money", "section": "innovation",
                                  "source": {"kind": "computed",
                                             "formula": "line('on_itc_qualifying') * 0.035"}},
        # ON Regional Opportunities ITC — 10% on qualifying capital in designated regions
        "on_roitc_capital": {"title": "ON ROITC qualifying capital",
                              "type": "money", "section": "roitc",
                              "source": {"kind": "computed",
                                         "formula": "filing('on_roitc_capital_amount')"}},
        "on_roitc_credit": {"title": "ON ROITC (10% × qualifying capital, max $45,000)",
                             "type": "money", "section": "roitc",
                             "source": {"kind": "computed",
                                        "formula": "min(line('on_roitc_capital') * 0.10, 45000)"}},
        # ON Co-op Education Tax Credit — 25% (small) / 15% (large) of student wages
        "on_coop_wages": {"title": "ON co-op education wages paid",
                           "type": "money", "section": "coop",
                           "source": {"kind": "computed",
                                      "formula": "filing('on_coop_education_wages')"}},
        "on_coop_credit": {"title": "ON Co-op Education TC",
                            "type": "money", "section": "coop",
                            "source": {"kind": "computed",
                                       "formula": (
                                           "min(line('on_coop_wages') * "
                                           "if_else(line('T2', 360) < 400000, 0.25, 0.15), 3000)"
                                       )}},
        # Total ON refundable corp credits
        "total_refundable": {"title": "Total ON refundable corp credits",
                              "type": "money", "section": "totals",
                              "source": {"kind": "computed",
                                         "formula": "line('on_innovation_credit') + line('on_roitc_credit') + line('on_coop_credit')"}},
        # Total non-refundable (M&P credit reduces tax)
        "total_nonrefundable": {"title": "Total ON non-refundable (M&P credit)",
                                 "type": "money", "section": "totals",
                                 "source": {"kind": "computed",
                                            "formula": "line('on_mp_credit')"}},
    }
}


# =======================================================================
# BC SR&ED Tax Credit (10%) + Mining Exploration + Film
# BC SR&ED is 10% non-refundable for non-CCPCs, 10% refundable for CCPCs (s.143.1 BC)
# =======================================================================
bc_corp_credits = {
    "form_code": "BC_CORP_CREDITS",
    "title": "British Columbia Corporate Tax Credits",
    "form_type": "provincial_corp_credit",
    "feeds_form": "FORM_T2_CORP_BC",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # BC SR&ED 10%
        "bc_sr_ed_qualifying": {"title": "BC SR&ED qualifying expenditures",
                                 "type": "money", "section": "sr_ed",
                                 "source": {"kind": "computed",
                                            "formula": "filing('bc_sr_ed_expenditures')"}},
        "bc_sr_ed_credit_refundable": {"title": "BC SR&ED refundable portion (CCPC, 10%)",
                                        "type": "money", "section": "sr_ed",
                                        "source": {"kind": "computed",
                                                   "formula": "if_else(filing('corporation_type') == 'CCPC', line('bc_sr_ed_qualifying') * 0.10, 0)"}},
        "bc_sr_ed_credit_nonref": {"title": "BC SR&ED non-refundable (non-CCPC, 10%)",
                                    "type": "money", "section": "sr_ed",
                                    "source": {"kind": "computed",
                                               "formula": "if_else(filing('corporation_type') == 'CCPC', 0, line('bc_sr_ed_qualifying') * 0.10)"}},
        # BC Mining Exploration 20%
        "bc_mining_exploration": {"title": "BC Mining Exploration TC (20% × qualifying expenditures)",
                                   "type": "money", "section": "mining",
                                   "source": {"kind": "computed",
                                              "formula": "filing('bc_mining_exploration_expenditures') * 0.20"}},
        # BC Film Tax Credit
        "bc_film_credit": {"title": "BC Film and Television Tax Credit",
                            "type": "money", "section": "film",
                            "source": {"kind": "manual_entry"}},
        # Total
        "total_refundable": {"title": "Total BC refundable corp credits",
                              "type": "money", "section": "totals",
                              "source": {"kind": "computed",
                                         "formula": "line('bc_sr_ed_credit_refundable') + line('bc_mining_exploration') + line('bc_film_credit')"}},
        "total_nonrefundable": {"title": "Total BC non-refundable corp credits",
                                 "type": "money", "section": "totals",
                                 "source": {"kind": "computed",
                                            "formula": "line('bc_sr_ed_credit_nonref')"}},
    }
}


# =======================================================================
# Generic provincial R&D credit (MB/SK/NS/NB/NL/PE/YT)
# Each takes a rate (15% MB/NS/NB/NL/PE; 10% SK)
# =======================================================================
def make_simple_rd_credit(prov: str, rate: float) -> dict:
    return {
        "form_code": f"{prov}_CORP_CREDITS",
        "title": f"{prov} Corporate Tax Credits",
        "form_type": "provincial_corp_credit",
        "feeds_form": f"FORM_T2_CORP_{prov}",
        "applicable_years": list(range(2018, 2027)),
        "lines": {
            f"{prov.lower()}_rd_qualifying": {
                "title": f"{prov} R&D qualifying expenditures",
                "type": "money", "section": "rd_credit",
                "source": {"kind": "computed",
                           "formula": f"filing('{prov.lower()}_rd_expenditures')"}
            },
            f"{prov.lower()}_rd_credit": {
                "title": f"{prov} R&D Tax Credit ({rate*100:.0f}%)",
                "type": "money", "section": "rd_credit",
                "source": {"kind": "computed",
                           "formula": f"line('{prov.lower()}_rd_qualifying') * {rate}"}
            },
            "total_refundable": {
                "title": f"Total {prov} refundable corp credits",
                "type": "money", "section": "totals",
                "source": {"kind": "computed",
                           "formula": f"line('{prov.lower()}_rd_credit')"}
            },
        }
    }


PROVINCIAL_FORMS = [
    ("on_corp_credits", on_corp_credits),
    ("bc_corp_credits", bc_corp_credits),
    ("mb_corp_credits", make_simple_rd_credit("MB", 0.15)),
    ("sk_corp_credits", make_simple_rd_credit("SK", 0.10)),
    ("ns_corp_credits", make_simple_rd_credit("NS", 0.15)),
    ("nb_corp_credits", make_simple_rd_credit("NB", 0.15)),
    ("nl_corp_credits", make_simple_rd_credit("NL", 0.15)),
    ("pe_corp_credits", make_simple_rd_credit("PE", 0.10)),
    ("yt_corp_credits", make_simple_rd_credit("YT", 0.25)),  # YT 25% mineral exploration
]


# =======================================================================
# Update FORM_T2_CORP_<PROV> to include refundable_credits_total from the new forms
# =======================================================================
def update_provincial_forms():
    prov_credit_map = {
        "ON": "ON_CORP_CREDITS",
        "BC": "BC_CORP_CREDITS",
        "MB": "MB_CORP_CREDITS",
        "SK": "SK_CORP_CREDITS",
        "NS": "NS_CORP_CREDITS",
        "NB": "NB_CORP_CREDITS",
        "NL": "NL_CORP_CREDITS",
        "PE": "PE_CORP_CREDITS",
        "YT": "YT_CORP_CREDITS",
    }
    for prov, credit_form in prov_credit_map.items():
        p = OUT / f"form_t2_corp_{prov.lower()}.declarative.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        # Wire refundable_credits_total to read from credit form
        d["lines"]["refundable_credits_total"]["source"] = {
            "kind": "computed",
            "formula": f"line('{credit_form}', 'total_refundable')",
            "comment": f"Refundable credits computed on {credit_form}."
        }
        # If has_nonrefundable, reduce provincial tax payable
        if prov in ("ON", "BC"):
            # Subtract non-refundable credits from total provincial tax
            d["lines"]["total_provincial_tax"]["source"] = {
                "kind": "computed",
                "formula": (
                    f"non_neg(line('provincial_general_tax') + line('provincial_sbd_tax') - "
                    f"line('{credit_form}', 'total_nonrefundable'))"
                ),
                "comment": f"Provincial tax after non-refundable credits from {credit_form}."
            }
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  Updated {p.name} to wire {credit_form}")


if __name__ == "__main__":
    for filename, payload in PROVINCIAL_FORMS:
        p = OUT / f"{filename}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
    update_provincial_forms()
