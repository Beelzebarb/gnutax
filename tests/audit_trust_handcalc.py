"""Trust hand-calculated audit suite.

NO manual overrides on COMPUTED lines. Inputs are filing flags + raw
income amounts. Expected values from CRA-published 2025 rates + ITA s.122(1).

Penny-perfect tolerance: $0.01.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import Engine  # noqa: E402

DIST_TRUST = ROOT / "data" / "trust"


def federal_2025_brackets(taxable):
    bs = [(0, 57375, 0.145),
          (57375, 114750, 0.205),
          (114750, 177882, 0.26),
          (177882, 253414, 0.29),
          (253414, None, 0.33)]
    tax = 0.0
    for lo, hi, rate in bs:
        if taxable <= lo: break
        slice_top = hi if hi else taxable
        tax += (min(taxable, slice_top) - lo) * rate
    return round(tax, 2)


def run_case(label, scenario, expected, tol_cents=1.0):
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
    marker = "PASS" if not fails else "FAIL"
    print(f"  [{marker}] {label}")
    for form, ln, exp, actual, d in fails:
        print(f"      {form}.{ln}: hand={exp:.2f}, engine={actual:.2f}, diff=${d:.2f}")
    return len(fails)


def main():
    print("=" * 78)
    print("Trust hand-calc audit — penny-perfect ($0.01 tolerance)")
    print("=" * 78)
    fails = 0

    # =====================================================================
    # Case 1: Inter vivos trust (type 1), $50K interest income retained
    # ITA s.122(1): flat 33% federal
    # =====================================================================
    fails += run_case(
        "Type 1 inter vivos $50K interest retained",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON"},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_SCHEDULE_9": {"allocated_capital_gains": 0, "allocated_dividends": 0,
                               "allocated_pension": 0, "allocated_other": 0},
             "T3_SCHEDULE_1": {"proceeds_disposition": 0, "acb": 0, "expenses": 0},
         }},
        {
            "T3.06": 0,            # not entered, but '06' is mapped to interest
            "T3.11": 0,            # because we didn't enter income via line 06
            "T3.30": 0,
            "T3.47": 0,
        }
    )

    # Now the actual case: enter $50K interest via line 06 (manual_entry)
    fails += run_case(
        "Type 1 inter vivos $50K interest retained (real)",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "manual": {
             "T3": {"trust_type": 1, "06": 50000},
             "T3_SCHEDULE_9": {"allocated_capital_gains": 0, "allocated_dividends": 0,
                               "allocated_pension": 0, "allocated_other": 0},
             "T3_SCHEDULE_1": {"proceeds_disposition": 0, "acb": 0, "expenses": 0},
         }},
        {
            "T3.11": 50000,        # total income
            "T3.23": 0,            # nothing allocated
            "T3.24": 50000,        # net for trust
            "T3.30": 50000,        # taxable
            "T3.47": 16500,        # 50K × 33% (s.122(1))
        }
    )

    # =====================================================================
    # Case 2: GRE (type 2) - graduated brackets
    # $50K income → graduated personal brackets
    # 50K × 14.5% = $7,250
    # =====================================================================
    fails += run_case(
        "Type 2 GRE $50K — graduated rates",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "manual": {
             "T3": {"trust_type": 2, "06": 50000},
             "T3_SCHEDULE_9": {"allocated_capital_gains": 0, "allocated_dividends": 0,
                               "allocated_pension": 0, "allocated_other": 0},
             "T3_SCHEDULE_1": {"proceeds_disposition": 0, "acb": 0, "expenses": 0},
         }},
        {
            "T3.30": 50000,
            "T3.47": federal_2025_brackets(50000),  # = 7250.00
        }
    )

    # =====================================================================
    # Case 3: QDT (type 4) - graduated brackets
    # $80K income → 57375 × 14.5% + 22625 × 20.5% = 8319.375 + 4638.125 = 12957.50
    # =====================================================================
    fails += run_case(
        "Type 4 QDT $80K — graduated rates",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "manual": {
             "T3": {"trust_type": 4, "06": 80000},
             "T3_SCHEDULE_9": {"allocated_capital_gains": 0, "allocated_dividends": 0,
                               "allocated_pension": 0, "allocated_other": 0},
             "T3_SCHEDULE_1": {"proceeds_disposition": 0, "acb": 0, "expenses": 0},
         }},
        {
            "T3.30": 80000,
            "T3.47": federal_2025_brackets(80000),  # 12957.50
        }
    )

    # =====================================================================
    # Case 4: Spousal trust (type 5) full allocation
    # $40K income, all allocated to spouse → $0 retained → $0 tax
    # =====================================================================
    fails += run_case(
        "Type 5 spousal $40K all allocated",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "manual": {
             "T3": {"trust_type": 5, "06": 40000},
             "T3_SCHEDULE_9": {"allocated_capital_gains": 0, "allocated_dividends": 0,
                               "allocated_pension": 0, "allocated_other": 40000},
             "T3_SCHEDULE_1": {"proceeds_disposition": 0, "acb": 0, "expenses": 0},
         }},
        {
            "T3.11": 40000,
            "T3.23": 40000,
            "T3.24": 0,
            "T3.30": 0,
            "T3.47": 0,
        }
    )

    # =====================================================================
    # Case 5: Type 3 testamentary other — flat 33%
    # =====================================================================
    fails += run_case(
        "Type 3 testamentary other $30K — flat 33%",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "manual": {
             "T3": {"trust_type": 3, "06": 30000},
             "T3_SCHEDULE_9": {"allocated_capital_gains": 0, "allocated_dividends": 0,
                               "allocated_pension": 0, "allocated_other": 0},
             "T3_SCHEDULE_1": {"proceeds_disposition": 0, "acb": 0, "expenses": 0},
         }},
        {
            "T3.30": 30000,
            "T3.47": 9900,  # 30K × 33%
        }
    )

    print()
    print(f"=== Trust hand-calc: {fails} line(s) failed ===")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
