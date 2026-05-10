"""Trust audit Pass 4 — niche schedules + 21-year deemed disposition.

Targets:
  1. T3 Schedule 2 — capital gain reserve continuity
  2. T3 Schedule 10 — Part XII.2 tax (40%)
  3. T3 21-year deemed disposition
  4. T3 Schedule 3 — eligible taxable cap gains (QSBC)
  5. T3 Schedule 5 — spousal trust attribution
  6. T3 Schedule 7 — pension benefits
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import Engine  # noqa: E402

DIST_TRUST = ROOT / "data" / "trust"


def run_case(label, scenario, expected, tol_cents=1.0, also_check_state=None):
    eng = Engine(year=scenario["year"], dist_dir=DIST_TRUST)
    r = eng.compute(scenario)
    fails = []
    for form_line, exp in expected.items():
        if "." in form_line:
            form, line = form_line.split(".", 1)
        else:
            form, line = "T3", form_line
        actual = r._compute_line(form, line)
        diff = abs(float(actual) - float(exp))
        if diff > tol_cents / 100:
            fails.append((form, line, exp, actual, diff))
    if also_check_state:
        state = r.state_out()
        for k, exp in also_check_state.items():
            actual = float(state.get(k, 0) or 0)
            diff = abs(actual - float(exp))
            if diff > tol_cents / 100:
                fails.append(("state_out", k, exp, actual, diff))
    marker = "PASS" if not fails else "FAIL"
    print(f"  [{marker}] {label}")
    for form, ln, exp, actual, d in fails:
        print(f"      {form}.{ln}: hand={exp:.2f}, engine={actual:.2f}, diff=${d:.2f}")
    return len(fails)


def main():
    print("=" * 78)
    print("Trust audit Pass 4 — niche schedules + 21-year deemed disposition")
    print("=" * 78)
    fails = 0

    # =====================================================================
    # 1. T3 Schedule 2 — capital gain reserve
    # =====================================================================
    print()
    print("-- T3 Schedule 2 (capital gain reserve) --")
    fails += run_case(
        "Y1: $50K reserve added → close $50K",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON"},
         "state_in": {"trust_capital_gain_reserve": 0},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_SCHEDULE_2": {"capital_gain_reserve_addition": 50000,
                                "capital_gain_reserve_used": 0},
         }},
        {"T3_SCHEDULE_2.capital_gain_reserve_close": 50000},
        also_check_state={"trust_capital_gain_reserve": 50000}
    )

    # =====================================================================
    # 2. T3 Schedule 10 — Part XII.2 tax
    # =====================================================================
    # $30K to non-resident beneficiary → 40% × $30K = $12K
    print()
    print("-- T3 Schedule 10 (Part XII.2 tax 40%) --")
    fails += run_case(
        "$30K paid to designated beneficiary → 40% = $12K Part XII.2 tax",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON"},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_SCHEDULE_10": {"designated_income": 30000},
         }},
        {"T3_SCHEDULE_10.part_xii_2_tax": 12000}
    )

    # =====================================================================
    # 3. 21-year deemed disposition
    # =====================================================================
    # Trust 21st anniversary, FMV $1M, ACB $200K → deemed gain $800K
    # Taxable portion = $800K × 50% = $400K
    print()
    print("-- 21-year deemed disposition --")
    fails += run_case(
        "21-yr anniversary: FMV $1M, ACB $200K → $400K taxable gain",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "is_21_year_anniversary": True},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_DEEMED_DISP": {"fmv_capital_property": 1000000,
                                 "acb_capital_property": 200000},
         }},
        {
            "T3_DEEMED_DISP.deemed_capital_gain": 800000,
            "T3_DEEMED_DISP.deemed_taxable_gain": 400000,
        }
    )

    fails += run_case(
        "Not 21-yr anniversary: deemed gain = 0",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "is_21_year_anniversary": False},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_DEEMED_DISP": {"fmv_capital_property": 1000000,
                                 "acb_capital_property": 200000},
         }},
        {"T3_DEEMED_DISP.deemed_capital_gain": 0,
         "T3_DEEMED_DISP.deemed_taxable_gain": 0}
    )

    # =====================================================================
    # 4. T3 Schedule 3 — eligible taxable cap gains (QSBC)
    # =====================================================================
    print()
    print("-- T3 Schedule 3 (QSBC eligible gains) --")
    fails += run_case(
        "QSBC $100K + QFP $50K → $150K eligible",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON"},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_SCHEDULE_3": {"qsbc_gain": 100000, "qfp_gain": 50000},
         }},
        {"T3_SCHEDULE_3.total_eligible_gain": 150000}
    )

    # =====================================================================
    # 5. T3 Schedule 5 — spousal trust attribution
    # =====================================================================
    print()
    print("-- T3 Schedule 5 (spousal trust check) --")
    fails += run_case(
        "Type 5 spousal trust: trust_type_check = 1",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON"},
         "manual": {"T3": {"trust_type": 5}}},
        {"T3_SCHEDULE_5.trust_type_check": 1}
    )
    fails += run_case(
        "Type 1 inter vivos: trust_type_check = 0",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON"},
         "manual": {"T3": {"trust_type": 1}}},
        {"T3_SCHEDULE_5.trust_type_check": 0}
    )

    # =====================================================================
    # 6. T3 Schedule 7 — pension benefits
    # =====================================================================
    print()
    print("-- T3 Schedule 7 (pension benefits) --")
    fails += run_case(
        "$30K pension benefits paid → eligible for credit on personal return",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON"},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_SCHEDULE_7": {"pension_benefits_paid": 30000},
         }},
        {"T3_SCHEDULE_7.pension_eligible_for_credit": 30000}
    )

    print()
    print(f"=== Trust Pass 4: {fails} line(s) failed ===")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
