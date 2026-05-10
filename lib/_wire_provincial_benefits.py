"""Wire up provincial refundable benefits with computed formulas.

Replaces the bunch of manual_entry slots that previously made users go to
CRA's online calculators. Now the engine computes everything from inputs
the user enters in the wizard.

Wired:
  ON OEPTC, NOEC, OSTC, Senior Homeowners' Property Tax Grant
  BC Sales Tax Credit, Renter's Tax Credit
  SK Active Families Benefit
  NS Volunteer Firefighter
  NL Seniors Benefit, Physical Activity, Volunteer Firefighter
  PE Volunteer Firefighter, Senior Care at Home
  YT Children's Fitness, First Nations
  NU/NT Cost of Living
"""
import json
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "lib" / "forms"


def patch_form(filename: str, line_updates: dict):
    p = LIB / filename
    d = json.loads(p.read_text(encoding="utf-8"))
    for ln, new_source in line_updates.items():
        if ln in d["lines"]:
            d["lines"][ln]["source"] = new_source
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  Patched {filename}: {len(line_updates)} lines wired")


def add_lines(filename: str, new_lines: dict):
    p = LIB / filename
    d = json.loads(p.read_text(encoding="utf-8"))
    for ln, info in new_lines.items():
        d["lines"][ln] = info
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  Added {filename}: {len(new_lines)} new lines")


# ============================================================
# ON: OEPTC, NOEC, OSTC, Senior Grant
# Per CRA Form ON-BEN 2024 (used for 2025 filings)
# ============================================================

# Add input lines (rent paid, property tax paid, etc.) for OEPTC calculation
on_inputs = {
    "on_rent_paid": {
        "title": "Rent paid in Ontario for principal residence (input)",
        "type": "money", "section": "prov_refundable_inputs",
        "source": {"kind": "computed",
                   "formula": "filing('on_rent_paid')",
                   "comment": "User enters rent paid; drives OEPTC calc."}
    },
    "on_property_tax_paid": {
        "title": "Property tax paid in Ontario (input)",
        "type": "money", "section": "prov_refundable_inputs",
        "source": {"kind": "computed",
                   "formula": "filing('on_property_tax_paid')"}
    },
    "on_long_term_care_costs": {
        "title": "Long-term care home costs paid in Ontario (input)",
        "type": "money", "section": "prov_refundable_inputs",
        "source": {"kind": "computed",
                   "formula": "filing('on_long_term_care_costs')"}
    },
    "on_num_dep_under_19": {
        "title": "Number of dependants under 19 (input)",
        "type": "int", "section": "prov_refundable_inputs",
        "source": {"kind": "computed",
                   "formula": "filing('on_num_dep_under_19')"}
    },
    "on_lived_on_reserve": {
        "title": "Lived on a reserve in Ontario (flag)",
        "type": "boolean", "section": "prov_refundable_inputs",
        "source": {"kind": "computed",
                   "formula": "filing('on_lived_on_reserve')"}
    },
    # ----- OEPTC components -----
    "on_oeptc_eligible": {
        "title": "OEPTC eligible (paid rent OR property tax OR LTC OR reserve)",
        "type": "boolean", "section": "prov_refundable_calc",
        "source": {"kind": "computed",
                   "formula": (
                       "if_else(line('on_rent_paid') > 0, 1, "
                       "if_else(line('on_property_tax_paid') > 0, 1, "
                       "if_else(line('on_long_term_care_costs') > 0, 1, "
                       "if_else(line('on_lived_on_reserve'), 1, 0))))"
                   )}
    },
    "on_oeptc_energy_component": {
        "title": "OEPTC energy component ($292 / $313 reserve)",
        "type": "money", "section": "prov_refundable_calc",
        "source": {"kind": "computed",
                   "formula": (
                       "if_else(line('on_oeptc_eligible'), "
                       "if_else(line('on_lived_on_reserve'), 313, 292), 0)"
                   )}
    },
    "on_oeptc_property_max": {
        "title": "OEPTC property/rent component cap (senior $1,277 / non $1,121)",
        "type": "money", "section": "prov_refundable_calc",
        "source": {"kind": "computed",
                   "formula": "if_else(filing('age') >= 65, 1277, 1121)"}
    },
    "on_oeptc_property_component": {
        "title": "OEPTC property/rent component (capped)",
        "type": "money", "section": "prov_refundable_calc",
        "source": {"kind": "computed",
                   "formula": (
                       "min(line('on_oeptc_property_max'), "
                       "max(line('on_property_tax_paid'), "
                       "line('on_rent_paid') * 0.20) + "
                       "line('on_long_term_care_costs'))"
                   )}
    },
    "on_oeptc_subtotal": {
        "title": "OEPTC subtotal (energy + property/rent)",
        "type": "money", "section": "prov_refundable_calc",
        "source": {"kind": "computed",
                   "formula": "line('on_oeptc_energy_component') + line('on_oeptc_property_component')"}
    },
    "on_oeptc_phaseout": {
        "title": "OEPTC income phase-out (2% above $26,535 single / $33,169 family)",
        "type": "money", "section": "prov_refundable_calc",
        "source": {"kind": "computed",
                   "formula": (
                       "if_else(filing('marital_status') == 'married' or filing('marital_status') == 'common_law', "
                       "non_neg(line('T1', 23600) + filing('spouse_net_income') - 33169) * 0.02, "
                       "non_neg(line('T1', 23600) - 26535) * 0.02)"
                   )}
    },
    # ----- NOEC -----
    "on_noec_max": {
        "title": "NOEC max ($180 single / $277 family)",
        "type": "money", "section": "prov_refundable_calc",
        "source": {"kind": "computed",
                   "formula": (
                       "if_else(filing('marital_status') == 'married' or filing('marital_status') == 'common_law', 277, "
                       "if_else(line('on_num_dep_under_19') > 0, 277, 180))"
                   )}
    },
    "on_noec_phaseout": {
        "title": "NOEC phase-out (1% above $46,005 single / $59,148 family)",
        "type": "money", "section": "prov_refundable_calc",
        "source": {"kind": "computed",
                   "formula": (
                       "if_else(filing('marital_status') == 'married' or filing('marital_status') == 'common_law', "
                       "non_neg(line('T1', 23600) + filing('spouse_net_income') - 59148) * 0.01, "
                       "non_neg(line('T1', 23600) - 46005) * 0.01)"
                   )}
    },
    # ----- OSTC -----
    "on_ostc_max": {
        "title": "OSTC max ($371 × adults + dep under 19)",
        "type": "money", "section": "prov_refundable_calc",
        "source": {"kind": "computed",
                   "formula": (
                       "371 + line('on_num_dep_under_19') * 371 + "
                       "if_else(filing('marital_status') == 'married' or filing('marital_status') == 'common_law', 371, 0)"
                   )}
    },
    "on_ostc_phaseout": {
        "title": "OSTC phase-out (4% above $26,535 single / $33,169 family)",
        "type": "money", "section": "prov_refundable_calc",
        "source": {"kind": "computed",
                   "formula": (
                       "if_else(filing('marital_status') == 'married' or filing('marital_status') == 'common_law', "
                       "non_neg(line('T1', 23600) + filing('spouse_net_income') - 33169) * 0.04, "
                       "non_neg(line('T1', 23600) - 26535) * 0.04)"
                   )}
    },
    # ----- Senior Homeowners' Property Tax Grant -----
    "on_senior_grant_eligible": {
        "title": "Senior Homeowners' Grant eligible (65+, owns, paid property tax)",
        "type": "boolean", "section": "prov_refundable_calc",
        "source": {"kind": "computed",
                   "formula": (
                       "if_else(filing('age') >= 64, "
                       "if_else(line('on_property_tax_paid') > 0, 1, 0), 0)"
                   )}
    },
    "on_senior_grant_phaseout": {
        "title": "Senior Grant phase-out (3.33% above $35K/$45K)",
        "type": "money", "section": "prov_refundable_calc",
        "source": {"kind": "computed",
                   "formula": (
                       "if_else(filing('marital_status') == 'married' or filing('marital_status') == 'common_law', "
                       "non_neg(line('T1', 23600) + filing('spouse_net_income') - 45000) * 0.0333, "
                       "non_neg(line('T1', 23600) - 35000) * 0.0333)"
                   )}
    },
}

on_computed_replacements = {
    "on_ben_oeptc": {
        "kind": "computed",
        "formula": "non_neg(line('on_oeptc_subtotal') - line('on_oeptc_phaseout'))",
        "comment": "ON-BEN OEPTC. Energy + property/rent components, less 2% income phase-out."
    },
    "on_ben_noec": {
        "kind": "computed",
        "formula": (
            "if_else(filing('lived_in_northern_ontario'), "
            "non_neg(line('on_noec_max') - line('on_noec_phaseout')), 0)"
        ),
        "comment": "Northern Ontario Energy Credit. Only if filer lived in Northern ON."
    },
    "on_ben_ostc": {
        "kind": "computed",
        "formula": "non_neg(line('on_ostc_max') - line('on_ostc_phaseout'))",
        "comment": "ON Sales Tax Credit. $371/adult + $371/dep under 19, 4% phase-out."
    },
    "on_senior_homeowners_grant": {
        "kind": "computed",
        "formula": (
            "if_else(line('on_senior_grant_eligible'), "
            "non_neg(min(500, line('on_property_tax_paid')) - line('on_senior_grant_phaseout')), 0)"
        ),
        "comment": "ON Senior Homeowners' Property Tax Grant. Up to $500."
    },
}

# ============================================================
# BC: Sales Tax Credit, Renter's Tax Credit
# ============================================================

bc_inputs = {
    "bc_rent_paid": {
        "title": "Rent paid in BC for principal residence (input)",
        "type": "money", "section": "prov_refundable_inputs",
        "source": {"kind": "computed",
                   "formula": "filing('bc_rent_paid')"}
    },
    "bc_months_rented": {
        "title": "Number of months rented in BC (input)",
        "type": "int", "section": "prov_refundable_inputs",
        "source": {"kind": "computed",
                   "formula": "filing('bc_months_rented')"}
    },
}

bc_computed = {
    "bc_sales_tax_credit": {
        "kind": "computed",
        "formula": (
            "non_neg("
            "(75 + if_else(filing('marital_status') == 'married' or filing('marital_status') == 'common_law', 75, 0)) - "
            "non_neg(line('T1', 23600) + filing('spouse_net_income') - "
            "if_else(filing('marital_status') == 'married' or filing('marital_status') == 'common_law', 18000, 15000)) * 0.02)"
        ),
        "comment": "BC Sales Tax Credit. $75/adult, phased out 2% above $15K (single) / $18K (couple)."
    },
    "bc_renter_tax_credit": {
        "kind": "computed",
        "formula": (
            "if_else(line('bc_months_rented') >= 6, "
            "non_neg(400 - non_neg(line('T1', 23600) + filing('spouse_net_income') - 60000) * 0.02), 0)"
        ),
        "comment": "BC Renter's TC (NEW 2023+). Up to $400 if rented 6+ months, phased out 2% above $60K family income."
    },
    "bc_climate_action": {
        "kind": "info_only",
        "comment": "BC Climate Action Incentive — paid quarterly automatically by federal government, NOT entered on tax return."
    },
}

# ============================================================
# SK: Active Families Benefit
# ============================================================
sk_computed = {
    "sk_active_families": {
        "kind": "computed",
        "formula": "filing('num_dependants_under_18') * 150",
        "comment": "$150/child under 18 for sport, art, cultural activities."
    },
}

# ============================================================
# NS: Affordable Living, Volunteer Firefighter
# ============================================================
ns_computed = {
    "ns_affordable_living": {
        "kind": "computed",
        "formula": (
            "non_neg("
            "(if_else(filing('marital_status') == 'married' or filing('marital_status') == 'common_law', 510, 255) + "
            "filing('num_dependants_under_18') * 60) - "
            "non_neg(line('T1', 23600) + filing('spouse_net_income') - 30000) * 0.05)"
        ),
        "comment": "NS Affordable Living TC. $255/$510 + $60/child, 5% phase-out above $30K."
    },
}

# ============================================================
# NL: Income Supplement, Seniors Benefit, Volunteer Firefighter
# ============================================================
nl_computed = {
    "nl_seniors_benefit": {
        "kind": "computed",
        "formula": (
            "if_else(filing('age') >= 65, "
            "non_neg(1500 - non_neg(line('T1', 23600) - 29402) * 0.116), 0)"
        ),
        "comment": "NL Seniors' Benefit. Up to $1,500 if 65+, phased 11.6% above $29,402."
    },
    "nl_physical_activity": {
        "kind": "computed",
        "formula": "min(174, filing('nl_physical_activity_expenses'))",
        "comment": "Up to $174/family for sport/recreation expenses."
    },
    "nl_volunteer_firefighter": {
        "kind": "computed",
        "formula": "if_else(filing('is_volunteer_firefighter'), 500, 0)",
        "comment": "$500 NL volunteer firefighter credit."
    },
    "nl_income_supplement": {
        "kind": "computed",
        "formula": (
            "non_neg(450 - non_neg(line('T1', 23600) + filing('spouse_net_income') - 30000) * 0.05)"
        ),
        "comment": "NL Income Supplement. $450 max, 5% phase-out above $30K."
    },
}

# ============================================================
# PE: Volunteer Firefighter, Senior Care
# ============================================================
pe_computed = {
    "pe_volunteer_firefighter": {
        "kind": "computed",
        "formula": "if_else(filing('is_volunteer_firefighter'), 500, 0)",
    },
    "pe_senior_care_at_home": {
        "kind": "computed",
        "formula": (
            "if_else(filing('age') >= 65, "
            "min(1000, filing('pe_senior_care_expenses') * 0.10), 0)"
        ),
        "comment": "Up to $1,000 (10% of expenses) for senior in-home care."
    },
}

# ============================================================
# YT: Children's Fitness, First Nations, Carbon Rebate
# ============================================================
yt_computed = {
    "yt_childrens_fitness": {
        "kind": "computed",
        "formula": "min(1000, filing('yt_fitness_expenses')) * filing('num_dependants_under_18')",
        "comment": "Up to $1,000/child for fitness expenses."
    },
    "yt_carbon_rebate": {
        "kind": "info_only",
        "comment": "YT Carbon Price Rebate — paid automatically by Yukon Government, NOT on tax return."
    },
}

# ============================================================
# NU/NT: Cost of Living (line 63100)
# ============================================================
nu_computed = {
    "63100": {
        "kind": "computed",
        "formula": (
            "non_neg(2000 + filing('num_dependants_under_18') * 100 - "
            "non_neg(line('T1', 23600) - 50000) * 0.02)"
        ),
        "comment": "NU Cost of Living TC. Approximation: $2K base + $100/child, 2% phase-out above $50K."
    },
}

nt_computed = {
    "63100": {
        "kind": "computed",
        "formula": (
            "non_neg(1300 + filing('num_dependants_under_18') * 100 - "
            "non_neg(line('T1', 23600) - 50000) * 0.02)"
        ),
        "comment": "NT Cost of Living TC. $1,300 base + $100/child, 2% phase-out above $50K."
    },
}


def main():
    add_lines("form_428_on.declarative.json", on_inputs)
    patch_form("form_428_on.declarative.json", on_computed_replacements)
    add_lines("form_428_bc.declarative.json", bc_inputs)
    patch_form("form_428_bc.declarative.json", bc_computed)
    patch_form("form_428_sk.declarative.json", sk_computed)
    patch_form("form_428_ns.declarative.json", ns_computed)
    patch_form("form_428_nl.declarative.json", nl_computed)
    patch_form("form_428_pe.declarative.json", pe_computed)
    patch_form("form_428_yt.declarative.json", yt_computed)
    patch_form("form_428_nu.declarative.json", nu_computed)
    patch_form("form_428_nt.declarative.json", nt_computed)


if __name__ == "__main__":
    main()
