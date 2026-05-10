"""Trust audit Pass 3 — provincial trust tax + AMT carryforward + multi-jurisdiction.

Targets:
  1. Provincial trust tax for inter vivos (flat top rate)
  2. Provincial trust tax for GRE (graduated)
  3. Multi-province sweep
  4. AMT trigger + carryforward state
  5. AMT recovery in following year
  6. Multi-year AMT CF chain
  7. Multi-jurisdiction trust (administered in one prov, beneficiaries in another)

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


def on_personal_brackets_2025(taxable):
    bs = [(0, 52886, 0.0505), (52886, 105775, 0.0915),
          (105775, 150000, 0.1116), (150000, 220000, 0.1216),
          (220000, None, 0.1316)]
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
    print("Trust audit Pass 3 — provincial tax + AMT CF + multi-jurisdiction")
    print("=" * 78)
    fails = 0

    # =====================================================================
    # 1. Inter vivos trust ON, $50K → ON top-rate flat tax
    # =====================================================================
    # ON top rate 13.16% × $50K = $6,580
    print()
    print("-- Provincial trust tax (inter vivos, flat top rate) --")
    fails += run_case(
        "Type 1 inter vivos ON $50K → ON 13.16% flat = $6,580",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON"},
         "manual": {
             "T3": {"trust_type": 1, "06": 50000},
             "T3_SCHEDULE_1": {}, "T3_SCHEDULE_9": {},
         }},
        {
            "T3.30": 50000,
            "T3.47": 16500,                                # 33% federal
            "FORM_T3_PROV_ON.provincial_tax": 50000 * 0.1316,
            "T3.48": 50000 * 0.1316,
            "T3.49": 16500 + 50000 * 0.1316,
        }
    )

    # =====================================================================
    # 2. GRE trust ON, $50K → ON graduated rates
    # =====================================================================
    fails += run_case(
        "Type 2 GRE ON $50K → ON graduated brackets",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON"},
         "manual": {
             "T3": {"trust_type": 2, "06": 50000},
             "T3_SCHEDULE_1": {}, "T3_SCHEDULE_9": {},
         }},
        {
            "T3.30": 50000,
            "T3.47": federal_2025_brackets(50000),         # 7250
            "FORM_T3_PROV_ON.provincial_tax": on_personal_brackets_2025(50000),
            "T3.48": on_personal_brackets_2025(50000),
        }
    )

    # =====================================================================
    # 3. Multi-province sweep — inter vivos $50K each province
    # =====================================================================
    print()
    print("-- Provincial sweep (inter vivos $50K) --")
    expected_top_rates = {
        "ON": 0.1316, "BC": 0.205, "AB": 0.15, "MB": 0.174, "SK": 0.145,
        "NS": 0.21, "NB": 0.195, "NL": 0.218, "PE": 0.1875,
        "YT": 0.15, "NT": 0.1405, "NU": 0.115,
    }
    for prov, rate in expected_top_rates.items():
        fails += run_case(
            f"Inter vivos {prov} $50K → flat top rate",
            {"year": 2025, "province": prov,
             "filing": {"province": prov},
             "manual": {"T3": {"trust_type": 1, "06": 50000},
                        "T3_SCHEDULE_1": {}, "T3_SCHEDULE_9": {}}},
            {"T3.48": round(50000 * rate, 2)}
        )

    # =====================================================================
    # 4. Trust AMT trigger + state output
    # =====================================================================
    # Inter vivos with $200K cap gain: regular tax = $50K (taxable) × 33% = $16,500
    # AMT taxable = $50K + $100K (cap gain addback) = $150K
    # AMT calc = max(0, ($150K - $173,205) × 20.5%) = $0 (below threshold)
    # No AMT triggered, no excess CF.
    print()
    print("-- AMT trigger + state --")
    fails += run_case(
        "Inter vivos $100K cap gain → AMT does NOT trigger (below $173K)",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON"},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_SCHEDULE_1": {"proceeds_disposition": 100000, "acb": 0, "expenses": 0},
             "T3_SCHEDULE_9": {},
         }},
        {
            "T3.30": 50000,
            "T3_SCHEDULE_12.amt_calculated": 0,
            "T3_SCHEDULE_12.amt_excess_over_regular": 0,
        },
        also_check_state={"trust_amt_cf": 0}
    )

    # AMT actually triggers: $400K cap gain
    # Regular TI = $200K taxable, regular tax = $200K × 33% = $66,000
    # AMT taxable = $200K + $200K = $400K
    # AMT calc = ($400K - $173,205) × 20.5% = $226,795 × 0.205 = $46,492.97
    # Regular tax > AMT calc → no AMT excess this year (not triggered)
    # Wait, that's the same. AMT = 46K < regular 66K → no excess.
    # Need REALLY big cap gain to push AMT above regular.
    # $1M cap gain: TI = $500K taxable, regular = $500K × 33% = $165K
    # AMT taxable = $500K + $500K = $1M
    # AMT = ($1M - $173,205) × 20.5% = $169,503
    # AMT > regular by $4,503 → excess = $4,503 added to CF
    fails += run_case(
        "Inter vivos $1M cap gain → AMT triggers",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON"},
         "manual": {
             "T3": {"trust_type": 1},
             "T3_SCHEDULE_1": {"proceeds_disposition": 1000000, "acb": 0, "expenses": 0},
             "T3_SCHEDULE_9": {},
         }},
        {
            "T3.30": 500000,                                  # 50% × 1M
            "T3.47": 165000,                                  # 500K × 33%
            "T3_SCHEDULE_12.amt_taxable_income": 1000000,
            "T3_SCHEDULE_12.amt_calculated": round((1000000 - 173205) * 0.205, 2),
            "T3_SCHEDULE_12.amt_excess_over_regular": round((1000000 - 173205) * 0.205 - 165000, 2),
        },
        also_check_state={"trust_amt_cf": round((1000000 - 173205) * 0.205 - 165000, 2)}
    )

    # =====================================================================
    # 5. AMT recovery in following year
    # =====================================================================
    # Year 2: $4,503 AMT CF, regular trust income $50K → regular tax $16,500
    # AMT calc on $50K: max(0, ($50K - $173K) × 20.5%) = 0 (below exemption)
    # Recovery = min(CF $4,503, regular - AMT) = min($4,503, $16,500 - 0) = $4,503
    # CF closing = $0
    print()
    print("-- AMT recovery --")
    fails += run_case(
        "Y2: $4,503 AMT CF, $50K income → recovery $4,503, $0 close",
        {"year": 2025, "province": "ON",
         "filing": {"province": "ON"},
         "state_in": {"trust_amt_cf": 4503},
         "manual": {
             "T3": {"trust_type": 1, "06": 50000},
             "T3_SCHEDULE_1": {}, "T3_SCHEDULE_9": {},
         }},
        {
            "T3.30": 50000,
            "T3.47": 16500,                                   # 33% × 50K
            "T3_SCHEDULE_12.amt_calculated": 0,
            "T3_SCHEDULE_12.amt_recovery": 4503,
            "T3_SCHEDULE_12.close_amt_cf": 0,
        },
        also_check_state={"trust_amt_cf": 0}
    )

    # =====================================================================
    # 6. Multi-jurisdiction — admin in BC, beneficiaries in ON
    # =====================================================================
    # Province of residence at trust level = BC (where admin)
    # BC top rate 20.5% × $40K = $8,200
    print()
    print("-- Multi-jurisdiction (admin = BC) --")
    fails += run_case(
        "Inter vivos admin BC $40K → BC 20.5% flat",
        {"year": 2025, "province": "BC",
         "filing": {"province": "BC"},
         "manual": {
             "T3": {"trust_type": 1, "06": 40000},
             "T3_SCHEDULE_1": {}, "T3_SCHEDULE_9": {},
         }},
        {
            "T3.30": 40000,
            "T3.47": 13200,                                   # 33% × 40K
            "FORM_T3_PROV_BC.provincial_tax": 40000 * 0.205,
            "T3.48": 40000 * 0.205,
        }
    )

    print()
    print(f"=== Trust Pass 3: {fails} line(s) failed ===")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
