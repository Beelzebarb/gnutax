"""Build advanced trust forms — close remaining gaps.

Updates:
  T3 main           — line 48 wired to FORM_T3_PROV dispatcher; AMT CF state added
  T3_SCHEDULE_12    — AMT calculation with carryforward state
  FORM_T3_PROV      — Trust provincial tax dispatcher
  FORM_T3_PROV_<X>  — Per-province trust tax (mirrors personal T1 brackets)
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_trust"


# Provinces (excluding QC which has separate provincial trust filing)
TRUST_PROV_RATES_2025 = {
    # Mirror personal T1 provincial top-bracket rates as proxy
    # Trust provincial tax is computed on retained income at the province's
    # personal-trust rate. For graduated trusts (GRE, QDT), use personal brackets.
    # For flat-rate trusts (inter vivos etc.), use the province's TOP rate.
    "ON": {"flat_rate": 0.1316, "graduated_brackets": [
        {"lower": 0, "upper": 52886, "rate": 0.0505},
        {"lower": 52886, "upper": 105775, "rate": 0.0915},
        {"lower": 105775, "upper": 150000, "rate": 0.1116},
        {"lower": 150000, "upper": 220000, "rate": 0.1216},
        {"lower": 220000, "upper": None, "rate": 0.1316},
    ]},
    "BC": {"flat_rate": 0.205, "graduated_brackets": [
        {"lower": 0, "upper": 49279, "rate": 0.0506},
        {"lower": 49279, "upper": 98560, "rate": 0.077},
        {"lower": 98560, "upper": 113158, "rate": 0.105},
        {"lower": 113158, "upper": 137407, "rate": 0.1229},
        {"lower": 137407, "upper": 186306, "rate": 0.147},
        {"lower": 186306, "upper": 259829, "rate": 0.168},
        {"lower": 259829, "upper": None, "rate": 0.205},
    ]},
    "AB": {"flat_rate": 0.15, "graduated_brackets": [
        {"lower": 0, "upper": 60000, "rate": 0.08},
        {"lower": 60000, "upper": 151234, "rate": 0.10},
        {"lower": 151234, "upper": 181481, "rate": 0.12},
        {"lower": 181481, "upper": 241974, "rate": 0.13},
        {"lower": 241974, "upper": 362961, "rate": 0.14},
        {"lower": 362961, "upper": None, "rate": 0.15},
    ]},
    "MB": {"flat_rate": 0.174, "graduated_brackets": [
        {"lower": 0, "upper": 47564, "rate": 0.108},
        {"lower": 47564, "upper": 101200, "rate": 0.1275},
        {"lower": 101200, "upper": None, "rate": 0.174},
    ]},
    "SK": {"flat_rate": 0.145, "graduated_brackets": [
        {"lower": 0, "upper": 53463, "rate": 0.105},
        {"lower": 53463, "upper": 152750, "rate": 0.125},
        {"lower": 152750, "upper": None, "rate": 0.145},
    ]},
    "NS": {"flat_rate": 0.21, "graduated_brackets": [
        {"lower": 0, "upper": 30507, "rate": 0.0879},
        {"lower": 30507, "upper": 61015, "rate": 0.1495},
        {"lower": 61015, "upper": 95883, "rate": 0.1667},
        {"lower": 95883, "upper": 154650, "rate": 0.175},
        {"lower": 154650, "upper": None, "rate": 0.21},
    ]},
    "NB": {"flat_rate": 0.195, "graduated_brackets": [
        {"lower": 0, "upper": 51306, "rate": 0.094},
        {"lower": 51306, "upper": 102614, "rate": 0.14},
        {"lower": 102614, "upper": 190060, "rate": 0.16},
        {"lower": 190060, "upper": None, "rate": 0.195},
    ]},
    "NL": {"flat_rate": 0.218, "graduated_brackets": [
        {"lower": 0, "upper": 44192, "rate": 0.087},
        {"lower": 44192, "upper": 88382, "rate": 0.145},
        {"lower": 88382, "upper": 157792, "rate": 0.158},
        {"lower": 157792, "upper": 220910, "rate": 0.178},
        {"lower": 220910, "upper": 282214, "rate": 0.198},
        {"lower": 282214, "upper": 564429, "rate": 0.208},
        {"lower": 564429, "upper": 1128858, "rate": 0.213},
        {"lower": 1128858, "upper": None, "rate": 0.218},
    ]},
    "PE": {"flat_rate": 0.1875, "graduated_brackets": [
        {"lower": 0, "upper": 33328, "rate": 0.095},
        {"lower": 33328, "upper": 64656, "rate": 0.1347},
        {"lower": 64656, "upper": 105000, "rate": 0.166},
        {"lower": 105000, "upper": 140000, "rate": 0.1762},
        {"lower": 140000, "upper": None, "rate": 0.1875},
    ]},
    "YT": {"flat_rate": 0.15, "graduated_brackets": [
        {"lower": 0, "upper": 57375, "rate": 0.064},
        {"lower": 57375, "upper": 114750, "rate": 0.09},
        {"lower": 114750, "upper": 177882, "rate": 0.109},
        {"lower": 177882, "upper": 500000, "rate": 0.128},
        {"lower": 500000, "upper": None, "rate": 0.15},
    ]},
    "NT": {"flat_rate": 0.1405, "graduated_brackets": [
        {"lower": 0, "upper": 51964, "rate": 0.059},
        {"lower": 51964, "upper": 103930, "rate": 0.086},
        {"lower": 103930, "upper": 168967, "rate": 0.122},
        {"lower": 168967, "upper": None, "rate": 0.1405},
    ]},
    "NU": {"flat_rate": 0.115, "graduated_brackets": [
        {"lower": 0, "upper": 54707, "rate": 0.04},
        {"lower": 54707, "upper": 109413, "rate": 0.07},
        {"lower": 109413, "upper": 177881, "rate": 0.09},
        {"lower": 177881, "upper": None, "rate": 0.115},
    ]},
    "QC": {"flat_rate": 0.2575, "graduated_brackets": [
        # QC trusts file separately — provided here for completeness
        {"lower": 0, "upper": 53255, "rate": 0.14},
        {"lower": 53255, "upper": 106495, "rate": 0.19},
        {"lower": 106495, "upper": 129590, "rate": 0.24},
        {"lower": 129590, "upper": None, "rate": 0.2575},
    ]},
}


def make_trust_provincial(prov_code: str, brackets: list, flat_rate: float) -> dict:
    """Build a provincial trust tax form."""
    return {
        "form_code": f"FORM_T3_PROV_{prov_code}",
        "title": f"Provincial Trust Tax — {prov_code}",
        "form_type": "provincial_trust",
        "feeds_form": "T3",
        "applicable_years": list(range(2018, 2027)),
        "eligibility": {"province": prov_code},
        "lines": {
            "uses_graduated_rates": {"title": "Trust uses graduated rates?",
                                     "type": "boolean", "section": "calc",
                                     "source": {"kind": "computed",
                                                "formula": "line('T3', 'uses_graduated_rates_proxy')"}},
            "tax_at_graduated": {"title": f"{prov_code} tax at graduated brackets",
                                 "type": "money", "section": "calc",
                                 "source": {"kind": "computed",
                                            "formula": f"apply_brackets(line('T3', 30), {json.dumps(brackets)})"}},
            "tax_at_flat": {"title": f"{prov_code} tax at top-bracket flat rate ({flat_rate*100:.2f}%)",
                            "type": "money", "section": "calc",
                            "source": {"kind": "computed",
                                       "formula": f"line('T3', 30) * {flat_rate}"}},
            "provincial_tax": {"title": f"{prov_code} provincial trust tax",
                               "type": "money", "section": "output",
                               "source": {"kind": "computed",
                                          "formula": "if_else(line('uses_graduated_rates'), line('tax_at_graduated'), line('tax_at_flat'))"}},
        }
    }


# Dispatcher
trust_dispatcher = {
    "form_code": "FORM_T3_PROV",
    "title": "Provincial Trust Tax — dispatcher",
    "form_type": "provincial_trust_dispatcher",
    "feeds_form": "T3",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "provincial_tax": {"title": "Provincial trust tax (province-specific)",
                           "type": "money", "section": "output",
                           "source": {"kind": "computed",
                                      "formula": (
                                          "if_else(filing('province') == 'ON', line('FORM_T3_PROV_ON', 'provincial_tax'), "
                                          "if_else(filing('province') == 'BC', line('FORM_T3_PROV_BC', 'provincial_tax'), "
                                          "if_else(filing('province') == 'AB', line('FORM_T3_PROV_AB', 'provincial_tax'), "
                                          "if_else(filing('province') == 'MB', line('FORM_T3_PROV_MB', 'provincial_tax'), "
                                          "if_else(filing('province') == 'SK', line('FORM_T3_PROV_SK', 'provincial_tax'), "
                                          "if_else(filing('province') == 'NS', line('FORM_T3_PROV_NS', 'provincial_tax'), "
                                          "if_else(filing('province') == 'NB', line('FORM_T3_PROV_NB', 'provincial_tax'), "
                                          "if_else(filing('province') == 'NL', line('FORM_T3_PROV_NL', 'provincial_tax'), "
                                          "if_else(filing('province') == 'PE', line('FORM_T3_PROV_PE', 'provincial_tax'), "
                                          "if_else(filing('province') == 'YT', line('FORM_T3_PROV_YT', 'provincial_tax'), "
                                          "if_else(filing('province') == 'NT', line('FORM_T3_PROV_NT', 'provincial_tax'), "
                                          "if_else(filing('province') == 'NU', line('FORM_T3_PROV_NU', 'provincial_tax'), "
                                          "if_else(filing('province') == 'QC', line('FORM_T3_PROV_QC', 'provincial_tax'), "
                                          "0)))))))))))))"
                                      )}}
    }
}


# T3 main updated to use provincial dispatcher and helper line for graduated check
def update_t3_main():
    p = OUT / "t3.declarative.json"
    d = json.loads(p.read_text(encoding="utf-8"))

    # Add helper line for "uses graduated rates" check (used by both Sch 11 and prov forms)
    d["lines"]["uses_graduated_rates_proxy"] = {
        "title": "Trust uses graduated rates? (1 if GRE or QDT, else 0)",
        "type": "boolean", "section": "calc",
        "source": {"kind": "computed",
                   "formula": "if_else(line('trust_type') == 2, 1, if_else(line('trust_type') == 4, 1, 0))"}
    }

    # Replace line 48 to use FORM_T3_PROV
    d["lines"]["48"]["source"] = {
        "kind": "computed",
        "formula": "line('FORM_T3_PROV', 'provincial_tax')",
        "comment": "Provincial trust tax computed via FORM_T3_PROV dispatcher to province-specific form."
    }

    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Patched T3 main: line 48 uses FORM_T3_PROV; added uses_graduated_rates_proxy")


# T3 Schedule 11 updated to use the proxy line (avoids referring to filing/T3 directly)
def update_t3_sch_11():
    p = OUT / "t3_schedule_11.declarative.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["lines"]["uses_graduated_rates"]["source"] = {
        "kind": "computed",
        "formula": "line('T3', 'uses_graduated_rates_proxy')"
    }
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Patched T3 Sch 11: uses graduated_rates_proxy")


# Schedule 12 (AMT) — add carryforward state
def update_t3_sch_12():
    p = OUT / "t3_schedule_12.declarative.json"
    sch_12 = {
        "form_code": "T3_SCHEDULE_12",
        "title": "T3 Schedule 12 — Minimum Tax (AMT)",
        "form_type": "trust_schedule",
        "feeds_form": "T3",
        "applicable_years": list(range(2018, 2027)),
        "lines": {
            "amt_taxable_income": {"title": "AMT-adjusted taxable income",
                                   "type": "money", "section": "amt_calc",
                                   "source": {"kind": "computed",
                                              "formula": "line('T3', 30) + line('T3', '01')",
                                              "comment": "Add back 50% non-taxable cap gains as preference."}},
            "amt_exemption": {"title": "AMT exemption ($173,205 for 2025+)",
                              "type": "money", "section": "amt_calc",
                              "source": {"kind": "computed",
                                         "formula": "173205"}},
            "amt_calculated": {"title": "AMT (20.5% × excess over exemption)",
                               "type": "money", "section": "amt_calc",
                               "source": {"kind": "computed",
                                          "formula": "non_neg((line('amt_taxable_income') - line('amt_exemption')) * 0.205)"}},
            "regular_tax": {"title": "Regular trust tax (T3.47)",
                            "type": "money", "section": "amt_calc",
                            "source": {"kind": "computed",
                                       "formula": "line('T3', 47)"}},
            "amt_excess_over_regular": {"title": "AMT excess (eligible for CF)",
                                        "type": "money", "section": "amt_calc",
                                        "source": {"kind": "computed",
                                                   "formula": "non_neg(line('amt_calculated') - line('regular_tax'))"}},
            # Carryforward state
            "amt_cf_open": {"title": "Opening AMT carryforward",
                            "type": "money", "section": "carryforward",
                            "source": {"kind": "computed",
                                       "formula": "state('trust_amt_cf')"}},
            "amt_recovery": {"title": "AMT recovery this year (lesser of CF or regular - AMT)",
                             "type": "money", "section": "carryforward",
                             "source": {"kind": "computed",
                                        "formula": "min(line('amt_cf_open'), non_neg(line('regular_tax') - line('amt_calculated')))",
                                        "comment": "ITA s.120.2 parallel for trusts. Recovery only when regular tax exceeds AMT."}},
            "close_amt_cf": {"title": "Closing AMT CF",
                             "type": "money", "section": "carryforward",
                             "state_out_key": "trust_amt_cf",
                             "source": {"kind": "computed",
                                        "formula": "non_neg(line('amt_cf_open') + line('amt_excess_over_regular') - line('amt_recovery'))"}},
        }
    }
    p.write_text(json.dumps(sch_12, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Rewrote T3 Sch 12 with AMT carryforward")


if __name__ == "__main__":
    # Build provincial forms for all 13 jurisdictions
    for prov, rates in TRUST_PROV_RATES_2025.items():
        f = make_trust_provincial(prov, rates["graduated_brackets"], rates["flat_rate"])
        p = OUT / f"form_t3_prov_{prov.lower()}.declarative.json"
        p.write_text(json.dumps(f, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}")

    # Dispatcher
    p = OUT / "form_t3_prov.declarative.json"
    p.write_text(json.dumps(trust_dispatcher, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {p.name}")

    # Update existing T3 main + Sch 11
    update_t3_main()
    update_t3_sch_11()
    update_t3_sch_12()
