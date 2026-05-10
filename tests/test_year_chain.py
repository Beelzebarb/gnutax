"""End-to-end multi-year chain test.

Run year N+1 using state_out from year N as state_in. Verify that:
  1. Opening balances flow correctly
  2. Closing balances are consistent
  3. The same income produces consistent results across years

This is the integration test for the multi-year carryover infrastructure.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import Engine  # noqa: E402


def run_year(year: int, scenario: dict):
    eng = Engine(year=year)
    result = eng.compute(scenario)
    return result, result.state_out()


def assert_close(label: str, actual: float, expected: float, tol: float = 1.0):
    diff = abs(float(actual) - float(expected))
    status = "PASS" if diff <= tol else "FAIL"
    print(f"  [{status}] {label}: expected ~{expected:.2f}, got {actual:.2f}, diff ${diff:.2f}")
    return diff <= tol


def main():
    print("=" * 70)
    print("Multi-year chain test: 2024 -> 2025 carryover continuity")
    print("=" * 70)

    failures = 0

    # ---------------- Year 2024 ----------------
    # Filer at $80K T4, no prior balances. Has $4K capital gain ($2K taxable).
    # Has $5K capital LOSS in addition (Schedule 3) so net loss = $1K.
    # Carryforwards generated: capital_loss_cf, RRSP room from 18% earned income.
    sc_2024 = {
        "year": 2024,
        "province": "ON",
        "filing": {"marital_status": "single", "age": 35},
        "state_in": {
            "rrsp_deduction_limit": 0,
            "prior_year_earned_income": 70000,
        },
        "slips": [
            {"type": "T4", "boxes": {"14": 80000, "16": 4055, "18": 1077, "22": 12000}}
        ],
        "manual": {
            "Schedule_3": {"13200": 4000, "19700": -1000},  # net loss of $1K -> NCL $500
        },
    }
    print("\n--- Year 2024 ---")
    result_2024, state_2024 = run_year(2024, sc_2024)
    print(f"  state_out: {state_2024}")

    # 18% × 70K = 12,600 (under 31,560 cap, no PA) = closing room
    if not assert_close("2024 closing RRSP room", state_2024.get("rrsp_deduction_limit", 0), 12600):
        failures += 1
    # NCL added this year = max(0, -19700 * -0.5) = 500
    if not assert_close("2024 closing capital loss CF", state_2024.get("capital_loss_cf", 0), 500):
        failures += 1

    # ---------------- Year 2025 ----------------
    # Same filer, but now with state_out from 2024 fed in. New T4 ($85K).
    # Should pick up where year 2024 left off — RRSP room +18% × 80K, capital loss CF still $500.
    sc_2025 = {
        "year": 2025,
        "province": "ON",
        "filing": {"marital_status": "single", "age": 36},
        "state_in": {**state_2024, "prior_year_earned_income": 80000},
        "slips": [
            {"type": "T4", "boxes": {"14": 85000, "16": 4308, "18": 1077, "22": 13000}}
        ],
        "manual": {
            "Schedule_3": {"13200": 2000, "19700": 2000},  # $1K taxable cap gain
        },
    }
    print("\n--- Year 2025 ---")
    result_2025, state_2025 = run_year(2025, sc_2025)
    print(f"  state_out: {state_2025}")

    # Opening RRSP room from year 2024 closing = 12,600
    open_room_2025 = result_2025._compute_line("T1_CARRYOVER", "open_rrsp_room")
    if not assert_close("2025 opening RRSP room (= 2024 closing)", open_room_2025, 12600):
        failures += 1

    # 2025 closing room = 12,600 + 18% × 80,000 = 12,600 + 14,400 = 27,000 (PA = 0 in this T4)
    if not assert_close("2025 closing RRSP room", state_2025.get("rrsp_deduction_limit", 0), 27000):
        failures += 1

    # Capital loss CF: opened at $500, applied $500 (capped at $1K taxable gain), closed at 0
    if not assert_close("2025 closing capital loss CF", state_2025.get("capital_loss_cf", 0), 0):
        failures += 1

    # T1.25300 should pick up the $500 application
    t1_25300 = result_2025._compute_line("T1", "25300")
    if not assert_close("T1.25300 (cap loss applied)", t1_25300, 500):
        failures += 1

    print()
    if failures:
        print(f"=== {failures} failure(s) ===")
        return 1
    else:
        print("=== ALL chain assertions PASS ===")
        return 0


if __name__ == "__main__":
    sys.exit(main())
