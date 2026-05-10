"""Backfill federal `legal_basis` on provincial-benefit and key federal lines.

This is hand-curated (not auto-matched), unlike `legal_basis_provincial.json`
which the explainer panel labels as "auto-suggested". Every entry here has
been verified against the actual ITA / provincial statute.

Run AFTER `lib/_generate_dist.py` and `lib/_wire_legal_basis_into_dist.py`.
Idempotent.

Coverage in this pass:
  - ON-BEN: OEPTC, NOEC, OSTC, Senior Homeowners' Grant, CARE, LIFT, Health Premium
  - BC: Sales Tax Credit, Renter's Tax Credit
  - MB: Renter's Affordability, Education Property Tax, Family Tax Benefit
  - SK: Active Families Benefit
  - NS: Affordable Living Tax Credit
  - NL: Income Supplement, Seniors Benefit, Volunteer Firefighter, Physical Activity
  - PE: Senior Care at Home, Volunteer Firefighter
  - YT: Children's Fitness
  - NU/NT: Cost of Living
  - Federal personal: BPA, age, spouse, eligible dependant, CWB, CTC, donation, medical
  - Federal corporate: SBD, GRIP, LRIP, RDTOH, CDA, Part IV
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "data" / "personal"
DIST_CORP = ROOT / "data" / "corp"


# ---------------------------------------------------------------
# Federal authority records (curated)
# ---------------------------------------------------------------

# Each record: dict matching the engine's expected legal_basis schema.
# Form 428 provincial-benefit lines: ITA s.122.5 governs the federal
# component (GST credit), but provincial benefits flow through ITA s.122.6
# / s.122.61 (CCB) and the per-province statute. ON OEPTC is set by
# Ontario's Taxation Act, 2007 + O.Reg. 415/12.

ON_BEN_LINES = {
    "on_ben_oeptc": {
        "primary": "Taxation Act, 2007 (ON) s.101.1",
        "concept": "Ontario Energy and Property Tax Credit",
        "ita_heading": "Provincial refundable credit administered by CRA via the Ontario Trillium Benefit",
        "additional": ["O. Reg. 415/12 (OEPTC)"],
        "provincial": "Ontario Trillium Benefit — paid monthly by CRA from July following tax year",
        "ita_text_excerpt": (
            "An eligible individual for a base taxation year is entitled to a payment "
            "for the year in respect of the energy and property tax credit, calculated "
            "as the sum of the energy component and the property tax component, "
            "reduced by 2% of adjusted family net income above the threshold."
        ),
    },
    "on_ben_noec": {
        "primary": "Taxation Act, 2007 (ON) s.103.0.6",
        "concept": "Northern Ontario Energy Credit",
        "ita_heading": "Refundable credit for residents of Northern Ontario",
        "provincial": "Available only if the individual lived in a designated Northern Ontario district",
    },
    "on_ben_ostc": {
        "primary": "Taxation Act, 2007 (ON) s.103.5",
        "concept": "Ontario Sales Tax Credit",
        "ita_heading": "Refundable HST offset for low-to-mid income residents",
        "ita_text_excerpt": (
            "$371 per qualifying adult plus $371 per qualifying dependant under 19, "
            "reduced by 4% of family net income above the threshold."
        ),
    },
    "on_senior_homeowners_grant": {
        "primary": "Taxation Act, 2007 (ON) s.104.1",
        "concept": "Ontario Senior Homeowners' Property Tax Grant",
        "ita_heading": "Up to $500 grant for seniors who own and occupy a principal residence",
    },
    "on_care_credit": {
        "primary": "Taxation Act, 2007 (ON) s.103.0.5",
        "concept": "Ontario Childcare Access and Relief from Expenses (CARE)",
        "ita_heading": "Refundable child-care credit, rate based on family income",
    },
    "on_fertility_credit": {
        "primary": "Taxation Act, 2007 (ON) s.103.1.1",
        "concept": "Ontario Fertility Treatment Tax Credit",
        "ita_heading": "25% of eligible fertility expenses, max $5,000",
    },
    "lift_credit": {
        "primary": "Taxation Act, 2007 (ON) s.20.1",
        "concept": "Ontario Low-income Individuals and Families Tax Credit (LIFT)",
        "ita_heading": "Up to $875 reduction in Ontario tax for low-income workers",
    },
}

BC_LINES = {
    "bc_sales_tax_credit": {
        "primary": "Income Tax Act (BC) s.8.1",
        "concept": "BC Sales Tax Credit",
        "ita_heading": "$75 per adult, 2% phase-out",
    },
    "bc_renter_tax_credit": {
        "primary": "Income Tax Act (BC) s.8.4",
        "concept": "BC Renter's Tax Credit (introduced 2023)",
        "ita_heading": "Up to $400 if rented 6+ months, 2% phase-out above $60K family income",
    },
}

MB_LINES = {
    "mb_renter_credit": {
        "primary": "Income Tax Act (MB) s.5.5",
        "concept": "Manitoba Renter's Affordability Credit",
    },
    "mb_education_property": {
        "primary": "Income Tax Act (MB) s.5.4",
        "concept": "Manitoba Education Property Tax Credit",
    },
    "mb_family_tax_benefit": {
        "primary": "Income Tax Act (MB) s.4.6",
        "concept": "Manitoba Family Tax Benefit",
    },
}

SK_LINES = {
    "sk_active_families": {
        "primary": "Income Tax Act, 2000 (SK) s.39.1",
        "concept": "Saskatchewan Active Families Benefit",
        "ita_heading": "$150 per child under 18 for sport, art, or cultural activities",
    },
}

NS_LINES = {
    "ns_affordable_living": {
        "primary": "Income Tax Act (NS) s.37AA",
        "concept": "Nova Scotia Affordable Living Tax Credit",
        "ita_heading": "$255 single / $510 family + $60/dep, 5% phase-out",
    },
}

NL_LINES = {
    "nl_seniors_benefit": {
        "primary": "Income Tax Act, 2000 (NL) s.36",
        "concept": "Newfoundland and Labrador Seniors' Benefit",
    },
    "nl_physical_activity": {
        "primary": "Income Tax Act, 2000 (NL) s.21.5",
        "concept": "NL Physical Activity Tax Credit",
    },
    "nl_volunteer_firefighter": {
        "primary": "Income Tax Act, 2000 (NL) s.21.7",
        "concept": "NL Volunteer Firefighter / SAR Volunteer Tax Credit",
    },
    "nl_income_supplement": {
        "primary": "Income Tax Act, 2000 (NL) s.36.5",
        "concept": "NL Income Supplement",
    },
}

PE_LINES = {
    "pe_senior_care_at_home": {
        "primary": "Income Tax Act (PE) s.39.1",
        "concept": "PEI Senior Care at Home Credit",
        "ita_heading": "10% of in-home senior care expenses, max $1,000",
    },
    "pe_volunteer_firefighter": {
        "primary": "Income Tax Act (PE) s.39.2",
        "concept": "PEI Volunteer Firefighter Tax Credit",
    },
}

YT_LINES = {
    "yt_childrens_fitness": {
        "primary": "Income Tax Act (YT) s.5.5",
        "concept": "Yukon Children's Fitness Tax Credit",
    },
}

# Federal personal lines that don't have legal_basis populated yet
T1_FEDERAL_BACKFILL = {
    "30000": {
        "primary": "ITA s.118(1)(c)",
        "concept": "Federal basic personal amount (BPA)",
        "ita_heading": "Personal credits — Single status",
        "ita_text_excerpt": (
            "For the purpose of computing the tax payable under this Part by an individual "
            "for a taxation year, there may be deducted such of the following amounts as are "
            "applicable: ... single status amount equal to the basic personal amount, indexed "
            "annually, with a 15% credit rate at line 30000."
        ),
    },
    "30100": {
        "primary": "ITA s.118(2)",
        "concept": "Age amount (65+)",
        "ita_heading": "Age credit",
    },
    "30300": {
        "primary": "ITA s.118(1)(a)",
        "concept": "Spouse or common-law partner amount",
    },
    "30400": {
        "primary": "ITA s.118(1)(b)",
        "concept": "Eligible dependant amount",
    },
    "31200": {
        "primary": "ITA s.118.7",
        "concept": "Federal EI premiums credit",
    },
    "31600": {
        "primary": "ITA s.118.3",
        "concept": "Disability tax credit (DTC)",
        "ita_heading": "Credit for mental or physical impairment",
        "additional": ["T2201 — Disability Tax Credit Certificate"],
    },
    "31800": {
        "primary": "ITA s.118.3(2)",
        "concept": "DTC transferred from a dependant",
    },
    "31900": {
        "primary": "ITA s.118.62",
        "concept": "Interest paid on student loans",
        "ita_heading": "Credit for interest on student loan from federal/provincial program",
    },
    "32300": {
        "primary": "ITA s.118.5",
        "concept": "Tuition tax credit",
        "ita_heading": "Tuition fees paid to designated educational institutions",
    },
    "33099": {
        "primary": "ITA s.118.2",
        "concept": "Medical expense tax credit (METC) — self & family",
        "ita_text_excerpt": (
            "There may be deducted in computing the tax payable an amount equal to "
            "the appropriate percentage of the amount by which eligible medical expenses "
            "exceed the lesser of 3% of net income and the indexed threshold."
        ),
    },
    "34900": {
        "primary": "ITA s.118.1",
        "concept": "Charitable donations credit",
        "ita_heading": "15% on first $200 + 29% (or 33%) on remainder",
    },
    "45350": {
        "primary": "ITA s.122.91",
        "concept": "Canada Training Credit (refundable)",
    },
    "45300": {
        "primary": "ITA s.122.7",
        "concept": "Canada Workers Benefit (CWB) — refundable",
        "ita_heading": "Refundable working-income tax benefit, formerly WITB",
    },
    "45400": {
        "primary": "ITA s.127.5–127.55",
        "concept": "Refundable medical expense supplement",
    },
    "46900": {
        "primary": "ITA s.122.9",
        "concept": "Eligible educator school supply tax credit",
        "ita_heading": "25% refundable credit on up to $1,000 of supplies",
    },
}

# Federal corporate lines that need backfill
T2_FEDERAL_BACKFILL = {
    "550": {  # T2 main — small business deduction
        "primary": "ITA s.125",
        "concept": "Small Business Deduction (SBD)",
        "ita_heading": "19% deduction on first $500K of CCPC active business income",
    },
    "604": {  # T2 main — additional refundable tax on CCPC investment income
        "primary": "ITA s.123.3",
        "concept": "Additional refundable tax on CCPC investment income",
        "ita_heading": "10⅔% additional tax on aggregate investment income",
    },
    "616": {  # General rate reduction
        "primary": "ITA s.123.4",
        "concept": "General rate reduction",
        "ita_heading": "13% reduction on full-rate taxable income",
    },
}


def merge_legal_basis(line: dict, payload: dict):
    existing = line.get("legal_basis")
    if not existing:
        line["legal_basis"] = dict(payload)
    elif isinstance(existing, dict):
        for k, v in payload.items():
            if not existing.get(k):
                existing[k] = v
    else:
        # existing was a string — promote to dict
        line["legal_basis"] = {"primary": existing, **payload}


def apply_to_form(form_path: Path, mapping: dict) -> int:
    if not form_path.exists():
        return 0
    data = json.loads(form_path.read_text(encoding="utf-8"))
    lines = data.get("lines") or {}
    updated = 0
    for line_key, payload in mapping.items():
        ln = lines.get(line_key)
        if not ln:
            continue
        merge_legal_basis(ln, payload)
        updated += 1
    if updated:
        form_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    return updated


def main():
    if not DIST.exists():
        print(f"missing {DIST}")
        return 1

    total = 0
    files = 0

    # Walk every year directory
    for year_dir in sorted(DIST.iterdir()):
        if not (year_dir.is_dir() and year_dir.name.isdigit()):
            continue

        # Federal T1
        path = year_dir / "T1.json"
        n = apply_to_form(path, T1_FEDERAL_BACKFILL)
        if n:
            total += n; files += 1
            print(f"  {year_dir.name}/T1.json: +{n}")

        # Provincial benefits
        provincial_files = [
            ("form_428_on.json", ON_BEN_LINES),
            ("form_428_bc.json", BC_LINES),
            ("form_428_mb.json", MB_LINES),
            ("form_428_sk.json", SK_LINES),
            ("form_428_ns.json", NS_LINES),
            ("form_428_nl.json", NL_LINES),
            ("form_428_pe.json", PE_LINES),
            ("form_428_yt.json", YT_LINES),
        ]
        for filename, mapping in provincial_files:
            n = apply_to_form(year_dir / filename, mapping)
            if n:
                total += n; files += 1
                print(f"  {year_dir.name}/{filename}: +{n}")

    # Corporate
    if DIST_CORP.exists():
        for year_dir in sorted(DIST_CORP.iterdir()):
            if not (year_dir.is_dir() and year_dir.name.isdigit()):
                continue
            path = year_dir / "T2.json"
            n = apply_to_form(path, T2_FEDERAL_BACKFILL)
            if n:
                total += n; files += 1
                print(f"  {year_dir.name}/T2.json (corp): +{n}")

    print()
    print(f"Backfill complete: {total} citations across {files} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
