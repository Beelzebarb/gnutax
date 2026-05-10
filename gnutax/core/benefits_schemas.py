"""Province-aware refundable benefits/credits — input + display schema.

Two kinds of fields per province:
  INPUT:    user enters a value (rent paid, property tax, etc.)
            stored as a filing flag, drives the engine's benefit calc
  COMPUTED: read-only display of the engine's computed benefit amount

The wizard panel asks for inputs and shows what the engine computes — no
more "go to CRA's online calculator" hand-off.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class BenefitInput:
    """User-entered input that drives a benefit calculation."""
    filing_key: str          # filing flag key
    label: str
    hint: str = ""
    kind: str = "money"      # "money" / "int" / "boolean"
    optional_flag: str | None = None   # only show if this filing flag is set


@dataclass
class BenefitComputed:
    """Read-only display of a benefit the engine computes."""
    engine_line: str         # line on Form_428_<PROV>
    label: str
    hint: str = ""
    optional_flag: str | None = None


@dataclass
class BenefitFlag:
    """A filing-flag checkbox driving visibility of dependent fields."""
    flag_key: str
    label: str
    hint: str = ""


# =====================================================================
# ON — OEPTC, NOEC, OSTC, Senior Homeowners' Grant, CARE, LIFT, Health Premium
# =====================================================================
ON_INPUTS = [
    BenefitInput("on_rent_paid", "Rent paid in Ontario this year",
                 "Total rent paid for your principal residence in ON. Drives OEPTC.",
                 optional_flag="paid_rent_or_property_tax"),
    BenefitInput("on_property_tax_paid", "Property tax paid in Ontario this year",
                 "Total residential property tax paid in ON.",
                 optional_flag="paid_rent_or_property_tax"),
    BenefitInput("on_long_term_care_costs", "Long-term care home costs paid in ON",
                 "If you live in a designated LTC home in ON.",
                 optional_flag="lived_in_long_term_care"),
    BenefitInput("on_num_dep_under_19", "Number of dependants under 19",
                 "Used for OSTC ($371 per dependant). Different from 'under 18'.",
                 kind="int"),
    BenefitInput("on_lived_on_reserve", "Lived on a reserve in Ontario",
                 "Bumps OEPTC energy component to $313.",
                 kind="boolean"),
    BenefitInput("on_fertility_treatment_expenses", "Fertility treatment expenses",
                 "ON Fertility Treatment Tax Credit: 25% × eligible expenses, max $5,000."),
]
ON_COMPUTED = [
    BenefitComputed("on_ben_oeptc", "OEPTC (Ontario Energy and Property Tax Credit)",
                    "Computed from rent + property tax + LTC costs, less 2% income phase-out."),
    BenefitComputed("on_ben_noec", "NOEC (Northern Ontario Energy Credit)",
                    "Only if you lived in Northern ON for the year."),
    BenefitComputed("on_ben_ostc", "OSTC (Ontario Sales Tax Credit)",
                    "$371 per adult + $371 per dependant under 19, 4% phase-out."),
    BenefitComputed("on_senior_homeowners_grant", "Senior Homeowners' Property Tax Grant",
                    "Up to $500 if 65+ and own/occupy, 3.33% phase-out."),
    BenefitComputed("on_care_credit", "Ontario CARE child-care access credit",
                    "Refundable child-care credit, rate based on family income."),
    BenefitComputed("on_fertility_credit", "ON Fertility Treatment TC",
                    "25% of fertility expenses, max $5,000."),
    BenefitComputed("lift_credit", "ON LIFT credit (Low-Income Individuals & Families)",
                    "Up to $875 for low-income workers, 5% phase-out."),
]

# =====================================================================
# BC
# =====================================================================
BC_INPUTS = [
    BenefitInput("bc_rent_paid", "Rent paid in BC this year",
                 "Drives BC Renter's Tax Credit.",
                 optional_flag="paid_rent_or_property_tax"),
    BenefitInput("bc_months_rented", "Months rented in BC",
                 "Need 6+ months for the renter's credit.",
                 kind="int",
                 optional_flag="paid_rent_or_property_tax"),
]
BC_COMPUTED = [
    BenefitComputed("bc_sales_tax_credit", "BC Sales Tax Credit",
                    "$75 per adult, 2% phase-out above $15K (single) / $18K (couple)."),
    BenefitComputed("bc_renter_tax_credit", "BC Renter's Tax Credit",
                    "Up to $400 if rented 6+ months, 2% phase-out above $60K family income."),
]

# =====================================================================
# AB / QC
# =====================================================================
AB_INPUTS, AB_COMPUTED = [], []  # No provincial refundables
QC_INPUTS, QC_COMPUTED = [], []  # Filed separately via TP-1

# =====================================================================
# MB
# =====================================================================
MB_INPUTS = [
    BenefitInput("mb_rent_paid", "Rent paid in Manitoba",
                 optional_flag="paid_rent_or_property_tax"),
    BenefitInput("mb_rental_months", "Months rented in MB", kind="int",
                 optional_flag="paid_rent_or_property_tax"),
    BenefitInput("mb_property_tax", "Property tax paid in MB"),
]
MB_COMPUTED = [
    BenefitComputed("mb_renter_credit", "MB Renter's Affordability Credit"),
    BenefitComputed("mb_education_property", "MB Education Property Tax Credit"),
    BenefitComputed("mb_family_tax_benefit", "MB Family Tax Benefit"),
]

# =====================================================================
# SK
# =====================================================================
SK_INPUTS = []  # Active families uses num_dependants_under_18 already in personal
SK_COMPUTED = [
    BenefitComputed("sk_active_families", "SK Active Families Benefit",
                    "$150 per child under 18 for sport/art/cultural activities.",
                    optional_flag="num_dependants_under_18"),
]

# =====================================================================
# NS
# =====================================================================
NS_INPUTS = []
NS_COMPUTED = [
    BenefitComputed("ns_affordable_living", "NS Affordable Living Tax Credit",
                    "$255 single / $510 family + $60 per dependant, 5% phase-out."),
]

# =====================================================================
# NL
# =====================================================================
NL_INPUTS = [
    BenefitInput("nl_physical_activity_expenses", "NL physical activity expenses",
                 "Sport/recreation expenses for family. Up to $174 credit."),
]
NL_COMPUTED = [
    BenefitComputed("nl_seniors_benefit", "NL Seniors' Benefit",
                    "Up to $1,500 if 65+, phase-out starts $29,402.",
                    optional_flag="senior"),
    BenefitComputed("nl_physical_activity", "NL Physical Activity TC"),
    BenefitComputed("nl_volunteer_firefighter", "NL Volunteer Firefighter Credit",
                    optional_flag="is_volunteer_firefighter"),
    BenefitComputed("nl_income_supplement", "NL Income Supplement"),
]

# =====================================================================
# PE
# =====================================================================
PE_INPUTS = [
    BenefitInput("pe_senior_care_expenses", "PE in-home senior care expenses",
                 optional_flag="senior"),
]
PE_COMPUTED = [
    BenefitComputed("pe_senior_care_at_home", "PE Senior Care at Home Credit",
                    "10% of expenses, max $1,000.",
                    optional_flag="senior"),
    BenefitComputed("pe_volunteer_firefighter", "PE Volunteer Firefighter Credit",
                    optional_flag="is_volunteer_firefighter"),
]

# =====================================================================
# YT
# =====================================================================
YT_INPUTS = [
    BenefitInput("yt_fitness_expenses", "YT children's fitness expenses",
                 "Per-child fitness expenses, up to $1,000 each."),
]
YT_COMPUTED = [
    BenefitComputed("yt_childrens_fitness", "YT Children's Fitness Credit",
                    optional_flag="num_dependants_under_18"),
]

# =====================================================================
# NU / NT
# =====================================================================
NU_INPUTS, NT_INPUTS = [], []
NU_COMPUTED = [
    BenefitComputed("63100", "NU Cost of Living Tax Credit",
                    "Auto-computed from net income + dependants."),
]
NT_COMPUTED = [
    BenefitComputed("63100", "NT Cost of Living Tax Credit",
                    "Auto-computed from net income + dependants."),
]

# =====================================================================
# NB
# =====================================================================
NB_INPUTS, NB_COMPUTED = [], []


PROVINCE_INPUTS: dict[str, list[BenefitInput]] = {
    "ON": ON_INPUTS, "BC": BC_INPUTS, "AB": AB_INPUTS, "QC": QC_INPUTS,
    "MB": MB_INPUTS, "SK": SK_INPUTS, "NS": NS_INPUTS, "NB": NB_INPUTS,
    "NL": NL_INPUTS, "PE": PE_INPUTS, "YT": YT_INPUTS, "NT": NT_INPUTS,
    "NU": NU_INPUTS,
}
PROVINCE_COMPUTED: dict[str, list[BenefitComputed]] = {
    "ON": ON_COMPUTED, "BC": BC_COMPUTED, "AB": AB_COMPUTED, "QC": QC_COMPUTED,
    "MB": MB_COMPUTED, "SK": SK_COMPUTED, "NS": NS_COMPUTED, "NB": NB_COMPUTED,
    "NL": NL_COMPUTED, "PE": PE_COMPUTED, "YT": YT_COMPUTED, "NT": NT_COMPUTED,
    "NU": NU_COMPUTED,
}


# Filing-flag checkboxes driving optional_flag visibility
FILING_FLAGS = [
    BenefitFlag("paid_rent_or_property_tax",
                "I paid rent or property tax in this tax year",
                "Drives OEPTC / BC Renter / MB rent-property credits."),
    BenefitFlag("lived_in_northern_ontario",
                "I lived in Northern Ontario for the year",
                "Required for NOEC. Northern districts: Algoma, Cochrane, Kenora, Manitoulin, Nipissing, Parry Sound, Rainy River, Sudbury, Thunder Bay, Timiskaming."),
    BenefitFlag("lived_in_long_term_care",
                "I lived in a long-term care home",
                "Allows full LTC costs to count toward OEPTC."),
    BenefitFlag("senior_property_owner",
                "I'm a senior who owns my home",
                "ON Senior Homeowners' Grant / BC Seniors Home Reno."),
    BenefitFlag("senior", "I'm 65 or older", ""),
    BenefitFlag("has_child_care_expenses",
                "I paid licensed child-care expenses",
                "ON CARE / federal T778."),
    BenefitFlag("is_volunteer_firefighter",
                "I'm an active volunteer firefighter or SAR volunteer",
                "Federal line 31220 + most provincial volunteer credits."),
    BenefitFlag("is_first_nations",
                "I'm a Yukon First Nations citizen",
                "YT-specific credit coordination."),
]


def required_flags_for(province: str) -> list[BenefitFlag]:
    """Return only flags relevant to the province's inputs/computed fields."""
    needed = set()
    for f in PROVINCE_INPUTS.get(province, []):
        if f.optional_flag:
            needed.add(f.optional_flag)
    for f in PROVINCE_COMPUTED.get(province, []):
        if f.optional_flag:
            needed.add(f.optional_flag)
    return [flag for flag in FILING_FLAGS if flag.flag_key in needed]


def benefit_form_code(province: str) -> str:
    return f"FORM_428_{province}"


PROV_NOTES = {
    "ON": ("Ontario Trillium Benefit + LIFT + Health Premium",
           "Just enter rent, property tax, and a few flags — GNUTax computes "
           "OEPTC, NOEC, OSTC, the Senior Homeowners' Grant, CARE, LIFT, and "
           "the Health Premium for you."),
    "BC": ("BC Provincial Benefits",
           "Sales Tax Credit and Renter's Credit are computed from your rent + "
           "income. Climate Action Incentive is paid quarterly by federal CRA."),
    "AB": ("Alberta",
           "Alberta has no provincial refundable credits — federal benefits only."),
    "QC": ("Quebec",
           "Quebec residents file Form TP-1 separately with Revenu Québec for "
           "provincial credits and benefits. GNUTax handles only the federal "
           "side for QC residents (federal abatement applies)."),
    "MB": ("Manitoba",
           "Education Property Tax Credit, Renter's Affordability Credit, and "
           "Family Tax Benefit — all computed from your inputs."),
    "SK": ("Saskatchewan",
           "Active Families Benefit ($150/child) computed from dependants count."),
    "NS": ("Nova Scotia",
           "Affordable Living Credit computed from family size + income."),
    "NB": ("New Brunswick",
           "Limited provincial refundables; mostly federal credits apply."),
    "NL": ("Newfoundland & Labrador",
           "Income supplement, seniors benefit, physical activity, volunteer firefighter."),
    "PE": ("Prince Edward Island",
           "Senior care at home credit + volunteer firefighter credit."),
    "YT": ("Yukon",
           "Children's fitness credit + carbon rebate (auto-paid quarterly)."),
    "NT": ("Northwest Territories",
           "Cost of Living Tax Credit auto-computed from your net income + dependants."),
    "NU": ("Nunavut",
           "Cost of Living Tax Credit auto-computed from your net income + dependants."),
}
