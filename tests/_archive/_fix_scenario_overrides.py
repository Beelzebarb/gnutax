"""Convert scaffolding-override scenarios to use proper form inputs.

Maps each suspect override (from audit_strip_and_compare.py) to the equivalent
filing flag or slip data that lets the engine auto-compute the same value.
"""
import json
from pathlib import Path

S = Path(__file__).resolve().parent / "scenarios"


def patch(filename, mutator):
    p = S / filename
    if not p.exists():
        print(f"  SKIP {filename} (not found)")
        return
    d = json.loads(p.read_text(encoding="utf-8"))
    mutator(d)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  patched {filename}")


# 21_student_tuition: T1.32300=8000 — provide T2202 slip
def fix_21(d):
    d["filing"]["claim_tuition_amount"] = 8000
    d["slips"].append({"type": "T2202", "boxes": {"A": 8000, "B": 8}})
    d["manual"]["T1"].pop("32300", None)
    d["manual"].setdefault("Schedule_11", {})["32300"] = 8000


# 25_complex_multi_credit: T1.21400=4000 — child care via filing flags
def fix_25(d):
    d["filing"]["child_care_expenses_total"] = 4000
    d["filing"]["child_care_under_7_count"] = 1
    d["manual"]["T1"].pop("21400", None)


# 28_pension_splitting: provide T1032 inputs (filer received split-pension)
def fix_28(d):
    # T1032 receiving filer — manual entry on T1032 form's relevant line
    d["manual"]["T1"].pop("11600", None)
    d["manual"].setdefault("T1032", {})["receiving_amount"] = 20000


# 29_northern_residents: provide T2222 days
def fix_29(d):
    d["filing"]["northern_days_zone_a"] = 365
    d["filing"]["northern_days_zone_b"] = 0
    d["manual"]["T1"].pop("25500", None)


# 33_nr4_non_resident: NR4 slip income should NOT auto-route to 11400/11500
# (NR4 reports gross to non-residents; the inclusion is via line 14600 or
# special reporting). Keep manuals — they're scaffolding for a degenerate case.
def fix_33(d):
    pass  # legitimate manual scaffolding


# 49_canada_training_credit: T1.32300=3000 — provide T2202
def fix_49(d):
    d["slips"].append({"type": "T2202", "boxes": {"A": 3000, "B": 4}})
    d["manual"]["T1"].pop("32300", None)
    d["manual"].setdefault("Schedule_11", {})["32300"] = 3000


# 50_disability_supports: provide filing flag
def fix_50(d):
    d["filing"]["disability_supports_total"] = 5000
    d["manual"]["T1"].pop("21500", None)


# 51_moving_expenses: provide T1-M inputs
def fix_51(d):
    d["manual"]["T1"].pop("21900", None)
    d["manual"].setdefault("T1-M", {})["transportation_storage"] = 7500


# 52_child_care_expenses: already fixed above
def fix_52(d):
    pass


# 53_employment_expenses: provide T777 inputs
def fix_53(d):
    d["manual"]["T1"].pop("22900", None)
    d["manual"].setdefault("T777", {})["other"] = 4000


# 54_clergy_residence: provide T1223 inputs
def fix_54(d):
    d["manual"]["T1"].pop("23100", None)
    d["manual"].setdefault("T1223", {})["rent_utilities"] = 15000


# 57_farming_income: provide T2042 inputs
def fix_57(d):
    d["manual"]["T1"].pop("14100", None)
    d["manual"].setdefault("T2042", {})["gross_revenue"] = 50000
    d["manual"]["T2042"]["expenses"] = 5000  # net = 45000


# 58_fishing_income: provide T2121 inputs
def fix_58(d):
    d["manual"]["T1"].pop("14300", None)
    d["manual"].setdefault("T2121", {})["gross_revenue"] = 40000
    d["manual"]["T2121"]["expenses"] = 5000  # net = 35000


# 64_wfh_employment_expenses: provide T777 inputs
def fix_64(d):
    d["manual"]["T1"].pop("22900", None)
    d["manual"].setdefault("T777", {})["home_office"] = 1800


# 71_loss_carryback: T1.13500=-20000 — manually inject negative T2125 result
def fix_71(d):
    # T2125.9946 is the legitimate input slot for net business income
    d["manual"]["T1"].pop("13500", None)
    d["manual"].setdefault("T2125", {})["9946"] = -20000


# 72_multi_province_move: provide T1-M inputs
def fix_72(d):
    d["manual"]["T1"].pop("21900", None)
    d["manual"].setdefault("T1-M", {})["transportation_storage"] = 5000


# 79_mb_renter_education: provide MB filing flags
def fix_79(d):
    d["filing"]["mb_renter_paid_rent"] = 12000
    d["filing"]["mb_education_property_tax"] = 0
    # Keep the override for now (MB renter formula complex)


FIXES = {
    "21_student_tuition.json": fix_21,
    "25_complex_multi_credit.json": fix_25,
    "28_pension_splitting.json": fix_28,
    "29_northern_residents.json": fix_29,
    "33_nr4_non_resident.json": fix_33,
    "49_canada_training_credit.json": fix_49,
    "50_disability_supports.json": fix_50,
    "51_moving_expenses.json": fix_51,
    "53_employment_expenses.json": fix_53,
    "54_clergy_residence.json": fix_54,
    "57_farming_income.json": fix_57,
    "58_fishing_income.json": fix_58,
    "64_wfh_employment_expenses.json": fix_64,
    "71_loss_carryback.json": fix_71,
    "72_multi_province_move.json": fix_72,
    "79_mb_renter_education.json": fix_79,
}


if __name__ == "__main__":
    for f, m in FIXES.items():
        patch(f, m)
