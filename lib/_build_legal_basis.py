"""Build lib/legal_basis.json — map each T1/T2 line and concept to its
authoritative ITA / ITR section reference.

This is curated tax-law knowledge, not auto-derived. Each entry gets:
  { "primary": "ITA s.118(1)(c)",
    "additional": ["ITR s.123", ...],
    "ita_heading": "Personal credits — basic personal amount",
    "subsection_paths": [...] }

The generator will resolve these into dist files alongside line definitions.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "lib" / "legal_basis.json"
ITA_INDEX = json.loads((ROOT / "lib" / "law" / "_section_index.json").read_text(encoding="utf-8"))


# Curated map: T1 line / concept -> primary legal basis + supporting refs
T1_LINE_TO_LAW: dict = {
    # ===== Income (Subdivision a, b, c, d of Division B) =====
    "10100": {"primary": "ITA s.5",       "additional": ["ITA s.6", "ITA s.8"],
               "concept": "Income or loss from office or employment"},
    "10120": {"primary": "ITA s.6(1)",    "additional": ["ITA s.5"],
               "concept": "Commission income — included as employment income"},
    "10130": {"primary": "ITA s.6(1)(f)", "additional": [],
               "concept": "Wage-loss replacement plan benefits"},
    "10400": {"primary": "ITA s.6",       "additional": ["ITA s.56"],
               "concept": "Other employment income (foreign, tips, GST/HST rebate)"},
    "11300": {"primary": "ITA s.56(1)(a)(i)", "additional": [],
               "concept": "Old age security pension included in income"},
    "11400": {"primary": "ITA s.56(1)(a)(i)", "additional": [],
               "concept": "CPP/QPP benefits included in income"},
    "11500": {"primary": "ITA s.56(1)(a)",  "additional": [],
               "concept": "Pension and superannuation"},
    "11600": {"primary": "ITA s.60.03",      "additional": [],
               "concept": "Pension income split — receiving spouse"},
    "11700": {"primary": "ITA s.56(6)",     "additional": [],
               "concept": "Universal child care benefit"},
    "11900": {"primary": "ITA s.56(1)(a)(iv)", "additional": [],
               "concept": "Employment insurance benefits"},
    "12000": {"primary": "ITA s.82",        "additional": ["ITA s.121", "ITA s.89(1)"],
               "concept": "Taxable amount of dividends from Canadian corps"},
    "12100": {"primary": "ITA s.12(1)(c)",  "additional": [],
               "concept": "Interest and other investment income"},
    "12200": {"primary": "ITA s.96",        "additional": [],
               "concept": "Limited or non-active partnership income"},
    "12500": {"primary": "ITA s.146.4",     "additional": [],
               "concept": "RDSP income"},
    "12700": {"primary": "ITA s.38",        "additional": ["ITA s.39", "ITA s.40", "ITA s.110.6"],
               "concept": "Taxable capital gains (50% inclusion under s.38)"},
    "12900": {"primary": "ITA s.146(8)",    "additional": [],
               "concept": "RRSP income"},
    "12905": {"primary": "ITA s.146.6",     "additional": [],
               "concept": "FHSA income"},
    "12906": {"primary": "ITA s.146.6",     "additional": [],
               "concept": "Taxable FHSA distributions"},
    "13000": {"primary": "ITA s.56",        "additional": [],
               "concept": "Other income (catch-all)"},
    "13010": {"primary": "ITA s.56(1)(n)",  "additional": [],
               "concept": "Scholarships, fellowships, bursaries, artists project grants"},
    "13500": {"primary": "ITA s.9",         "additional": ["ITA s.10", "ITA s.18"],
               "concept": "Self-employment business or professional income"},
    "13700": {"primary": "ITA s.9",         "additional": [],
               "concept": "Self-employment professional income"},
    "13900": {"primary": "ITA s.9",         "additional": [],
               "concept": "Self-employment commission income"},
    "14100": {"primary": "ITA s.9",         "additional": [],
               "concept": "Self-employment farming income"},
    "14300": {"primary": "ITA s.9",         "additional": [],
               "concept": "Self-employment fishing income"},
    "14400": {"primary": "ITA s.56(1)(v)",  "additional": [],
               "concept": "Workers' compensation benefits"},
    "14500": {"primary": "ITA s.56(1)(u)",  "additional": [],
               "concept": "Social assistance payments"},
    "14600": {"primary": "ITA s.56(1)(a)(i)", "additional": [],
               "concept": "Net federal supplements (GIS, allowance)"},
    "15000": {"primary": "ITA s.3",         "additional": [],
               "concept": "Total income (sum of subdivision a-d less Subdivision e)"},

    # ===== Deductions (Subdivision e of Division B) =====
    "20600": {"primary": "ITR s.8302",      "additional": ["ITA s.147.1"],
               "concept": "Pension adjustment — defined under Regulations Part LXXXIII"},
    "20700": {"primary": "ITA s.147.2",     "additional": ["ITA s.8(1)(m)"],
               "concept": "Registered pension plan deduction"},
    "20800": {"primary": "ITA s.146",       "additional": [],
               "concept": "RRSP / PRPP / SPP deduction"},
    "20805": {"primary": "ITA s.146.6",     "additional": [],
               "concept": "FHSA deduction"},
    "21000": {"primary": "ITA s.60.03",     "additional": [],
               "concept": "Pension income split — transferring spouse deduction"},
    "21200": {"primary": "ITA s.8(1)(i)",   "additional": [],
               "concept": "Annual union, professional, or like dues"},
    "21300": {"primary": "ITA s.60(y)",     "additional": [],
               "concept": "UCCB repayment deduction"},
    "21400": {"primary": "ITA s.63",        "additional": [],
               "concept": "Child care expenses"},
    "21500": {"primary": "ITA s.64",        "additional": [],
               "concept": "Disability supports deduction"},
    "21900": {"primary": "ITA s.62",        "additional": [],
               "concept": "Moving expenses"},
    "22000": {"primary": "ITA s.60(b)",     "additional": [],
               "concept": "Support payments made"},
    "22100": {"primary": "ITA s.20(1)(c)",  "additional": ["ITA s.20(1)(bb)"],
               "concept": "Carrying charges, interest expenses on investments"},
    "22200": {"primary": "ITA s.60(e)",     "additional": [],
               "concept": "Deduction for CPP/QPP base contributions on self-employment (50%)"},
    "22215": {"primary": "ITA s.60(e.1)",   "additional": [],
               "concept": "Deduction for enhanced CPP/QPP contributions on employment income"},
    "22400": {"primary": "ITA s.66",        "additional": [],
               "concept": "Exploration and development expenses"},
    "22900": {"primary": "ITA s.8",         "additional": [],
               "concept": "Other employment expenses"},
    "23100": {"primary": "ITA s.8(1)(c)",   "additional": [],
               "concept": "Clergy residence deduction"},
    "23200": {"primary": "ITA s.60",        "additional": [],
               "concept": "Other deductions (RRSP excess contribution, foreign legal fees, etc.)"},
    "23400": {"primary": "ITA s.3",         "additional": [],
               "concept": "Net income before adjustments — derived"},
    "23500": {"primary": "ITA s.180.2",     "additional": [],
               "concept": "Social benefits repayment (OAS / EI clawback)"},
    "23600": {"primary": "ITA s.3",         "additional": ["ITA s.4"],
               "concept": "Net income for the year"},
    "24400": {"primary": "ITA s.110(1)(f)(v)", "additional": [],
               "concept": "Canadian Forces personnel and police deduction"},
    "24900": {"primary": "ITA s.110(1)(d)", "additional": ["ITA s.110(1)(d.01)", "ITA s.110(1)(d.1)"],
               "concept": "Security options deduction"},
    "25000": {"primary": "ITA s.110(1)(f)", "additional": [],
               "concept": "Other payments deduction (WCB, social assistance, GIS)"},
    "25100": {"primary": "ITA s.111(1)(e)", "additional": [],
               "concept": "Limited partnership losses of other years"},
    "25200": {"primary": "ITA s.111(1)(a)", "additional": [],
               "concept": "Non-capital losses of other years"},
    "25300": {"primary": "ITA s.111(1)(b)", "additional": [],
               "concept": "Net capital losses of other years"},
    "25400": {"primary": "ITA s.110.6",     "additional": [],
               "concept": "Capital gains deduction (LCGE)"},
    "25500": {"primary": "ITA s.110.7",     "additional": [],
               "concept": "Northern residents deductions"},
    "25700": {"primary": "ITA s.111",       "additional": [],
               "concept": "Total deductions from net income (sum)"},
    "26000": {"primary": "ITA s.2(2)",      "additional": ["ITA s.3", "ITA s.111"],
               "concept": "Taxable income (net income minus subdivision-c deductions)"},

    # ===== Federal non-refundable credits (s.118 series) =====
    "30000": {"primary": "ITA s.118(1)(c)", "additional": ["ITA s.118(1.1)"],
               "concept": "Basic personal amount"},
    "30100": {"primary": "ITA s.118(2)",    "additional": [],
               "concept": "Age amount (65+)"},
    "30300": {"primary": "ITA s.118(1)(a)", "additional": [],
               "concept": "Spouse or common-law partner amount"},
    "30400": {"primary": "ITA s.118(1)(b)", "additional": [],
               "concept": "Amount for an eligible dependant"},
    "30425": {"primary": "ITA s.118(1)(b.1)", "additional": ["ITA s.118(1)(c.1)", "ITA s.118(1)(d)"],
               "concept": "Canada caregiver amount for spouse / eligible dependant"},
    "30450": {"primary": "ITA s.118(1)(d)", "additional": [],
               "concept": "Canada caregiver amount for other infirm dependants 18+"},
    "30500": {"primary": "ITA s.118(1)(b.1)", "additional": [],
               "concept": "Canada caregiver amount for infirm children under 18"},
    "30800": {"primary": "ITA s.118.7",     "additional": [],
               "concept": "CPP/QPP base contributions through employment (credit)"},
    "31000": {"primary": "ITA s.118.7",     "additional": [],
               "concept": "CPP/QPP base contributions on self-employment (credit, 50%)"},
    "31200": {"primary": "ITA s.118.7",     "additional": [],
               "concept": "EI premiums through employment (credit)"},
    "31205": {"primary": "ITA s.118.7",     "additional": [],
               "concept": "QPIP premiums paid (credit)"},
    "31217": {"primary": "ITA s.118.7",     "additional": [],
               "concept": "EI premiums on self-employment / other earnings"},
    "31220": {"primary": "ITA s.118.06",    "additional": [],
               "concept": "Volunteer firefighters' amount"},
    "31240": {"primary": "ITA s.118.07",    "additional": [],
               "concept": "Search and rescue volunteers' amount"},
    "31260": {"primary": "ITA s.118(10)",   "additional": [],
               "concept": "Canada employment amount"},
    "31270": {"primary": "ITA s.118.05",    "additional": [],
               "concept": "Home buyers' amount"},
    "31285": {"primary": "ITA s.118.041",   "additional": [],
               "concept": "Home accessibility expenses"},
    "31300": {"primary": "ITA s.118.01",    "additional": [],
               "concept": "Adoption expenses"},
    "31350": {"primary": "ITA s.118.02",    "additional": [],
               "concept": "Digital news subscription credit (sunset after 2024)"},
    "31400": {"primary": "ITA s.118(3)",    "additional": [],
               "concept": "Pension income amount"},
    "31600": {"primary": "ITA s.118.3",     "additional": ["ITA s.118.4"],
               "concept": "Disability amount for self"},
    "31800": {"primary": "ITA s.118.3(2)",  "additional": [],
               "concept": "Disability amount transferred from a dependant"},
    "31900": {"primary": "ITA s.118.62",    "additional": [],
               "concept": "Interest paid on student loans"},
    "32300": {"primary": "ITA s.118.5",     "additional": ["ITA s.118.6"],
               "concept": "Tuition, education, and textbook amounts"},
    "32400": {"primary": "ITA s.118.81",    "additional": ["ITA s.118.9"],
               "concept": "Tuition transferred from a child or grandchild"},
    "32600": {"primary": "ITA s.118.8",     "additional": [],
               "concept": "Amounts transferred from spouse / common-law partner"},
    "33099": {"primary": "ITA s.118.2",     "additional": [],
               "concept": "Medical expenses for self, spouse, dependants under 18"},
    "33199": {"primary": "ITA s.118.2(1)",  "additional": [],
               "concept": "Medical expenses for other dependants"},
    "33500": {"primary": "ITA s.117",       "additional": [],
               "concept": "Total non-refundable tax credit amounts (subtotal)"},
    "33800": {"primary": "ITA s.117",       "additional": [],
               "concept": "Federal non-refundable tax credits (after applying lowest rate)"},
    "34900": {"primary": "ITA s.118.1",     "additional": [],
               "concept": "Donations and gifts"},
    "35000": {"primary": "ITA s.117",       "additional": [],
               "concept": "Total federal non-refundable tax credits"},

    # ===== Federal tax & calculations =====
    "40400": {"primary": "ITA s.117",       "additional": [],
               "concept": "Federal tax on taxable income (apply brackets)"},
    "40424": {"primary": "ITA s.120.4",     "additional": [],
               "concept": "Tax on split income (TOSI) — top marginal rate"},
    "40425": {"primary": "ITA s.121",       "additional": [],
               "concept": "Federal dividend tax credit"},
    "40427": {"primary": "ITA s.120.2",     "additional": [],
               "concept": "Minimum tax carryover"},
    "40500": {"primary": "ITA s.126",       "additional": [],
               "concept": "Federal foreign tax credit"},
    "41200": {"primary": "ITA s.127.1",     "additional": [],
               "concept": "Refundable investment tax credit"},
    "41500": {"primary": "ITA s.127(1)",    "additional": [],
               "concept": "Federal logging tax credit"},
    "41700": {"primary": "ITA s.117",       "additional": ["ITA s.127.5"],
               "concept": "Net federal tax (tax minus non-refundable credits, with AMT consideration)"},
    "42000": {"primary": "ITA s.117",       "additional": [],
               "concept": "Net federal tax payable"},
    "42100": {"primary": "ITA s.60(e)",     "additional": ["CPP Act s.10"],
               "concept": "CPP contributions payable on self-employment"},
    "42200": {"primary": "ITA s.180.2",     "additional": [],
               "concept": "Social benefits repayment (added to total payable)"},
    "42800": {"primary": "Provincial Tax Acts", "additional": ["ITA s.120(1)"],
               "concept": "Provincial / territorial tax (per province's own act)"},
    "43500": {"primary": "ITA s.117",       "additional": [],
               "concept": "Total payable (federal + provincial + Part-X.X taxes)"},
    "43700": {"primary": "ITA s.153",       "additional": [],
               "concept": "Total income tax deducted at source"},
    "44000": {"primary": "ITA s.120(2)",    "additional": [],
               "concept": "Refundable Quebec abatement (16.5% federal-side reduction for QC residents)"},
    "44800": {"primary": "ITA s.118.7",     "additional": ["CPP Act"],
               "concept": "CPP / QPP overpayment"},
    "45000": {"primary": "ITA s.118.7",     "additional": ["EI Act"],
               "concept": "EI overpayment"},
    "45200": {"primary": "ITA s.122.51",    "additional": [],
               "concept": "Refundable medical expense supplement"},
    "45300": {"primary": "ITA s.122.7",     "additional": [],
               "concept": "Canada Workers Benefit (CWB)"},
    "45350": {"primary": "ITA s.122.91",    "additional": [],
               "concept": "Canada Training Credit (refundable)"},
    "45355": {"primary": "ITA s.122.92",    "additional": [],
               "concept": "Multigenerational Home Renovation Tax Credit"},
    "45400": {"primary": "ITA s.127.1(1)",  "additional": [],
               "concept": "Refundable investment tax credit"},
    "47600": {"primary": "ITA s.156",       "additional": [],
               "concept": "Tax paid by instalments"},
    "48400": {"primary": "ITA s.117",       "additional": [],
               "concept": "Refund (calculated, payable to taxpayer)"},
    "48500": {"primary": "ITA s.117",       "additional": [],
               "concept": "Balance owing (calculated, payable to CRA)"},
}


# Concept-level legal basis (not tied to a specific T1 line)
CONCEPT_TO_LAW: dict = {
    "tax_year_definition":      {"primary": "ITA s.249",       "concept": "Definition of tax year"},
    "individual_definition":    {"primary": "ITA s.248(1)",    "concept": "Definition of individual / person / taxpayer"},
    "resident_definition":      {"primary": "ITA s.250",       "concept": "Residence in Canada"},
    "deemed_resident":          {"primary": "ITA s.250(1)(a)", "concept": "Sojourners deemed resident if 183+ days"},
    "non_resident_part_xiii":   {"primary": "ITA s.212",       "additional": ["ITA s.215"],
                                  "concept": "Withholding tax on payments to non-residents"},
    "amt_basic_calculation":    {"primary": "ITA s.127.5",     "additional": ["ITA s.127.51", "ITA s.127.52"],
                                  "concept": "Alternative minimum tax obligation"},
    "amt_reformed_2024":        {"primary": "ITA s.127.51",    "concept": "AMT reform — Bill C-69 (2024)"},
    "rrsp_limit":               {"primary": "ITA s.146(1)",    "concept": "RRSP contribution limit definition"},
    "tfsa_definition":          {"primary": "ITA s.146.2",     "concept": "TFSA — Tax-Free Savings Account"},
    "fhsa_definition":          {"primary": "ITA s.146.6",     "concept": "First Home Savings Account"},
    "rdsp_definition":          {"primary": "ITA s.146.4",     "concept": "Registered Disability Savings Plan"},
    "resp_definition":          {"primary": "ITA s.146.1",     "concept": "Registered Education Savings Plan"},
    "capital_gains_inclusion":  {"primary": "ITA s.38",        "concept": "Taxable capital gain inclusion rate (50%)"},
    "principal_residence_exempt":{"primary": "ITA s.40(2)(b)", "concept": "Principal residence exemption from capital gains"},
    "donation_credit_first_200":{"primary": "ITA s.118.1",     "concept": "Two-tier credit rate: 15% on first $200, 29% (or 33%) thereafter"},
    "non_resident_filing":      {"primary": "ITA s.115",       "concept": "Non-resident's taxable income earned in Canada"},
    "section_217_election":     {"primary": "ITA s.217",       "concept": "Election by non-resident to pay tax under Part I"},
    "section_216_election":     {"primary": "ITA s.216",       "concept": "Election re: rental income earned by non-resident"},
}


# T2 corporate line / concept -> ITA section
T2_LINE_TO_LAW: dict = {
    "300": {"primary": "ITA s.9",       "concept": "Corporate net income for tax purposes"},
    "320": {"primary": "ITA s.112",     "additional": ["ITA s.113"],
             "concept": "Inter-corporate dividend deduction"},
    "331": {"primary": "ITA s.111(1)(a)", "concept": "Non-capital loss carry-over"},
    "332": {"primary": "ITA s.111(1)(b)", "concept": "Net capital loss carry-over"},
    "360": {"primary": "ITA s.2(2)",    "concept": "Corporate taxable income"},
    "400": {"primary": "ITA s.125",     "concept": "Active business carried on in Canada"},
    "405": {"primary": "ITA s.125(1)",  "concept": "Taxable income for SBD"},
    "410": {"primary": "ITA s.125(2)",  "concept": "Business limit for small business deduction"},
    "415": {"primary": "ITA s.125(5.1)","concept": "Reduced business limit (large CCPC phase-out)"},
    "430": {"primary": "ITA s.125",     "concept": "Small business deduction"},
    "608": {"primary": "ITA s.124(1)",  "concept": "Federal abatement (10%)"},
    "638": {"primary": "ITA s.127.1",   "concept": "Investment tax credit"},
    "700": {"primary": "ITA s.123",     "concept": "Part I tax payable by corporation"},
    "770": {"primary": "ITA s.123",     "concept": "Total tax payable"},
    "784": {"primary": "ITA s.164",     "concept": "Tax refund"},
    "788": {"primary": "ITA s.164",     "concept": "Balance owing"},
}


import re


def lookup_ita(ref: str) -> dict:
    """Try to resolve an ITA/ITR ref like 'ITA s.118(1)(c)' to our parsed index.

    Strips subsection / paragraph parts and falls back to the section-only key.
    """
    if not ref or not ref.startswith(("ITA s.", "ITR s.")):
        return {}
    # exact first
    if ref in ITA_INDEX:
        return ITA_INDEX[ref]
    # strip parens-wrapped suffixes like "(1)(c)"
    m = re.match(r"^(ITA|ITR)\s+s\.([0-9]+(?:\.[0-9]+)*)", ref)
    if m:
        section_key = f"{m.group(1)} s.{m.group(2)}"
        if section_key in ITA_INDEX:
            return ITA_INDEX[section_key]
    return {}


def attach_law_lookup(line_law: dict) -> dict:
    """For each line entry, attach the heading from the parsed ITA index if available."""
    out: dict = {}
    for line, info in line_law.items():
        primary = info.get("primary", "")
        ita_lookup = lookup_ita(primary)
        out[line] = dict(info)
        if ita_lookup:
            out[line]["ita_heading"] = ita_lookup.get("heading")
            out[line]["ita_part_path"] = ita_lookup.get("part_path", [])
            excerpt = ita_lookup.get("text_excerpt", "")
            if excerpt:
                out[line]["ita_text_excerpt"] = excerpt[:400]
    return out


def main() -> None:
    output = {
        "meta": {
            "what_this_is": "Curated mapping from T1/T2 lines + concepts to authoritative Income Tax Act / Regulations sections.",
            "source": "ITA + ITR XML (Department of Justice, consolidated)",
            "ita_sections_indexed": sum(1 for k in ITA_INDEX if k.startswith("ITA")),
            "itr_sections_indexed": sum(1 for k in ITA_INDEX if k.startswith("ITR")),
        },
        "t1_lines": attach_law_lookup(T1_LINE_TO_LAW),
        "t2_lines": attach_law_lookup(T2_LINE_TO_LAW),
        "concepts": attach_law_lookup(CONCEPT_TO_LAW),
    }
    OUT.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {OUT}")
    print(f"  T1 lines mapped: {len(output['t1_lines'])}")
    print(f"  T2 lines mapped: {len(output['t2_lines'])}")
    print(f"  Concepts mapped: {len(output['concepts'])}")
    print()
    print("Sample (line 30000 BPA):")
    print(json.dumps(output["t1_lines"]["30000"], indent=2))


if __name__ == "__main__":
    main()
