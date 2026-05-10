"""Trust audit Pass 5 — 21-year deemed disposition with state roll-forward.

Targets:
  1. Y0: trust holds property with ACB $200K (initial state)
  2. Y21 anniversary: FMV $1M, gain $800K, taxable $400K, ACB resets to $1M
  3. Y22: ACB carried forward as $1M from state, no gain
  4. Y22+: future disposition uses new ACB ($1M)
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
    print("Trust audit Pass 5 — 21-year deemed disposition state roll-forward")
    print("=" * 78)
    fails = 0

    # =====================================================================
    # Y0: Initial year — set ACB via override (no state)
    # =====================================================================
    print()
    print("-- Trust ACB initial setup --")
    fails += run_case(
        "Y0: ACB $200K via override → state_out carries $200K",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "is_21_year_anniversary": False},
         "manual": {"T3": {"trust_type": 1},
                    "T3_DEEMED_DISP": {"acb_initial_override": 200000}}},
        {
            "T3_DEEMED_DISP.acb_capital_property_open": 0,
            "T3_DEEMED_DISP.acb_capital_property": 200000,
            "T3_DEEMED_DISP.deemed_capital_gain": 0,
        },
        also_check_state={"trust_capital_property_acb": 200000}
    )

    # =====================================================================
    # Y21 anniversary: ACB rolled forward to $200K. FMV $1M.
    # Deemed gain = $800K. Taxable = $400K. ACB resets to $1M.
    # =====================================================================
    print()
    print("-- Y21 anniversary (deemed disposition) --")
    fails += run_case(
        "Y21: state ACB $200K, FMV $1M → gain $800K, taxable $400K, ACB rolls to $1M",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "is_21_year_anniversary": True},
         "state_in": {"trust_capital_property_acb": 200000},
         "manual": {"T3": {"trust_type": 1},
                    "T3_DEEMED_DISP": {"fmv_capital_property": 1000000}}},
        {
            "T3_DEEMED_DISP.acb_capital_property_open": 200000,
            "T3_DEEMED_DISP.acb_capital_property": 200000,
            "T3_DEEMED_DISP.deemed_capital_gain": 800000,
            "T3_DEEMED_DISP.deemed_taxable_gain": 400000,
            "T3_DEEMED_DISP.acb_capital_property_close": 1000000,
        },
        also_check_state={"trust_capital_property_acb": 1000000}
    )

    # =====================================================================
    # Y22: state ACB now $1M (from Y21). Not anniversary. No gain.
    # ACB stays at $1M.
    # =====================================================================
    print()
    print("-- Y22 (post-rollover, ACB carried forward) --")
    fails += run_case(
        "Y22: state ACB $1M, not anniversary → ACB stays $1M, no gain",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "is_21_year_anniversary": False},
         "state_in": {"trust_capital_property_acb": 1000000},
         "manual": {"T3": {"trust_type": 1},
                    "T3_DEEMED_DISP": {"fmv_capital_property": 1100000}}},
        {
            "T3_DEEMED_DISP.acb_capital_property_open": 1000000,
            "T3_DEEMED_DISP.acb_capital_property": 1000000,
            "T3_DEEMED_DISP.deemed_capital_gain": 0,
            "T3_DEEMED_DISP.deemed_taxable_gain": 0,
            "T3_DEEMED_DISP.acb_capital_property_close": 1000000,
        },
        also_check_state={"trust_capital_property_acb": 1000000}
    )

    # =====================================================================
    # Y42: 2nd 21-year anniversary. FMV $1.5M, ACB $1M from state.
    # Gain $500K, taxable $250K.
    # =====================================================================
    print()
    print("-- Y42 second 21-year anniversary --")
    fails += run_case(
        "Y42 (2nd anniversary): state ACB $1M, FMV $1.5M → gain $500K, taxable $250K, ACB rolls to $1.5M",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "is_21_year_anniversary": True},
         "state_in": {"trust_capital_property_acb": 1000000},
         "manual": {"T3": {"trust_type": 1},
                    "T3_DEEMED_DISP": {"fmv_capital_property": 1500000}}},
        {
            "T3_DEEMED_DISP.deemed_capital_gain": 500000,
            "T3_DEEMED_DISP.deemed_taxable_gain": 250000,
            "T3_DEEMED_DISP.acb_capital_property_close": 1500000,
        },
        also_check_state={"trust_capital_property_acb": 1500000}
    )

    print()
    print(f"=== Trust Pass 5: {fails} line(s) failed ===")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
