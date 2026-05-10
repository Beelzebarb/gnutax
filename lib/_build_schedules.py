"""Build declarative models for the major T1 schedules and supporting forms.

Schedules covered:
  - Schedule 3 (Capital gains)        -> T1 line 12700
  - Schedule 7 (RRSP/PRPP/SPP)        -> T1 line 20800
  - Schedule 8 (CPP/QPP contributions)-> T1 lines 22200, 22215, 30800, 31000, 42100
  - Schedule 9 (Donations and gifts)  -> T1 line 34900
  - Schedule 11 (Tuition/education)   -> T1 line 32300

Other forms:
  - T2125 (Self-employment)           -> T1 line 13500
  - T776  (Rental income)             -> T1 line 12600
  - T1135 (Foreign income verification, info only)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "lib" / "forms"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def write_form(form_code: str, declarative: dict) -> None:
    p = OUT_DIR / f"{form_code.lower()}.declarative.json"
    p.write_text(json.dumps(declarative, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  wrote {p.name}  ({len(declarative.get('lines', {}))} lines)")


# =================== SCHEDULE 3 ===================
sch3 = {
    "form_code": "Schedule_3",
    "title": "Capital Gains (or Losses)",
    "form_type": "schedule",
    "feeds_form": "T1",
    "feeds_line": "12700",
    "applicable_years": list(range(2018, 2027)),
    "structure": {
        "sections": [
            {"id": 1, "title": "Real estate, depreciable property, and other properties"},
            {"id": 2, "title": "Mutual fund units, deferral of eligible small business corporation shares, and other shares including publicly traded shares"},
            {"id": 3, "title": "Bonds, debentures, promissory notes, crypto-assets, and other similar properties"},
            {"id": 4, "title": "Real estate, depreciable property, and other properties — flipped property"},
            {"id": 5, "title": "Personal-use property"},
            {"id": 6, "title": "Listed personal property (LPP)"},
            {"id": 7, "title": "Information slips - Capital gains (or losses)"},
        ],
    },
    "lines": {
        "13800": {"title": "Real estate proceeds of disposition", "type": "money",
                   "source": {"kind": "manual_entry"}, "section": 1},
        "13801": {"title": "Real estate adjusted cost base",      "type": "money",
                   "source": {"kind": "manual_entry"}, "section": 1},
        "13802": {"title": "Real estate outlays and expenses",    "type": "money",
                   "source": {"kind": "manual_entry"}, "section": 1},
        "13803": {"title": "Real estate gain or loss", "type": "money", "section": 1,
                   "source": {"kind": "computed", "formula": "line(13800) - line(13801) - line(13802)"}},
        "15300": {"title": "Total capital gains (or losses) from real estate", "type": "money", "section": 1,
                   "source": {"kind": "manual_entry"}},
        "15400": {"title": "Total capital gains from publicly traded shares & mutual fund units", "type": "money", "section": 2,
                   "source": {"kind": "manual_entry"}},
        "15500": {"title": "Total capital gains from bonds, crypto, etc.", "type": "money", "section": 3,
                   "source": {"kind": "manual_entry"}},
        "17400": {"title": "T5008 capital gains slip total", "type": "money",
                   "source": {"kind": "slip_sum", "slip": "T5008", "box": "21"}},
        "17600": {"title": "Capital gains from T-slips (T3, T5, T5013, T4PS)", "type": "money",
                   "source": {"kind": "computed", "components": [
                       {"kind": "slip_sum", "slip": "T3", "box": "21"},
                       {"kind": "slip_sum", "slip": "T5", "box": "18"},
                       {"kind": "slip_sum", "slip": "T5013", "box": "151"},
                   ]}},
        "19700": {"title": "Total capital gains (or losses) for the year", "type": "money",
                   "source": {"kind": "computed",
                               "formula": "line(15300) + line(15400) + line(15500) + line(17400) + line(17600)",
                               "comment": "Sum of section totals + slip-aggregated capital gains. Manual override on Schedule_3.19700 takes precedence for users with custom dispositions."}},
        "19900": {"title": "Taxable capital gains",
                   "type": "money",
                   "source": {"kind": "computed",
                               "formula": "non_neg(line(19700) * 0.5)",
                               "feeds_t1_line": "12700",
                               "comment": "ITA s.38: 50% inclusion rate. Floored at 0 — per s.111(1)(b) excess allowable capital losses become net capital loss carryovers (T1A), deductible only against capital gains in other years, not current-year other-source income."}},
    },
}
write_form("schedule_3", sch3)


# =================== SCHEDULE 7 ===================
sch7 = {
    "form_code": "Schedule_7",
    "title": "RRSP, PRPP, and SPP Contributions and Deduction",
    "form_type": "schedule",
    "feeds_form": "T1",
    "feeds_line": "20800",
    "applicable_years": list(range(2018, 2027)),
    "structure": {
        "parts": [
            {"id": "A", "title": "Contributions"},
            {"id": "B", "title": "Repayments under the HBP and LLP"},
            {"id": "C", "title": "RRSP/PRPP/SPP deduction"},
            {"id": "D", "title": "Unused contributions"},
            {"id": "E", "title": "Withdrawals (HBP/LLP)"},
        ],
    },
    "lines": {
        "24500": {"title": "Total RRSP/PRPP/SPP contributions", "type": "money",
                   "source": {"kind": "manual_entry"}},
        "24600": {"title": "Contributions to your spousal RRSP", "type": "money",
                   "source": {"kind": "manual_entry"}},
        "24640": {"title": "Unused contributions from prior years (carry-forward)", "type": "money",
                   "source": {"kind": "manual_entry"}},
        "24500_minus_repayments": {
            "title": "Contributions available to deduct (after HBP/LLP designations)",
            "type": "money",
            "source": {"kind": "computed", "formula": "line_24500 - HBP_designated - LLP_designated"},
        },
        "24640_total": {"title": "Available contributions", "type": "money",
                         "source": {"kind": "computed", "formula": "line_24500_after + line_24640"}},
        "24700": {"title": "Total RRSP/PRPP/SPP deduction (claim on T1 line 20800)",
                   "type": "money",
                   "source": {"kind": "computed",
                               "formula": "min(rrsp_deduction_limit, available_contributions)",
                               "feeds_t1_line": "20800"}},
    },
}
write_form("schedule_7", sch7)


# =================== SCHEDULE 8 ===================
sch8 = {
    "form_code": "Schedule_8",
    "title": "Canada Pension Plan / Quebec Pension Plan Contributions",
    "form_type": "schedule",
    "feeds_form": "T1",
    "feeds_lines": ["22200", "22215", "30800", "31000", "42100"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "50339": {"title": "Total CPP/QPP pensionable earnings (employment)",
                   "type": "money",
                   "source": {"kind": "computed", "components": [
                       {"kind": "slip_sum", "slip": "T4", "box": "26"},
                   ]}},
        "30800": {"title": "Base CPP/QPP contributions through employment",
                   "type": "money",
                   "source": {"kind": "computed",
                               "formula": "min(line_50339 * @rates.cpp.rate_employee_employer * base_portion, @rates.cpp.max_contribution_employee)",
                               "feeds_t1_line": "30800"}},
        "31000": {"title": "Base CPP/QPP contributions on self-employment income",
                   "type": "money",
                   "source": {"kind": "manual_entry",
                               "feeds_t1_line": "31000",
                               "comment": "Computed from self-employment net business income via Schedule 8 worksheet. Manual until full Sch 8 wired."}},
        "22200": {"title": "Deduction for CPP/QPP contributions on self-employment (50% of line 31000)",
                   "type": "money",
                   "source": {"kind": "computed", "formula": "line(31000) * 0.5", "feeds_t1_line": "22200"}},
        "22215": {"title": "Deduction for CPP/QPP enhanced contributions on employment income",
                   "type": "money",
                   "source": {"kind": "manual_entry",
                               "feeds_t1_line": "22215",
                               "comment": "T4 box 16 enhanced portion (1% in 2024+, 2% in 2025+). Manual until inferred from CPP rates."}},
        "44800": {"title": "CPP/QPP overpayment", "type": "money",
                   "source": {"kind": "computed", "feeds_t1_line": "44800"}},
        "42100": {"title": "CPP contributions payable on self-employment",
                   "type": "money",
                   "source": {"kind": "computed", "formula": "line_31000",
                               "feeds_t1_line": "42100"}},
    },
}
write_form("schedule_8", sch8)


# =================== SCHEDULE 9 ===================
sch9 = {
    "form_code": "Schedule_9",
    "title": "Donations and Gifts",
    "form_type": "schedule",
    "feeds_form": "T1",
    "feeds_line": "34900",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "33700": {"title": "Total donations to registered charities + government", "type": "money",
                   "source": {"kind": "slip_sum", "slip": "T4", "box": "46"}},
        "33500_pct": {"title": "Donations limit (75% of net income, 100% in year of death)",
                       "type": "money",
                       "source": {"kind": "computed", "formula": "line('T1', 23600) * 0.75"}},
        "34000": {"title": "Eligible amount of charitable donations claimed", "type": "money",
                   "source": {"kind": "computed", "formula": "min(line(33700), line('33500_pct'))"}},
        "34200": {"title": "Cultural and ecological gifts", "type": "money",
                   "source": {"kind": "manual_entry"}},
        "34900": {"title": "Donations and gifts (federal credit)",
                   "type": "money",
                   "source": {"kind": "computed",
                               "formula": "min(line(34000), 200) * 0.15 + max(0, line(34000) - 200) * 0.29 + line(34200) * 0.33",
                               "feeds_t1_line": "34900",
                               "comment": "ITA s.118.1: 15% on first $200; 29% on remainder (or 33% if income above the 33% bracket); 33% on cultural/ecological gifts."}},
    },
}
write_form("schedule_9", sch9)


# =================== SCHEDULE 11 ===================
sch11 = {
    "form_code": "Schedule_11",
    "title": "Federal Tuition, Education, and Textbook Amounts and Canada Training Credit",
    "form_type": "schedule",
    "feeds_form": "T1",
    "feeds_line": "32300",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "32000": {"title": "Eligible tuition fees paid for the year",
                   "type": "money",
                   "source": {"kind": "slip_sum", "slip": "T2202", "box": "Eligible tuition fees"}},
        "32001": {"title": "Tuition transferred to designated person", "type": "money"},
        "32100": {"title": "Education and textbook amounts (pre-2017 carry-forward)", "type": "money"},
        "32200": {"title": "Total tuition + carry-forward available", "type": "money",
                   "source": {"kind": "computed", "formula": "line(32000) + line('carry_forward_prior')"}},
        "carry_forward_prior": {"title": "Unused tuition carry-forward from prior years",
                                  "type": "money", "source": {"kind": "manual_entry"}},
        "32300": {"title": "Tuition, education, textbook amounts claimed",
                   "type": "money",
                   "source": {"kind": "manual_entry",
                               "feeds_t1_line": "32300",
                               "comment": "Limited by taxable income before credits; user enters claimed amount."}},
        "45350": {"title": "Canada training credit (refundable)",
                   "type": "money",
                   "source": {"kind": "manual_entry",
                               "feeds_t1_line": "45350",
                               "comment": "Min of (50% of tuition, accumulated CTC balance). Manual until balance tracking added."}},
    },
}
write_form("schedule_11", sch11)


# =================== T2125 ===================
t2125 = {
    "form_code": "T2125",
    "title": "Statement of Business or Professional Activities",
    "form_type": "supporting_statement",
    "feeds_form": "T1",
    "feeds_line": "13500",
    "applicable_years": list(range(2018, 2027)),
    "structure": {
        "parts": [
            {"id": 1, "title": "Identification (business info, NAICS code, fiscal period)"},
            {"id": 2, "title": "Internet business activities"},
            {"id": 3, "title": "Income (Part 3A: business / Part 3B: professional / Part 3C: commissions)"},
            {"id": 4, "title": "Cost of goods sold and gross profit (business only)"},
            {"id": 5, "title": "Net income (loss) before adjustments — expenses"},
            {"id": 6, "title": "Your net income (loss) — partnership share, GST/HST etc."},
            {"id": 7, "title": "Capital cost allowance"},
            {"id": 8, "title": "Business-use-of-home expenses"},
            {"id": 9, "title": "Vehicle expenses"},
        ],
    },
    "lines": {
        "8000":  {"title": "Sales, commissions, or fees", "type": "money", "source": {"kind": "manual_entry"}},
        "8290":  {"title": "Reserves deducted last year", "type": "money", "source": {"kind": "manual_entry"}},
        "8230":  {"title": "Other income", "type": "money", "source": {"kind": "manual_entry"}},
        "8299":  {"title": "Gross business income / fees", "type": "money",
                    "source": {"kind": "computed", "formula": "line_8000 + line_8290 + line_8230"}},
        "8518":  {"title": "Cost of goods sold (closing inventory + purchases - opening inventory)", "type": "money"},
        "8519":  {"title": "Gross profit", "type": "money",
                    "source": {"kind": "computed", "formula": "line_8299 - line_8518"}},
        "9368":  {"title": "Total expenses", "type": "money",
                    "source": {"kind": "computed", "formula": "sum_expense_lines(8521..9270)"}},
        "9369":  {"title": "Net income (loss) before adjustments",
                    "type": "money",
                    "source": {"kind": "computed", "formula": "line_8519 - line_9368"}},
        "9931":  {"title": "Your share of net income (loss) (partnership)", "type": "money"},
        "9943":  {"title": "Other amounts deductible from your share", "type": "money"},
        "9945":  {"title": "Business-use-of-home expenses", "type": "money"},
        "9946":  {"title": "Your net income (loss) — bottom of T2125",
                    "type": "money",
                    "source": {"kind": "computed",
                                "formula": "line_9931 - line_9943 - line_9945",
                                "feeds_t1_line": "13500"}},
    },
}
write_form("t2125", t2125)


# =================== T776 ===================
t776 = {
    "form_code": "T776",
    "title": "Statement of Real Estate Rentals",
    "form_type": "supporting_statement",
    "feeds_form": "T1",
    "feeds_line": "12600",
    "applicable_years": list(range(2018, 2027)),
    "structure": {
        "parts": [
            {"id": 1, "title": "Identification"},
            {"id": 2, "title": "Details of other co-owners and partners"},
            {"id": 3, "title": "Income"},
            {"id": 4, "title": "Expenses"},
            {"id": 5, "title": "Capital cost allowance"},
            {"id": 6, "title": "Summary"},
        ],
    },
    "lines": {
        "8141":  {"title": "Gross rents", "type": "money", "source": {"kind": "manual_entry"}},
        "8230":  {"title": "Other income", "type": "money", "source": {"kind": "manual_entry"}},
        "8299":  {"title": "Total gross rental income", "type": "money",
                    "source": {"kind": "computed", "formula": "line(8141) + line(8230)"}},
        "9281":  {"title": "Motor vehicle expenses", "type": "money", "source": {"kind": "manual_entry"}},
        "9947":  {"title": "Total expenses", "type": "money",
                    "source": {"kind": "manual_entry",
                                "comment": "Sum of T776 expense lines 8521 through 9281; manual until line-by-line input wired."}},
        "9369":  {"title": "Net income (loss) before adjustments", "type": "money",
                    "source": {"kind": "computed", "formula": "line(8299) - line(9947)"}},
        "9946":  {"title": "Your net rental income (loss) — bottom of T776", "type": "money",
                    "source": {"kind": "manual_entry",
                                "feeds_t1_line": "12600",
                                "comment": "Net rental income after share-to-co-owners and CCA. Manual entry from completed T776."}},
    },
}
write_form("t776", t776)


# =================== T1135 (info only) ===================
t1135 = {
    "form_code": "T1135",
    "title": "Foreign Income Verification Statement",
    "form_type": "information_return",
    "applicable_years": list(range(2018, 2027)),
    "trigger_threshold": 100000,
    "trigger_currency": "CAD",
    "trigger_description": "Required if total cost of specified foreign property held at any time in the year exceeded $100,000 CAD.",
    "lines": {
        "category_1": {"title": "Funds held outside Canada", "type": "money_with_country"},
        "category_2": {"title": "Shares of non-resident corporations (other than foreign affiliates)", "type": "money_with_country"},
        "category_3": {"title": "Indebtedness owed by non-resident", "type": "money_with_country"},
        "category_4": {"title": "Interests in non-resident trusts", "type": "money_with_country"},
        "category_5": {"title": "Real property outside Canada (other than personal use)", "type": "money_with_country"},
        "category_6": {"title": "Other property outside Canada", "type": "money_with_country"},
        "category_7": {"title": "Property held in an account with a Canadian registered securities dealer or trust company", "type": "money_summary"},
    },
}
write_form("t1135", t1135)

print("\nAll schedule + supporting form declaratives written.")
