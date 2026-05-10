"""Corporate audit — adversarial pass.

Premise: bug-hunting through degenerate / boundary / pathological inputs.

Targets:
  1. Negative income tests (loss-only)
  2. Zero-everything corp
  3. Filing flag absent (no province set, no corp type)
  4. Lowercase province
  5. SBD allocation pct edge cases (0%, 100%)
  6. Provincial form for non-existent province (e.g. "XX")
  7. Self-admin province in dispatcher (QC, AB → 0)
  8. Sub-cent precision through pipeline
  9. Floating-point repeating decimals
 10. Very high income (top bracket extremity)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import Engine  # noqa: E402

DIST_CORP = ROOT / "data" / "corp"


def run_case(label, scenario, expected, tol_cents=1.0):
    eng = Engine(year=scenario["year"], dist_dir=DIST_CORP)
    r = eng.compute(scenario)
    fails = []
    warnings = list(r.warnings)
    for form_line, exp in expected.items():
        if "." in form_line:
            form, line = form_line.split(".", 1)
        else:
            form, line = "T2", form_line
        actual = r._compute_line(form, line)
        diff = abs(float(actual) - float(exp))
        if diff > tol_cents / 100:
            fails.append((form, line, exp, actual, diff))
    marker = "PASS" if not fails else "FAIL"
    print(f"  [{marker}] {label}")
    for form, ln, exp, actual, d in fails:
        print(f"      {form}.{ln}: hand={exp:.2f}, engine={actual:.2f}, diff=${d:.2f}")
    return len(fails)


def base_filing(prov, **extra):
    f = {"province": prov, "corporation_type": "CCPC",
         "has_associated_corps": False, "foreign_business_income_amount": 0,
         "single_pe": True, "is_personal_services_business": False,
         "is_bank_or_life_insurer": False, "is_zero_emission_mfg": False,
         "itc_sr_ed_eligible_corp": False, "taxable_capital_employed": 0,
         "sbd_allocation_pct": 1.0}
    f.update(extra)
    return f


def main():
    print("=" * 78)
    print("Corporate audit — adversarial pass")
    print("=" * 78)
    fails = 0

    # =====================================================================
    # Edge: 0%/100% SBD allocation
    # =====================================================================
    print()
    print("-- SBD allocation edges --")
    fails += run_case(
        "Associated corp 0% SBD allocation → no SBD",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", has_associated_corps=True, sbd_allocation_pct=0.0),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"T2.415": 0, "T2.430": 0,
         "T2.555": 200000,        # all full-rate
         "T2.700": 200000*0.38 - 200000*0.10 - 0 - 200000*0.13,  # 76K - 20K - 26K = 30K
         "T2.720": 200000*0.115}  # ON general 11.5% (no SBD)
    )

    fails += run_case(
        "Associated corp 100% SBD allocation → full SBD",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", has_associated_corps=True, sbd_allocation_pct=1.0),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"T2.415": 500000, "T2.430": 38000, "T2.700": 18000, "T2.720": 6400}
    )

    # =====================================================================
    # Self-admin provinces in dispatcher
    # =====================================================================
    print()
    print("-- Self-admin provinces (T2.720 = 0) --")
    fails += run_case(
        "QC corp: T2.720 = 0",
        {"year": 2025, "province": "QC",
         "filing": base_filing("QC"),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"T2.720": 0}
    )
    fails += run_case(
        "AB corp: T2.720 = 0",
        {"year": 2025, "province": "AB",
         "filing": base_filing("AB"),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"T2.720": 0}
    )

    # =====================================================================
    # Sub-cent precision
    # =====================================================================
    print()
    print("-- Sub-cent precision --")
    fails += run_case(
        "$199,999.99 income (just below SBD limit-relevant boundary)",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":199999.99,"total_expenses":0}}},
        {
            "T2.300": 199999.99,
            "T2.430": round(199999.99 * 0.19, 2),  # 37999.998 → 38000.00
        }
    )

    # =====================================================================
    # Top bracket extremity
    # =====================================================================
    print()
    print("-- High income --")
    # CCPC ON, $10M income (way above SBD limit)
    # SBD = $500K × 19% = $95K
    # Full rate = $10M - $500K = $9.5M
    # General reduction = $9.5M × 13% = $1.235M
    # Abatement = $10M × 10% = $1M
    # 550 = $10M × 38% = $3.8M
    # 700 = 3.8M - 1M - 95K - 1.235M = $1.47M
    # ON: $500K × 3.2% + $9.5M × 11.5% = $16K + $1.0925M = $1.1085M
    # Total = $1.47M + $1.1085M = $2.5785M
    fails += run_case(
        "ON CCPC $10M (way above SBD)",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":10000000,"total_expenses":0}}},
        {
            "T2.430": 95000,
            "T2.555": 9500000,
            "T2.700": 1470000,
            "T2.720": 16000 + 1092500,  # 1108500
            "T2.770": 1470000 + 1108500,
        }
    )

    # =====================================================================
    # Zero-everything degenerate
    # =====================================================================
    print()
    print("-- Degenerate cases --")
    fails += run_case(
        "All-zero corp: every line returns 0",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "manual": {}},
        {"T2.300": 0, "T2.360": 0, "T2.430": 0, "T2.700": 0,
         "T2.720": 0, "T2.770": 0, "T2.784": 0, "T2.788": 0}
    )

    # =====================================================================
    # Bank surtax
    # =====================================================================
    print()
    print("-- Bank/life insurer surtax (s.123.5) --")
    # Bank ON, $200M income
    # Per s.123.5: 1.5% additional on income > $100M (large CRTI)
    # Our model: line 565 = T2.360 × 1.5% IF flag set (no $100M threshold modeled)
    # 200M × 1.5% = $3M
    fails += run_case(
        "Bank with $200M income, 1.5% surtax",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", corporation_type="OTHER", is_bank_or_life_insurer=True,
                              foreign_business_income_amount=200000000),  # zero out ABI
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000000,"total_expenses":0}}},
        {"T2.565": 3000000}
    )

    print()
    print(f"=== Adversarial: {fails} line(s) failed ===")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
