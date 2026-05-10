"""Trust audit Pass 2 — multi-year, AMT, capital gains via Sch 1, allocations.

Targets:
  1. Trust with capital gains (Sch 1 → T3.01)
  2. Trust with multiple income types (interest + dividends + cap gains)
  3. Trust with allocations (some income flowed to beneficiaries via Sch 9)
  4. Trust AMT (Sch 12)
  5. Multi-year non-cap loss CF claim
  6. Multi-year capital loss CF claim
  7. Multi-year CCA Class 1 chain (Sch 8)
  8. GRE switching to flat 33% after 36 months (timing edge)

Penny-perfect $0.01.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import Engine  # noqa: E402

DIST_TRUST = ROOT / "data" / "trust"


def federal_2025_brackets(taxable):
    bs = [(0, 57375, 0.145), (57375, 114750, 0.205),
          (114750, 177882, 0.26), (177882, 253414, 0.29),
          (253414, None, 0.33)]
    tax = 0.0
    for lo, hi, rate in bs:
        if taxable <= lo: break
        slice_top = hi if hi else taxable
        tax += (min(taxable, slice_top) - lo) * rate
    return round(tax, 2)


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
    print("Trust audit Pass 2 — capital gains, allocations, AMT, multi-year")
    print("=" * 78)
    fails = 0

    # =====================================================================
    # 1. Trust with capital gains via Sch 1
    # =====================================================================
    # Type 1 (inter vivos), $100K cap gain → 50% inclusion = $50K taxable cap gain
    # Tax = $50K × 33% = $16,500
    print()
    print("-- Trust with capital gains (Sch 1) --")
    fails += run_case(
        "Type 1 inter vivos, $100K cap gain → $50K taxable, 33% = $16,500",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_SCHEDULE_1": {"proceeds_disposition": 110000, "acb": 10000, "expenses": 0},
             "T3_SCHEDULE_9": {},
         }},
        {
            "T3_SCHEDULE_1.net_capital_gain_loss": 100000,
            "T3_SCHEDULE_1.taxable_capital_gains": 50000,
            "T3.01": 50000,
            "T3.11": 50000,
            "T3.30": 50000,
            "T3.47": 16500,
        }
    )

    # =====================================================================
    # 2. Trust with mixed income — interest + dividends + cap gains
    # =====================================================================
    # Type 1: $20K interest (line 06) + $10K cap gain ($5K taxable, line 01) = $25K
    # Tax = $25K × 33% = $8,250
    fails += run_case(
        "Type 1 mixed: $20K interest + $10K cap gain → $25K, $8,250",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "manual": {
             "T3": {"trust_type": 1, "06": 20000},
             "T3_SCHEDULE_1": {"proceeds_disposition": 30000, "acb": 20000, "expenses": 0},
             "T3_SCHEDULE_9": {},
         }},
        {
            "T3.01": 5000,
            "T3.06": 20000,
            "T3.11": 25000,
            "T3.47": 8250,
        }
    )

    # =====================================================================
    # 3. Allocations partially to beneficiaries
    # =====================================================================
    # Type 1: $50K interest, allocate $30K to bene → $20K retained, taxed 33%
    # Tax = $20K × 33% = $6,600
    print()
    print("-- Partial allocations --")
    fails += run_case(
        "Type 1: $50K interest, $30K allocated, $20K retained → $6,600",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "manual": {
             "T3": {"trust_type": 1, "06": 50000},
             "T3_SCHEDULE_1": {},
             "T3_SCHEDULE_9": {"allocated_other": 30000},
         }},
        {
            "T3.11": 50000,
            "T3.23": 30000,
            "T3.24": 20000,
            "T3.30": 20000,
            "T3.47": 6600,
        }
    )

    # =====================================================================
    # 4. Trust AMT (Sch 12)
    # =====================================================================
    # Trust with $200K cap gain ($100K taxable line 30, but AMT adds back the other $100K)
    # AMT taxable = $100K (regular TI) + $100K (50% non-taxable add back) = $200K
    # AMT = max(0, ($200K - $173,205) × 20.5%) = $5,492.99
    print()
    print("-- Trust AMT --")
    fails += run_case(
        "Type 1: $200K cap gain → AMT (Sch 12)",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_SCHEDULE_1": {"proceeds_disposition": 200000, "acb": 0, "expenses": 0},
             "T3_SCHEDULE_9": {},
         }},
        {
            "T3.01": 100000,    # $200K × 50%
            "T3.30": 100000,
            "T3_SCHEDULE_12.amt_taxable_income": 200000,  # 100 + 100 cap gain addback
            "T3_SCHEDULE_12.amt_calculated": (200000 - 173205) * 0.205,  # = 5,492.99
        }
    )

    # =====================================================================
    # 5. Multi-year non-cap loss CF
    # =====================================================================
    # Y1 loss → CF
    # Y2 income, claim CF
    print()
    print("-- Multi-year non-cap loss --")
    fails += run_case(
        "Y2: $30K income, $20K NCL CF → claim $20K, $0 close, $10K TI",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "state_in": {"trust_noncap_loss_cf": 20000},
         "manual": {
             "T3": {"trust_type": 1, "06": 30000},
             "T3_SCHEDULE_1": {},
             "T3_SCHEDULE_9": {},
         }},
        {
            "T3.11": 30000,
            "T3.24": 30000,
            "T3.26": 20000,
            "T3.30": 10000,
            "T3.47": 3300,  # $10K × 33%
        },
        also_check_state={"trust_noncap_loss_cf": 0}
    )

    # =====================================================================
    # 6. Multi-year capital loss CF
    # =====================================================================
    # State: $5K capital loss CF
    # This year: $8K cap gain ($4K taxable). CF claim = min($5K, $4K) = $4K → TI = $0.
    fails += run_case(
        "$5K cap loss CF, $4K TCG → claim $4K, $1K close",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "state_in": {"trust_capital_loss_cf": 5000},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_SCHEDULE_1": {"proceeds_disposition": 18000, "acb": 10000, "expenses": 0},
             "T3_SCHEDULE_9": {},
         }},
        {
            "T3_SCHEDULE_1.taxable_capital_gains": 4000,
            "T3.01": 4000,
            "T3.27": 4000,
            "T3.30": 0,
            "T3.47": 0,
        },
        also_check_state={"trust_capital_loss_cf": 1000}
    )

    # =====================================================================
    # 7. Multi-year CCA Class 1 chain (Sch 8)
    # =====================================================================
    # Y1: open 0, add 100K → AccII (1+0.5) = 150K × 4% = $6,000 CCA
    #     Closing UCC = 0 + 100K - 6K = $94K
    # Y2: open $94K → CCA = $94K × 4% = $3,760
    #     Closing = $94K - $3,760 = $90,240
    print()
    print("-- T3 CCA chain (Class 1) --")
    fails += run_case(
        "Y1: open 0, add $100K Class 1",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "state_in": {"trust_class_1_ucc": 0},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_SCHEDULE_8": {"additions_class_1": 100000},
             "T3_SCHEDULE_1": {},
             "T3_SCHEDULE_9": {},
         }},
        {
            "T3_SCHEDULE_8.cca_class_1": 6000,
            "T3_SCHEDULE_8.uccc_class_1_close": 94000,
        },
        also_check_state={"trust_class_1_ucc": 94000}
    )
    fails += run_case(
        "Y2: open $94K, no activity",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON", "trust_provincial_tax": 0},
         "state_in": {"trust_class_1_ucc": 94000},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_SCHEDULE_8": {"additions_class_1": 0},
             "T3_SCHEDULE_1": {},
             "T3_SCHEDULE_9": {},
         }},
        {
            "T3_SCHEDULE_8.cca_class_1": 3760,
            "T3_SCHEDULE_8.uccc_class_1_close": 90240,
        },
        also_check_state={"trust_class_1_ucc": 90240}
    )

    print()
    print(f"=== Trust Pass 2: {fails} line(s) failed ===")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
