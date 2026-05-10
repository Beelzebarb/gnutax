"""Provincial film tax credits + QC R&D wage credit + NU/NT corp credits.

ON film/TV credits:
  - Cdn Film/TV Production TC (OFTTC): 35% of eligible labour
  - Computer Animation/Special Effects (OCASE): 18%
  - Production Services TC (OPSTC): 21.5% of qualifying production costs
  - Interactive Digital Media TC (OIDMTC): 35-40%
  - Book Publishing TC (OBPTC): 30%

BC film credits:
  - Film Tax Credit (BCFTC): basic 35% of eligible labour
  - Production Services TC (PSTC): 28% of qualifying labour
  - Digital Animation/VFX TC (DAVE): 16% additional
  - Interactive Digital Media TC (IDMTC): 17.5%

QC film credits:
  - Cdn Film/TV TC (CO-1029.8.34): 28-40% of eligible labour
  - Production Services TC (CO-1029.8.35): 20% of qualifying production costs

QC R&D wage:
  - CO-1029.7: R&D wage tax credit (replaces SRED PMD); 14-30% on labour

NU/NT credits:
  - Risk Capital Investment TC: 15-30% on qualifying investments
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


# =======================================================================
# ON Film + Digital Media credits (extends ON_CORP_CREDITS)
# =======================================================================
on_film_credits = {
    "form_code": "ON_FILM_CREDITS",
    "title": "Ontario Film and Digital Media Tax Credits",
    "form_type": "provincial_corp_credit",
    "feeds_form": "FORM_T2_CORP_ON",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # OFTTC: Ontario Film and Television Tax Credit (35% labour)
        "ofttc_eligible_labour": {"title": "OFTTC eligible labour expenditure",
                                    "type": "money", "section": "film",
                                    "source": {"kind": "computed",
                                               "formula": "filing('on_ofttc_labour')"}},
        "ofttc_credit": {"title": "OFTTC credit (35% × eligible labour)",
                          "type": "money", "section": "film",
                          "source": {"kind": "computed",
                                     "formula": "line('ofttc_eligible_labour') * 0.35"}},
        # OPSTC: Production Services Tax Credit (21.5% × eligible production cost)
        "opstc_eligible_costs": {"title": "OPSTC eligible production costs",
                                   "type": "money", "section": "film",
                                   "source": {"kind": "computed",
                                              "formula": "filing('on_opstc_eligible_costs')"}},
        "opstc_credit": {"title": "OPSTC credit (21.5% × costs)",
                          "type": "money", "section": "film",
                          "source": {"kind": "computed",
                                     "formula": "line('opstc_eligible_costs') * 0.215"}},
        # OCASE: Computer Animation and Special Effects (18% × labour)
        "ocase_credit": {"title": "OCASE credit (18% × eligible labour)",
                          "type": "money", "section": "film",
                          "source": {"kind": "computed",
                                     "formula": "filing('on_ocase_labour') * 0.18"}},
        # OIDMTC: Interactive Digital Media (35% spec/40% in some bands)
        "oidmtc_credit": {"title": "OIDMTC credit (35% × eligible labour)",
                           "type": "money", "section": "film",
                           "source": {"kind": "computed",
                                      "formula": "filing('on_oidmtc_labour') * 0.35"}},
        # OBPTC: Book Publishing (30% × eligible costs)
        "obptc_credit": {"title": "OBPTC book publishing TC (30%)",
                          "type": "money", "section": "film",
                          "source": {"kind": "computed",
                                     "formula": "filing('on_obptc_eligible') * 0.30"}},
        # Total
        "total_film_credits": {"title": "Total ON film/digital media credits",
                                "type": "money", "section": "totals",
                                "source": {"kind": "computed",
                                           "formula": (
                                               "line('ofttc_credit') + line('opstc_credit') + "
                                               "line('ocase_credit') + line('oidmtc_credit') + "
                                               "line('obptc_credit')"
                                           )}},
    }
}


# =======================================================================
# BC Film + Digital Media credits
# =======================================================================
bc_film_credits = {
    "form_code": "BC_FILM_CREDITS",
    "title": "British Columbia Film and Digital Media Tax Credits",
    "form_type": "provincial_corp_credit",
    "feeds_form": "FORM_T2_CORP_BC",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # BCFTC: Basic 35% of eligible labour
        "bcftc_eligible_labour": {"title": "BCFTC basic eligible labour",
                                    "type": "money", "section": "film",
                                    "source": {"kind": "computed",
                                               "formula": "filing('bc_bcftc_labour')"}},
        "bcftc_credit": {"title": "BCFTC basic credit (35%)",
                          "type": "money", "section": "film",
                          "source": {"kind": "computed",
                                     "formula": "line('bcftc_eligible_labour') * 0.35"}},
        # PSTC: 28% of qualifying labour
        "pstc_credit": {"title": "BC Production Services TC (28% × labour)",
                         "type": "money", "section": "film",
                         "source": {"kind": "computed",
                                    "formula": "filing('bc_pstc_labour') * 0.28"}},
        # DAVE: Digital Animation/VFX 16%
        "dave_credit": {"title": "BC DAVE credit (16% × labour)",
                         "type": "money", "section": "film",
                         "source": {"kind": "computed",
                                    "formula": "filing('bc_dave_labour') * 0.16"}},
        # IDMTC: 17.5%
        "idmtc_credit": {"title": "BC IDMTC credit (17.5%)",
                          "type": "money", "section": "film",
                          "source": {"kind": "computed",
                                     "formula": "filing('bc_idmtc_eligible') * 0.175"}},
        "total_film_credits": {"title": "Total BC film/digital media credits",
                                "type": "money", "section": "totals",
                                "source": {"kind": "computed",
                                           "formula": (
                                               "line('bcftc_credit') + line('pstc_credit') + "
                                               "line('dave_credit') + line('idmtc_credit')"
                                           )}},
    }
}


# =======================================================================
# QC R&D wage credit (CO-1029.7)
# Up to 30% of eligible R&D salary; complementary to CO-1029.8.36.SM
# =======================================================================
co_1029_7 = {
    "form_code": "CO_1029_7",
    "title": "CO-1029.7 — Quebec R&D Wage Tax Credit",
    "form_type": "co17_schedule",
    "feeds_form": "CO17",
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "QC R&D wage credit. Refundable for CCPC SMEs, partially refundable "
        "for larger corps. Replaces some PMD calculation; specific to wages."
    ),
    "lines": {
        "rd_wages_qualifying": {"title": "Qualifying R&D wages and salaries",
                                  "type": "money", "section": "input",
                                  "source": {"kind": "manual_entry"}},
        "is_qc_ccpc_sme": {"title": "QC CCPC SME?",
                            "type": "boolean", "section": "input",
                            "source": {"kind": "computed",
                                       "formula": "filing('qc_ccpc_sme')"}},
        "wage_credit_rate": {"title": "Wage credit rate (30% SME / 14% large)",
                              "type": "pct", "section": "calc",
                              "source": {"kind": "computed",
                                         "formula": "if_else(line('is_qc_ccpc_sme'), 0.30, 0.14)"}},
        "rd_wage_credit": {"title": "R&D wage tax credit",
                            "type": "money", "section": "output",
                            "source": {"kind": "computed",
                                       "formula": "line('rd_wages_qualifying') * line('wage_credit_rate')"}},
    }
}


# =======================================================================
# QC Film Production credits
# =======================================================================
qc_film_credits = {
    "form_code": "QC_FILM_CREDITS",
    "title": "Quebec Film Production Tax Credits",
    "form_type": "co17_schedule",
    "feeds_form": "CO17",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # CO-1029.8.34: Cdn Film/TV (28-40% labour)
        "qc_cdn_film_labour": {"title": "QC Cdn film eligible labour",
                                 "type": "money", "section": "film",
                                 "source": {"kind": "computed",
                                            "formula": "filing('qc_cdn_film_labour')"}},
        "qc_cdn_film_credit_rate": {"title": "Cdn film rate (28% standard / 40% French-language)",
                                      "type": "pct", "section": "film",
                                      "source": {"kind": "computed",
                                                 "formula": "if_else(filing('qc_french_language'), 0.40, 0.28)"}},
        "qc_cdn_film_credit": {"title": "QC Cdn film TC",
                                "type": "money", "section": "film",
                                "source": {"kind": "computed",
                                           "formula": "line('qc_cdn_film_labour') * line('qc_cdn_film_credit_rate')"}},
        # CO-1029.8.35: Production Services TC (20%)
        "qc_pstc_credit": {"title": "QC Production Services TC (20%)",
                            "type": "money", "section": "film",
                            "source": {"kind": "computed",
                                       "formula": "filing('qc_pstc_eligible') * 0.20"}},
        "total_qc_film_credits": {"title": "Total QC film credits",
                                    "type": "money", "section": "totals",
                                    "source": {"kind": "computed",
                                               "formula": "line('qc_cdn_film_credit') + line('qc_pstc_credit')"}},
    }
}


# =======================================================================
# NU + NT corporate credits
# =======================================================================
nu_corp_credits = {
    "form_code": "NU_CORP_CREDITS",
    "title": "Nunavut Corporate Tax Credits",
    "form_type": "provincial_corp_credit",
    "feeds_form": "FORM_T2_CORP_NU",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "nu_risk_capital_investment": {"title": "NU Risk Capital qualifying investment",
                                         "type": "money", "section": "rcitc",
                                         "source": {"kind": "computed",
                                                    "formula": "filing('nu_risk_capital_investment')"}},
        "nu_rcitc_credit": {"title": "NU Risk Capital ITC (15%)",
                              "type": "money", "section": "rcitc",
                              "source": {"kind": "computed",
                                         "formula": "line('nu_risk_capital_investment') * 0.15"}},
        "total_refundable": {"title": "Total NU refundable corp credits",
                              "type": "money", "section": "totals",
                              "source": {"kind": "computed",
                                         "formula": "line('nu_rcitc_credit')"}},
    }
}

nt_corp_credits = {
    "form_code": "NT_CORP_CREDITS",
    "title": "Northwest Territories Corporate Tax Credits",
    "form_type": "provincial_corp_credit",
    "feeds_form": "FORM_T2_CORP_NT",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "nt_risk_capital_investment": {"title": "NT Risk Capital qualifying investment",
                                         "type": "money", "section": "rcitc",
                                         "source": {"kind": "computed",
                                                    "formula": "filing('nt_risk_capital_investment')"}},
        "nt_rcitc_credit": {"title": "NT Risk Capital ITC (15%)",
                              "type": "money", "section": "rcitc",
                              "source": {"kind": "computed",
                                         "formula": "line('nt_risk_capital_investment') * 0.15"}},
        "total_refundable": {"title": "Total NT refundable corp credits",
                              "type": "money", "section": "totals",
                              "source": {"kind": "computed",
                                         "formula": "line('nt_rcitc_credit')"}},
    }
}


# =======================================================================
# Update CO17 main to include CO_1029_7 wage credit + QC_FILM_CREDITS
# Update FORM_T2_CORP_NU/NT to include refundable_credits
# =======================================================================
def update_co17():
    p = OUT / "co17.declarative.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    # Replace qc_credit_film to include both Cdn film + production services
    d["lines"]["qc_credit_film"]["source"] = {
        "kind": "computed",
        "formula": "line('QC_FILM_CREDITS', 'total_qc_film_credits')",
        "comment": "QC Cdn Film TC + Production Services TC."
    }
    # Add wage credit reference
    d["lines"]["qc_credit_wage_rd"] = {
        "title": "QC R&D wage credit (CO-1029.7)",
        "type": "money", "section": "credits",
        "source": {"kind": "computed",
                   "formula": "line('CO_1029_7', 'rd_wage_credit')"}
    }
    # Update qc_total_credits
    d["lines"]["qc_total_credits"]["source"] = {
        "kind": "computed",
        "formula": (
            "line('qc_credit_research_dev') + line('qc_credit_film') + "
            "line('qc_credit_foreign_researcher') + line('qc_credit_wage_rd')"
        )
    }
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  Updated {p.name} to wire CO-1029.7 + QC_FILM_CREDITS")


def update_provincials():
    """Wire NU and NT provincial corp forms to refundable credits."""
    for prov in ("NU", "NT"):
        p = OUT / f"form_t2_corp_{prov.lower()}.declarative.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d["lines"]["refundable_credits_total"]["source"] = {
            "kind": "computed",
            "formula": f"line('{prov}_CORP_CREDITS', 'total_refundable')"
        }
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  Updated form_t2_corp_{prov.lower()}.declarative.json to wire {prov}_CORP_CREDITS")


def update_on_bc_film():
    """Wire ON and BC main provincial forms to also include film credits."""
    for prov, film_form in (("ON", "ON_FILM_CREDITS"), ("BC", "BC_FILM_CREDITS")):
        p = OUT / f"form_t2_corp_{prov.lower()}.declarative.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        # The refundable_credits_total reads from <PROV>_CORP_CREDITS already.
        # We add film credits to it.
        existing = d["lines"]["refundable_credits_total"]["source"]["formula"]
        d["lines"]["refundable_credits_total"]["source"] = {
            "kind": "computed",
            "formula": f"{existing} + line('{film_form}', 'total_film_credits')",
            "comment": f"Includes both standard {prov}_CORP_CREDITS and {film_form}."
        }
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  Updated form_t2_corp_{prov.lower()} to also include {film_form}")


FORMS = [
    ("on_film_credits", on_film_credits),
    ("bc_film_credits", bc_film_credits),
    ("qc_film_credits", qc_film_credits),
    ("co_1029_7", co_1029_7),
    ("nu_corp_credits", nu_corp_credits),
    ("nt_corp_credits", nt_corp_credits),
]


if __name__ == "__main__":
    for filename, payload in FORMS:
        p = OUT / f"{filename}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
    update_co17()
    update_provincials()
    update_on_bc_film()
