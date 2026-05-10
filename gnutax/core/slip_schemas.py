"""Per-slip-type box schemas — the labels every CRA slip's boxes carry.

Each slip type has a fixed schema (defined by CRA in the slip's instructions).
Rather than make users type "14" + "75000", the GUI should know every slip
type's box layout and present a labeled form.

Schema format per slip type:
    [
      {
        "box": "14",            # the box code as string (matches what we store
                                # in scenario.slips[i].boxes[code])
        "label": "...",         # human label
        "hint": "...",          # tooltip; longer explanation
        "common": True,         # show by default; False = behind "Show all"
        "type": "money",        # "money" | "int" | "string" | "code"
      },
      ...
    ]

Only common=True boxes appear in the default form; the rest unlock via the
"Show all boxes" toggle. This keeps the form readable for the 95% of filers
who only care about boxes 14 / 16 / 18 / 22 on a T4.
"""
from __future__ import annotations

# T4 — Statement of Remuneration Paid (employment income)
T4 = [
    {"box": "14",  "label": "Employment income", "hint": "Total employment income before deductions.", "common": True,  "type": "money"},
    {"box": "16",  "label": "Employee's CPP contributions",  "hint": "Base + first-additional CPP (boxes 16 + 16A on 2024+ T4s, but most slips combine them in box 16). Leave blank if your T4 box is empty. Max $3,867.50 for 2024 / $4,034.10 for 2025.", "common": True,  "type": "money"},
    {"box": "16A", "label": "Second additional CPP contributions (CPP2)",  "hint": "Box 16A on 2024+ T4s — the second additional CPP contribution (4% on income between YMPE and YAMPE). Max $188.00 for 2024.", "common": True,  "type": "money"},
    {"box": "17",  "label": "Employee's QPP contributions (QC only)", "hint": "Quebec residents only.", "common": False, "type": "money"},
    {"box": "18",  "label": "Employee's EI premiums", "hint": "Maximum $1,077.48 federal; $860.67 in Quebec.", "common": True,  "type": "money"},
    {"box": "20",  "label": "RPP contributions", "hint": "Registered Pension Plan deduction (line 20700).", "common": True,  "type": "money"},
    {"box": "22",  "label": "Income tax deducted", "hint": "Federal + provincial tax withheld.", "common": True,  "type": "money"},
    {"box": "24",  "label": "EI insurable earnings", "hint": "On every T4. Used to verify EI premium calculation.", "common": True, "type": "money"},
    {"box": "26",  "label": "CPP/QPP pensionable earnings", "hint": "On every T4. Pensionable earnings = box 14 minus non-CPP-pensionable items, capped at YMPE.", "common": True, "type": "money"},
    {"box": "28",  "label": "Exempt — CPP / EI / PPIP", "hint": "Code: C/E/P or combinations.", "common": False, "type": "string"},
    {"box": "29",  "label": "Employment code", "hint": "1=full-year; 11=placement agency; etc.", "common": False, "type": "code"},
    {"box": "30",  "label": "Board and lodging", "hint": "", "common": False, "type": "money"},
    {"box": "31",  "label": "Special work site", "hint": "", "common": False, "type": "money"},
    {"box": "32",  "label": "Travel in a prescribed zone", "hint": "Northern travel.", "common": False, "type": "money"},
    {"box": "33",  "label": "Medical travel assistance", "hint": "", "common": False, "type": "money"},
    {"box": "34",  "label": "Personal use of employer's automobile", "hint": "", "common": False, "type": "money"},
    {"box": "36",  "label": "Interest-free / low-interest loans", "hint": "", "common": False, "type": "money"},
    {"box": "38",  "label": "Security options benefits", "hint": "Already in box 14; box 39 may give half-deduction.", "common": False, "type": "money"},
    {"box": "39",  "label": "Security options deduction (s.110(1)(d))", "hint": "Half-deduction; flows to T1 line 24900.", "common": False, "type": "money"},
    {"box": "40",  "label": "Other taxable allowances and benefits", "hint": "", "common": False, "type": "money"},
    {"box": "41",  "label": "Security options deduction (s.110(1)(d.1))", "hint": "CCPC half-deduction; flows to T1 line 24900.", "common": False, "type": "money"},
    {"box": "42",  "label": "Employment commissions", "hint": "Already in box 14.", "common": False, "type": "money"},
    {"box": "43",  "label": "Canadian Forces / police deduction", "hint": "Line 24400.", "common": False, "type": "money"},
    {"box": "44",  "label": "Union dues", "hint": "Already deducted; informational.", "common": False, "type": "money"},
    {"box": "46",  "label": "Charitable donations", "hint": "Goes to Schedule 9.", "common": False, "type": "money"},
    {"box": "50",  "label": "RPP / DPSP registration number", "hint": "", "common": False, "type": "string"},
    {"box": "52",  "label": "Pension adjustment", "hint": "Reduces RRSP contribution room.", "common": False, "type": "money"},
    {"box": "55",  "label": "PPIP premiums (QC)", "hint": "Quebec parental insurance.", "common": False, "type": "money"},
    {"box": "56",  "label": "PPIP insurable earnings", "hint": "", "common": False, "type": "money"},
]

# T4A — Statement of Pension, Retirement, Annuity, and Other Income
T4A = [
    {"box": "016", "label": "Pension or superannuation", "hint": "Line 11500.", "common": True,  "type": "money"},
    {"box": "018", "label": "Lump-sum payments", "hint": "Line 13000.", "common": False, "type": "money"},
    {"box": "020", "label": "Self-employed commissions", "hint": "Line 13900.", "common": False, "type": "money"},
    {"box": "022", "label": "Income tax deducted", "hint": "", "common": True,  "type": "money"},
    {"box": "024", "label": "Annuities", "hint": "Line 11500/13000.", "common": False, "type": "money"},
    {"box": "048", "label": "Fees for services", "hint": "Self-employment income.", "common": True,  "type": "money"},
    {"box": "104", "label": "Research grants", "hint": "Line 10400.", "common": False, "type": "money"},
    {"box": "105", "label": "Scholarships, fellowships, bursaries", "hint": "Line 13010.", "common": True,  "type": "money"},
    {"box": "107", "label": "Wage-loss replacement contributions", "hint": "", "common": False, "type": "money"},
    {"box": "109", "label": "Periodic payments — unregistered plan", "hint": "", "common": False, "type": "money"},
    {"box": "110", "label": "Lump-sum — unregistered pension", "hint": "", "common": False, "type": "money"},
    {"box": "115", "label": "Deferred profit-sharing plan", "hint": "", "common": False, "type": "money"},
    {"box": "118", "label": "Medical premium benefits", "hint": "", "common": False, "type": "money"},
    {"box": "119", "label": "Group term life insurance", "hint": "", "common": False, "type": "money"},
    {"box": "130", "label": "Apprenticeship incentive grant", "hint": "Line 13010.", "common": False, "type": "money"},
    {"box": "131", "label": "RDSP", "hint": "Registered Disability Savings Plan.", "common": False, "type": "money"},
    {"box": "133", "label": "Variable pension benefits", "hint": "", "common": False, "type": "money"},
    {"box": "134", "label": "TFSA taxable amount", "hint": "Non-resident scenarios.", "common": False, "type": "money"},
    {"box": "144", "label": "Indian (exempt income) — other", "hint": "", "common": False, "type": "money"},
    {"box": "154", "label": "Cash award or prize from payer", "hint": "", "common": False, "type": "money"},
    {"box": "196", "label": "Tuition assistance (employer)", "hint": "", "common": False, "type": "money"},
]

# T4A(OAS) — Old Age Security
T4A_OAS = [
    {"box": "18",  "label": "Taxable pension paid", "hint": "Line 11300.", "common": True,  "type": "money"},
    {"box": "19",  "label": "Gross OAS pension paid", "hint": "Includes any GIS.", "common": False, "type": "money"},
    {"box": "20",  "label": "QC income tax deducted", "hint": "Quebec residents only.", "common": False, "type": "money"},
    {"box": "21",  "label": "Net supplements paid (GIS)", "hint": "Line 14600.", "common": False, "type": "money"},
    {"box": "22",  "label": "Income tax deducted", "hint": "Federal.", "common": True,  "type": "money"},
    {"box": "23",  "label": "Place where income earned", "hint": "Province code.", "common": False, "type": "string"},
]

# T4A(P) — CPP / QPP benefits
T4A_P = [
    {"box": "14",  "label": "Retirement benefit", "hint": "Line 11400 component.", "common": True,  "type": "money"},
    {"box": "15",  "label": "Survivor benefit", "hint": "", "common": False, "type": "money"},
    {"box": "16",  "label": "Disability benefit", "hint": "Line 11410.", "common": False, "type": "money"},
    {"box": "17",  "label": "Child benefit", "hint": "", "common": False, "type": "money"},
    {"box": "18",  "label": "Death benefit", "hint": "", "common": False, "type": "money"},
    {"box": "19",  "label": "Post-retirement benefit", "hint": "", "common": False, "type": "money"},
    {"box": "20",  "label": "Total CPP/QPP benefits (sum)", "hint": "Line 11400 — sum of relevant boxes.", "common": True,  "type": "money"},
    {"box": "22",  "label": "Income tax deducted", "hint": "", "common": True,  "type": "money"},
    {"box": "23",  "label": "# months — retirement", "hint": "", "common": False, "type": "int"},
    {"box": "24",  "label": "# months — disability", "hint": "", "common": False, "type": "int"},
]

# T4E — Employment Insurance and Other Benefits
T4E = [
    {"box": "14",  "label": "Total benefits paid", "hint": "Line 11900.", "common": True,  "type": "money"},
    {"box": "15",  "label": "Repayment of overpayment", "hint": "", "common": False, "type": "money"},
    {"box": "17",  "label": "Employment benefits / support measures", "hint": "", "common": False, "type": "money"},
    {"box": "18",  "label": "Tax-exempt benefits", "hint": "", "common": False, "type": "money"},
    {"box": "20",  "label": "Taxable tuition assistance", "hint": "", "common": False, "type": "money"},
    {"box": "21",  "label": "Non-taxable tuition assistance", "hint": "", "common": False, "type": "money"},
    {"box": "22",  "label": "Income tax deducted", "hint": "", "common": True,  "type": "money"},
    {"box": "23",  "label": "QC income tax deducted", "hint": "", "common": False, "type": "money"},
    {"box": "24",  "label": "Non-resident tax deducted", "hint": "", "common": False, "type": "money"},
    {"box": "26",  "label": "Overpayment recovered or repaid", "hint": "", "common": False, "type": "money"},
]

# T4FHSA — First Home Savings Account
T4FHSA = [
    {"box": "18",  "label": "Total FHSA income", "hint": "RC383 — informational.", "common": False, "type": "money"},
    {"box": "20",  "label": "FHSA qualifying withdrawals", "hint": "Tax-free; line 12905.", "common": True,  "type": "money"},
    {"box": "22",  "label": "FHSA designated transfers", "hint": "", "common": False, "type": "money"},
    {"box": "24",  "label": "FHSA taxable withdrawals", "hint": "Line 12906.", "common": True,  "type": "money"},
    {"box": "26",  "label": "FHSA withholding tax", "hint": "", "common": False, "type": "money"},
    {"box": "28",  "label": "QC income tax deducted", "hint": "", "common": False, "type": "money"},
    {"box": "32",  "label": "FHSA qualifying transfer", "hint": "", "common": False, "type": "money"},
]

# T4RIF — Statement of Income from a RRIF
T4RIF = [
    {"box": "16",  "label": "Taxable amounts", "hint": "Line 11500.", "common": True,  "type": "money"},
    {"box": "18",  "label": "Amounts deemed received on death", "hint": "", "common": False, "type": "money"},
    {"box": "20",  "label": "Other income", "hint": "", "common": False, "type": "money"},
    {"box": "22",  "label": "Withdrawal & commutation payments", "hint": "", "common": False, "type": "money"},
    {"box": "24",  "label": "Excess amount", "hint": "", "common": False, "type": "money"},
    {"box": "26",  "label": "Income tax deducted", "hint": "", "common": True,  "type": "money"},
]

# T4RSP — Statement of RRSP Income
T4RSP = [
    {"box": "16",  "label": "Annuity payments", "hint": "Line 11500.", "common": False, "type": "money"},
    {"box": "18",  "label": "Refund of premiums", "hint": "Line 12900.", "common": False, "type": "money"},
    {"box": "20",  "label": "Refund of excess contributions", "hint": "", "common": False, "type": "money"},
    {"box": "22",  "label": "Withdrawals", "hint": "Line 12900.", "common": True,  "type": "money"},
    {"box": "25",  "label": "LLP withdrawals", "hint": "Lifelong Learning Plan.", "common": False, "type": "money"},
    {"box": "26",  "label": "Other income / deductions", "hint": "", "common": False, "type": "money"},
    {"box": "27",  "label": "HBP withdrawals", "hint": "Home Buyers' Plan.", "common": False, "type": "money"},
    {"box": "28",  "label": "Tax deducted", "hint": "", "common": True,  "type": "money"},
    {"box": "30",  "label": "Income tax deducted", "hint": "", "common": False, "type": "money"},
]

# T5 — Statement of Investment Income
T5 = [
    {"box": "10",  "label": "Actual non-eligible dividends", "hint": "Line 12010 (taxable amount via box 11).", "common": False, "type": "money"},
    {"box": "11",  "label": "Taxable non-eligible dividends", "hint": "Line 12010 (grossed-up 15%).", "common": True,  "type": "money"},
    {"box": "12",  "label": "Federal DTC — non-eligible", "hint": "Line 40425.", "common": True,  "type": "money"},
    {"box": "13",  "label": "Interest from Canadian sources", "hint": "Line 12100.", "common": True,  "type": "money"},
    {"box": "14",  "label": "Other income from Canadian sources", "hint": "Line 12100.", "common": False, "type": "money"},
    {"box": "15",  "label": "Foreign income", "hint": "Line 12100.", "common": False, "type": "money"},
    {"box": "16",  "label": "Foreign tax paid", "hint": "Line 40500 foreign tax credit.", "common": False, "type": "money"},
    {"box": "17",  "label": "Royalties — Canadian sources", "hint": "", "common": False, "type": "money"},
    {"box": "18",  "label": "Capital gain dividends", "hint": "Schedule 3.", "common": False, "type": "money"},
    {"box": "19",  "label": "Accrued income from annuities", "hint": "", "common": False, "type": "money"},
    {"box": "24",  "label": "Actual eligible dividends", "hint": "Line 12000 (taxable amount via box 25).", "common": True,  "type": "money"},
    {"box": "25",  "label": "Taxable eligible dividends", "hint": "Line 12000 (grossed-up 38%).", "common": True,  "type": "money"},
    {"box": "26",  "label": "Federal DTC — eligible", "hint": "Line 40425.", "common": True,  "type": "money"},
    {"box": "27",  "label": "Foreign currency", "hint": "ISO code.", "common": False, "type": "string"},
]

# T5008 — Statement of Securities Transactions
T5008 = [
    {"box": "13",  "label": "Foreign currency", "hint": "", "common": False, "type": "string"},
    {"box": "14",  "label": "Date of disposition (YYYY-MM-DD)", "hint": "", "common": False, "type": "string"},
    {"box": "15",  "label": "Type code of securities", "hint": "SHS, BON, etc.", "common": False, "type": "string"},
    {"box": "16",  "label": "Quantity of securities", "hint": "", "common": False, "type": "money"},
    {"box": "17",  "label": "Identification of securities", "hint": "Ticker / name.", "common": False, "type": "string"},
    {"box": "20",  "label": "Cost or book value (ACB)", "hint": "Schedule 3 component.", "common": True,  "type": "money"},
    {"box": "21",  "label": "Proceeds of disposition", "hint": "Schedule 3.", "common": True,  "type": "money"},
]

# T5013 — Partnership income
T5013 = [
    {"box": "104", "label": "Limited partner business income (loss)", "hint": "Line 12200.", "common": True,  "type": "money"},
    {"box": "107", "label": "Limited partner rental income (loss)", "hint": "", "common": False, "type": "money"},
    {"box": "110", "label": "Total Cdn & foreign net business income", "hint": "", "common": False, "type": "money"},
    {"box": "116", "label": "Business income (loss)", "hint": "", "common": False, "type": "money"},
    {"box": "120", "label": "Professional income (loss)", "hint": "", "common": False, "type": "money"},
    {"box": "122", "label": "Commission income (loss)", "hint": "", "common": False, "type": "money"},
    {"box": "124", "label": "Farming income (loss)", "hint": "", "common": False, "type": "money"},
    {"box": "126", "label": "Fishing income (loss)", "hint": "", "common": False, "type": "money"},
    {"box": "128", "label": "Interest from Canadian sources", "hint": "Line 12100.", "common": False, "type": "money"},
    {"box": "132", "label": "Actual eligible dividends", "hint": "", "common": False, "type": "money"},
    {"box": "133", "label": "Taxable eligible dividends", "hint": "Line 12000.", "common": False, "type": "money"},
    {"box": "134", "label": "DTC for eligible dividends", "hint": "Line 40425.", "common": False, "type": "money"},
    {"box": "151", "label": "Capital gains (losses) — Cdn sources", "hint": "Schedule 3.", "common": True,  "type": "money"},
    {"box": "153", "label": "Other capital gains (losses)", "hint": "", "common": False, "type": "money"},
    {"box": "171", "label": "Foreign tax paid — non-business", "hint": "", "common": False, "type": "money"},
    {"box": "173", "label": "Foreign tax paid — business", "hint": "", "common": False, "type": "money"},
]

# T2202 — Tuition and Enrolment Certificate
T2202 = [
    {"box": "A",   "label": "Tuition fees paid", "hint": "Eligible amount; Schedule 11.", "common": True,  "type": "money"},
    {"box": "B",   "label": "Months part-time", "hint": "", "common": True,  "type": "int"},
    {"box": "C",   "label": "Months full-time", "hint": "", "common": True,  "type": "int"},
]

# T5007 — Workers' Compensation / Social Assistance / GIS
T5007 = [
    {"box": "10",  "label": "Workers' compensation benefits", "hint": "Line 14400.", "common": True,  "type": "money"},
    {"box": "11",  "label": "Social assistance payments", "hint": "Line 14500.", "common": True,  "type": "money"},
    {"box": "12",  "label": "Federal supplements paid", "hint": "Line 14600.", "common": False, "type": "money"},
]

# RC62 — Universal Child Care Benefit
RC62 = [
    {"box": "10",  "label": "UCCB amount", "hint": "Line 11700.", "common": True,  "type": "money"},
    {"box": "12",  "label": "Tax deducted", "hint": "", "common": False, "type": "money"},
]

# NR4 — Statement of Amounts Paid to Non-Residents
NR4 = [
    {"box": "14",  "label": "Income code", "hint": "", "common": False, "type": "code"},
    {"box": "15",  "label": "Currency code", "hint": "", "common": False, "type": "string"},
    {"box": "16",  "label": "Gross income", "hint": "", "common": True,  "type": "money"},
    {"box": "17",  "label": "Non-resident tax withheld", "hint": "", "common": True,  "type": "money"},
    {"box": "18",  "label": "Exemption code", "hint": "", "common": False, "type": "string"},
]

# T3 — Statement of Trust Income Allocations and Designations
T3 = [
    {"box": "21",  "label": "Capital gains", "hint": "Schedule 3.", "common": True,  "type": "money"},
    {"box": "22",  "label": "Lump-sum pension payments", "hint": "", "common": False, "type": "money"},
    {"box": "23",  "label": "Actual non-eligible dividends", "hint": "", "common": False, "type": "money"},
    {"box": "24",  "label": "Foreign business income", "hint": "", "common": False, "type": "money"},
    {"box": "25",  "label": "Foreign non-business income", "hint": "", "common": False, "type": "money"},
    {"box": "26",  "label": "Other income (interest)", "hint": "Line 12100.", "common": True,  "type": "money"},
    {"box": "30",  "label": "Capital gains eligible for deduction", "hint": "LCGE-eligible.", "common": False, "type": "money"},
    {"box": "31",  "label": "Qualifying pension income", "hint": "", "common": False, "type": "money"},
    {"box": "32",  "label": "Taxable non-eligible dividends", "hint": "Line 12010.", "common": False, "type": "money"},
    {"box": "33",  "label": "Foreign business income tax paid", "hint": "", "common": False, "type": "money"},
    {"box": "34",  "label": "Foreign non-business tax paid", "hint": "Line 40500.", "common": False, "type": "money"},
    {"box": "39",  "label": "DTC — non-eligible dividends", "hint": "", "common": False, "type": "money"},
    {"box": "49",  "label": "Actual eligible dividends", "hint": "", "common": False, "type": "money"},
    {"box": "50",  "label": "DTC — eligible dividends", "hint": "Line 40425.", "common": False, "type": "money"},
    {"box": "51",  "label": "Taxable eligible dividends", "hint": "Line 12000.", "common": True,  "type": "money"},
]


# --- T4PS — Employee Profit-Sharing Plan ---
T4PS = [
    {"box": "30", "label": "Capital gains (losses)", "hint": "Schedule 3.", "common": True,  "type": "money"},
    {"box": "34", "label": "Eligible dividends — taxable amount", "hint": "Line 12000.", "common": True, "type": "money"},
    {"box": "35", "label": "Other than eligible dividends — taxable", "hint": "Line 12010.", "common": True, "type": "money"},
    {"box": "37", "label": "Foreign non-business income", "hint": "Line 12100.", "common": False, "type": "money"},
    {"box": "38", "label": "Foreign business income", "hint": "Line 13500.", "common": False, "type": "money"},
    {"box": "39", "label": "Foreign non-business tax paid", "hint": "Line 40500.", "common": False, "type": "money"},
    {"box": "41", "label": "EPSP excess contributions", "hint": "Subject to specified employee tax.", "common": False, "type": "money"},
]

# --- T5018 — Statement of Contract Payments (subcontractors) ---
T5018 = [
    {"box": "22", "label": "Construction subcontractor payments", "hint": "Self-employment income — line 13499.", "common": True, "type": "money"},
]

# --- TL11A — Tuition and Enrolment Certificate, university outside Canada ---
TL11A = [
    {"box": "A", "label": "Eligible tuition fees", "hint": "Schedule 11 / line 32300.", "common": True, "type": "money"},
    {"box": "B", "label": "Number of months of study", "hint": "Used for some provincial credits.", "common": True, "type": "int"},
]
# TL11B/C/D have the same shape as TL11A
TL11B = list(TL11A)
TL11C = list(TL11A)
TL11D = list(TL11A)

# --- RL-1 — Quebec Relevé 1, employment income ---
RL1 = [
    {"box": "A", "label": "Employment income (gross)", "hint": "TP-1 line 101 — total employment income.", "common": True, "type": "money"},
    {"box": "B", "label": "QPP contribution", "hint": "TP-1 line 207 (enhanced) + line 397 (base).", "common": True, "type": "money"},
    {"box": "C", "label": "QPIP premium", "hint": "TP-1 line 451.", "common": True, "type": "money"},
    {"box": "D", "label": "Employee RPP contribution", "hint": "TP-1 line 205.", "common": False, "type": "money"},
    {"box": "E", "label": "Quebec income tax withheld", "hint": "TP-1 line 459.", "common": True, "type": "money"},
    {"box": "F", "label": "Union dues", "hint": "TP-1 line 248.", "common": False, "type": "money"},
    {"box": "G", "label": "Pensionable salary under QPP", "hint": "Used to verify QPP base.", "common": False, "type": "money"},
    {"box": "H", "label": "QPIP-insurable earnings", "hint": "", "common": False, "type": "money"},
    {"box": "I", "label": "Salary subject to QPIP premium", "hint": "", "common": False, "type": "money"},
    {"box": "J", "label": "Private health services plan contributions", "hint": "", "common": False, "type": "money"},
    {"box": "K", "label": "Trips made by employee in remote area", "hint": "", "common": False, "type": "money"},
    {"box": "L", "label": "Other benefits", "hint": "", "common": False, "type": "money"},
    {"box": "M", "label": "Commissions included in box A", "hint": "", "common": False, "type": "money"},
    {"box": "N", "label": "Charitable donations made through payroll", "hint": "", "common": False, "type": "money"},
]

# --- RL-2 — Quebec Relevé 2, retirement and annuity income ---
RL2 = [
    {"box": "A", "label": "Pension income (RRIF / RRSP / DPSP)", "hint": "TP-1 line 110.", "common": True, "type": "money"},
    {"box": "B", "label": "Other annuity / LIF payments", "hint": "TP-1 line 110.", "common": False, "type": "money"},
    {"box": "C", "label": "QPP retirement benefits", "hint": "TP-1 line 108.", "common": True, "type": "money"},
    {"box": "D", "label": "QPP disability benefits", "hint": "TP-1 line 114.", "common": False, "type": "money"},
    {"box": "E", "label": "Death benefit (taxable)", "hint": "", "common": False, "type": "money"},
    {"box": "J", "label": "Quebec income tax withheld", "hint": "TP-1 line 459.", "common": True, "type": "money"},
    {"box": "L", "label": "Foreign pension income", "hint": "", "common": False, "type": "money"},
]

# --- RL-3 — Quebec Relevé 3, investment income ---
RL3 = [
    {"box": "A1", "label": "Ordinary dividends — actual", "hint": "Grossed up 15% on TP-1 line 120.", "common": True, "type": "money"},
    {"box": "A2", "label": "Eligible dividends — actual", "hint": "Grossed up 38% on TP-1 line 120.", "common": True, "type": "money"},
    {"box": "C",  "label": "Interest from Canadian sources", "hint": "TP-1 line 130.", "common": True, "type": "money"},
    {"box": "D",  "label": "Foreign income (gross)", "hint": "TP-1 line 130.", "common": False, "type": "money"},
    {"box": "E",  "label": "Foreign income tax withheld", "hint": "", "common": False, "type": "money"},
    {"box": "F",  "label": "Quebec income tax withheld", "hint": "TP-1 line 459.", "common": False, "type": "money"},
    {"box": "G",  "label": "Capital gain dividends", "hint": "TP-1 line 128.", "common": False, "type": "money"},
    {"box": "H",  "label": "Other investment income", "hint": "TP-1 line 130.", "common": False, "type": "money"},
]


SCHEMAS: dict[str, list[dict]] = {
    "T4":         T4,
    "T4A":        T4A,
    "T4A(OAS)":   T4A_OAS,
    "T4A(P)":     T4A_P,
    "T4E":        T4E,
    "T4FHSA":     T4FHSA,
    "T4RIF":      T4RIF,
    "T4RSP":      T4RSP,
    "T4PS":       T4PS,
    "T5":         T5,
    "T5008":      T5008,
    "T5013":      T5013,
    "T5018":      T5018,
    "T2202":      T2202,
    "T5007":      T5007,
    "RC62":       RC62,
    "NR4":        NR4,
    "T3":         T3,
    "TL11A":      TL11A,
    "TL11B":      TL11B,
    "TL11C":      TL11C,
    "TL11D":      TL11D,
    "RL-1":       RL1,
    "RL-2":       RL2,
    "RL-3":       RL3,
}


def schema_for(slip_type: str) -> list[dict]:
    """Return the schema for a slip type, or empty list if unknown."""
    return SCHEMAS.get(slip_type, [])


def slip_types() -> list[str]:
    """Ordered list of slip types we have schemas for."""
    return list(SCHEMAS.keys())


SLIP_TITLES = {
    "T4":       "T4 — Employment income",
    "T4A":      "T4A — Pension / other income",
    "T4A(OAS)": "T4A(OAS) — Old Age Security",
    "T4A(P)":   "T4A(P) — CPP / QPP benefits",
    "T4E":      "T4E — Employment Insurance",
    "T4FHSA":   "T4FHSA — First Home Savings Account",
    "T4RIF":    "T4RIF — RRIF income",
    "T4RSP":    "T4RSP — RRSP income",
    "T4PS":     "T4PS — Employee profit-sharing plan",
    "T5":       "T5 — Investment income",
    "T5008":    "T5008 — Securities transaction",
    "T5013":    "T5013 — Partnership income",
    "T5018":    "T5018 — Subcontractor income",
    "T2202":    "T2202 — Tuition / enrolment",
    "T5007":    "T5007 — Workers' comp / social assistance",
    "RC62":     "RC62 — UCCB",
    "NR4":      "NR4 — Non-resident",
    "T3":       "T3 — Trust income",
    "TL11A":    "TL11A — Tuition (university outside Canada)",
    "TL11B":    "TL11B — Tuition (U.S. commuter)",
    "TL11C":    "TL11C — Tuition (cross-border commuter)",
    "TL11D":    "TL11D — Tuition (other foreign institution)",
    "RL-1":     "RL-1 — Quebec employment income",
    "RL-2":     "RL-2 — Quebec retirement / annuity",
    "RL-3":     "RL-3 — Quebec investment income",
}
