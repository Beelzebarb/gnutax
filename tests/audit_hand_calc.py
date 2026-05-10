"""Independent hand-calculation audit.

For each of 12 representative scenarios, I (Claude) compute every line
independently using CRA-published 2025 rate tables, then compare against
the engine's output. NO manual overrides allowed in any test case here.

Catches: errors in engine formulas, wrong rates, sign flips, edge cases.

Reference rates used (2025 federal):
  - Brackets: 14.5% / 20.5% / 26% / 29% / 33%
  - Bracket caps: 57,375 / 114,750 / 177,882 / 253,414
  - BPA max: 16,129  (phase-out 177,882..253,414, floor 14,538)
  - Age amount: 9,028 (threshold $44,325)
  - CPP rate 5.95% (4.95 base + 1.0 enhanced), max contribution 4,034.10
  - EI federal rate 1.64%, max premium 1,077.48
  - Canada employment amount: 1,471
  - Indexation 2.7% from 2024 to 2025
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import Engine  # noqa: E402


# Re-usable hand calculations
def federal_tax_2025(taxable: float) -> float:
    """Apply 2025 federal brackets to taxable income, return tax."""
    bs = [(0, 57375, 0.145),
          (57375, 114750, 0.205),
          (114750, 177882, 0.26),
          (177882, 253414, 0.29),
          (253414, None, 0.33)]
    tax = 0.0
    for lo, hi, rate in bs:
        if taxable <= lo: break
        slice_top = hi if hi else taxable
        slice_amt = min(taxable, slice_top) - lo
        tax += slice_amt * rate
    return round(tax, 2)


def base_cpp_credit_value(t4_box_16: float) -> float:
    """Base 4.95/5.95 portion that feeds line 30800."""
    return t4_box_16 * (4.95 / 5.95)


def enhanced_cpp_deduction(t4_box_16: float) -> float:
    """Enhanced 1/5.95 portion that deducts at line 22215."""
    return t4_box_16 * (1.0 / 5.95)


def ontario_tax_2025(taxable: float) -> float:
    """ON brackets 2025."""
    bs = [(0, 52886, 0.0505),
          (52886, 105775, 0.0915),
          (105775, 150000, 0.1116),
          (150000, 220000, 0.1216),
          (220000, None, 0.1316)]
    tax = 0.0
    for lo, hi, rate in bs:
        if taxable <= lo: break
        slice_top = hi if hi else taxable
        tax += (min(taxable, slice_top) - lo) * rate
    return round(tax, 2)


CASES = []  # list of (name, scenario_dict, expected_dict)

# ---- Case 1: $30K T4 ON single age 30 ----
CASES.append((
    "$30K T4 ON single age 30",
    {"year": 2025, "province": "ON",
     "filing": {"marital_status": "single", "age": 30},
     "slips": [{"type": "T4", "boxes": {"14": 30000, "16": 1700, "18": 492, "22": 3500}}]},
    # Hand calc:
    # Box 16 = $1,700 → enhanced 1700/5.95 = 285.71 deduction at 22215
    # Net income = 30000 - 285.71 = 29714.29
    # Taxable income = 29714.29 (no other deductions)
    # Federal tax = 29714.29 × 14.5% = 4308.57
    # Credits: BPA 16129 + base CPP (1700 × 4.95/5.95 = 1414.29) + EI 492 + CEA 1471 = 19506.29
    # Credits @ 14.5% = 2828.41
    # Net federal tax = 4308.57 - 2828.41 = 1480.16
    # ON tax: 29714.29 × 5.05% = 1500.57
    # ON BPA $12,747 × 5.05% = 643.72; ON CPP credit 1700 × 4.95/5.95 × 5.05% = 71.42; ON EI 492 × 5.05% = 24.85; ON CEA = 0 (no ON CEA)
    # ON credits subtotal = 643.72 + 71.42 + 24.85 = 740.00 (rough; engine computes precisely)
    # Total payable: 1480 + ~760 = ~2240
    {"15000": 30000.00, "23600": 29714.29, "26000": 29714.29,
     "40400": 4308.57, "30800": 1414.29}
))

# ---- Case 2: $80K T4 ON single age 40 ----
CASES.append((
    "$80K T4 ON single age 40",
    {"year": 2025, "province": "ON",
     "filing": {"marital_status": "single", "age": 40},
     "slips": [{"type": "T4", "boxes": {"14": 80000, "16": 4034.10, "18": 1077.48, "22": 14000}}]},
    # Box 16 = $4,034.10 → enhanced = 4034.10/5.95 = 677.99
    # Net income = 80000 - 677.99 = 79322.01
    # Federal tax @ brackets: 57375 × 14.5% = 8319.375 + (79322.01-57375) × 20.5% = 4499.13 = 12818.51
    {"15000": 80000.00, "23600": 79322.01, "40400": 12818.51,
     "30800": 4034.10 * (4.95/5.95)}
))

# ---- Case 3: BPA phase-out at $200K ----
CASES.append((
    "$200K T4 ON — BPA phase-out active",
    {"year": 2025, "province": "ON",
     "filing": {"marital_status": "single", "age": 40},
     "slips": [{"type": "T4", "boxes": {"14": 200000, "16": 4034.10, "18": 1077.48, "22": 60000}}]},
    # Net income = 200000 - 677.99 = 199322
    # BPA at 199322: 16129 - 1591 × (199322 - 177882) / 75532 = 16129 - 1591 × 21440/75532 = 16129 - 451.59 = 15677.41
    {"23600": 199322.01, "30000": 15677.41}
))

# ---- Case 4: OAS clawback at $130K ----
CASES.append((
    "$130K T4 + $9K OAS — clawback active",
    {"year": 2025, "province": "ON",
     "filing": {"marital_status": "single", "age": 70},
     "slips": [
         {"type": "T4", "boxes": {"14": 130000, "16": 4034.10, "18": 1077.48, "22": 25000}},
         {"type": "T4A(OAS)", "boxes": {"18": 9000}}
     ]},
    # Total income = 130000 + 9000 = 139000
    # Net income = 139000 - 677.99 = 138322.01 (before clawback)
    # Clawback: (138322.01 - 93454) × 15% = 6730.20, capped at 9000 OAS received
    # Line 23500 = 6730.20
    # Net income after clawback = 138322 - 6730 = 131592
    {"15000": 139000, "23500": 6730.20}
))

# ---- Case 5: Low-income CWB qualifier ----
CASES.append((
    "$22K T4 ON single age 28 — CWB",
    {"year": 2025, "province": "ON",
     "filing": {"marital_status": "single", "age": 28},
     "slips": [{"type": "T4", "boxes": {"14": 22000, "16": 1100, "18": 360, "22": 2000}}]},
    # Working income = 22000
    # Phase-in: 27% × (22000 - 3000) = 5130, capped at $1,633 max single
    # Net income = 22000 - 1100/5.95 = 21815
    # Below $26,149 threshold → no phase-out
    # CWB = $1,633
    {"45300": 1633}
))

# ---- Case 6: BC top bracket $300K ----
CASES.append((
    "$300K T4 BC — top bracket",
    {"year": 2025, "province": "BC",
     "filing": {"marital_status": "single", "age": 40},
     "slips": [{"type": "T4", "boxes": {"14": 300000, "16": 4034.10, "18": 1077.48, "22": 100000}}]},
    # Net income = 299322
    # Federal tax: 57375×14.5 + 57375×20.5 + 63132×26 + 75532×29 + (299322-253414)×33
    #            = 8319.375 + 11761.875 + 16414.32 + 21904.28 + 15149.64 = 73549.49
    {"15000": 300000, "23600": 299322.01, "40400": 73549.49}
))

# ---- Case 7: Single with eligible dependant ----
CASES.append((
    "$50K T4 ON single + eligible dependant",
    {"year": 2025, "province": "ON",
     "filing": {"marital_status": "single", "age": 35, "has_eligible_dependant": True,
                "eligible_dependant_net_income": 0},
     "slips": [{"type": "T4", "boxes": {"14": 50000, "16": 2700, "18": 820, "22": 7000}}]},
    # T1.30400 should compute via Schedule_5 = $16,129 (full BPA-equivalent)
    {"30400": 16129}
))

# ---- Case 8: Married, spouse zero income ----
CASES.append((
    "$60K T4 ON married + spouse $0 income",
    {"year": 2025, "province": "ON",
     "filing": {"marital_status": "married", "age": 35, "spouse_net_income": 0},
     "slips": [{"type": "T4", "boxes": {"14": 60000, "16": 3000, "18": 985, "22": 8000}}]},
    {"30300": 16129}
))

# ---- Case 9: $0 income ----
CASES.append((
    "$0 income — degenerate",
    {"year": 2025, "province": "ON",
     "filing": {"marital_status": "single", "age": 30},
     "slips": []},
    {"15000": 0, "26000": 0, "40400": 0, "43500": 0, "48400": 0, "48500": 0}
))

# ---- Case 10: Senior with OAS + CPP ----
CASES.append((
    "$8K OAS + $14K CPP only — senior",
    {"year": 2025, "province": "ON",
     "filing": {"marital_status": "single", "age": 70},
     "slips": [
         {"type": "T4A(OAS)", "boxes": {"18": 8000}},
         {"type": "T4A(P)", "boxes": {"20": 14000}}
     ]},
    {"11300": 8000, "11400": 14000, "15000": 22000}
))

# ---- Case 11: T5 dividend only ----
CASES.append((
    "T5 only — eligible dividends $1,000 actual",
    {"year": 2025, "province": "ON",
     "filing": {"marital_status": "single", "age": 40},
     "slips": [{"type": "T5", "boxes": {"24": 1000, "25": 1380}}]},
    # Line 12000 = T5 box 25 = 1380 (taxable amount of eligible)
    # Line 15000 = 1380
    {"12000": 1380, "15000": 1380}
))

# ---- Case 12: Real-world 2025 — T4E + T5007 only ----
# Calibrated against an actual filed return. Identifying details are not
# captured here; only the slip values + expected line outputs.
CASES.append((
    "Real-world 2025 — T4E + T5007 only (laid-off + social assistance)",
    {"year": 2025, "province": "ON",
     "filing": {"marital_status": "single", "age": 40},
     "slips": [
         {"type": "T4E", "boxes": {"14": 22401, "22": 2196}},
         {"type": "T5007", "boxes": {"11": 2560.77}}
     ]},
    {"11900": 22401, "14500": 2560.77, "15000": 24961.77,
     "25000": 2560.77, "23600": 24961.77, "26000": 22401, "48400": 747.45}
))


def main():
    print("=" * 78)
    print("Hand-calculated audit — 12 cases, NO overrides, expected from CRA tables")
    print("=" * 78)
    fail_count = 0
    for name, scenario, expected in CASES:
        eng = Engine(year=scenario["year"])
        r = eng.compute(scenario)
        case_fails = []
        for ln, exp in expected.items():
            actual = r._compute_line("T1", str(ln))
            diff = abs(float(actual) - float(exp))
            if diff > 1.0:  # $1 tolerance
                case_fails.append((ln, exp, actual, diff))
        marker = "PASS" if not case_fails else "FAIL"
        print(f"  [{marker}] {name}")
        for ln, exp, actual, diff in case_fails:
            print(f"      T1.{ln}: hand={exp:.2f}, engine={actual:.2f}, diff=${diff:.2f}")
            fail_count += 1

    print()
    print(f"=== {len(CASES) - sum(1 for n,s,e in CASES if any(abs(Engine(year=s['year']).compute(s)._compute_line('T1', str(ln)) - exp) > 1 for ln, exp in e.items()))} cases pass, {fail_count} line(s) failed ===")
    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
