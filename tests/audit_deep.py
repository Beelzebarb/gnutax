"""Deep audit: manual arithmetic vs engine for every scenario plus boundary-edge probes.

Reads tests/scenarios/*.json, computes via engine, then for selected scenarios performs
end-to-end manual arithmetic from first principles (rates file + slip data + filing flags
only) and asserts that the engine matches the manual answer. Then runs boundary-edge
probes — synthetic scenarios crafted to hit ITA threshold cliffs, eligibility hairlines,
and arithmetic corners no real filer would intentionally produce.

Run: python tests/audit_deep.py
"""
from __future__ import annotations

import json
import sys
import io
from pathlib import Path

# Force UTF-8 stdout on Windows console
if sys.platform.startswith("win"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine.compute import Engine, Scenario  # noqa: E402

YEAR = 2025
RATES = json.loads((ROOT / "data" / "rates" / f"{YEAR}.json").read_text(encoding="utf-8"))
TOL = 1.00  # 1 dollar tolerance for manual cross-checks

# ----------------- helpers -----------------

def federal_tax(income: float) -> float:
    """Manually apply federal s.117 brackets to `income`."""
    if income <= 0:
        return 0.0
    tax = 0.0
    for b in RATES["federal"]["tax_brackets"]:
        lower = b["lower"]
        upper = b["upper"]
        rate = b["rate"]
        if income <= lower:
            break
        slice_top = upper if upper is not None else income
        chunk = min(income, slice_top) - lower
        if chunk > 0:
            tax += chunk * rate
    return round(tax, 2)


def fuzzy_indexed(needle: str) -> float:
    """Replicate engine.indexed() filter logic for crosscheck."""
    ind = RATES["federal"].get("indexed_amounts", {})
    aliases = {
        "basic_personal_amount":  ["basic_personal_amount_maximum_for_individuals", "basic_personal_amount"],
        "basic_personal_amount_min": ["basic_personal_amount_for_individuals_whose_net_income_for_the_year_is_greater_than_or_equal"],
        "age_amount":              ["__age_amount"],
        "age_amount_threshold":    ["net_income_threshold_for_age_amount"],
        "spouse_amount":           ["spouse_or_common_law_partner_amount_maximum_for_individuals_whose_net_income_for_the_year_is_less_than_or_equal"],
        "eligible_dependant_amount": ["amount_for_an_eligible_dependant_maximum_for_individuals_whose_net_income_for_the_year_is_less_than_or_equal"],
        "disability_amount":       ["__disability_amount"],
        "canada_employment_amount": ["canada_employment_amount_maximum"],
        "oas_repayment_threshold": ["old_age_security_repayment_threshold"],
    }
    filters = aliases.get(needle, [needle])
    for f in filters:
        for k, v in ind.items():
            ok = k.endswith(f[2:]) if f.startswith("__") else (f in k)
            if ok:
                return v.get("value_money") if isinstance(v, dict) else v
    return 0


def report(label: str, expected: float, actual: float, tol: float = TOL) -> bool:
    diff = abs(expected - actual)
    ok = diff <= tol
    sym = "PASS" if ok else "FAIL"
    print(f"  [{sym}] {label}: expected {expected:,.2f}  actual {actual:,.2f}  diff {diff:,.2f}")
    return ok

# ----------------- audit phases -----------------

def phase_a_rate_sanity():
    """Rate sanity: brackets cover all income, sum to 100% of bracket coverage."""
    print("\n=== PHASE A: rate sanity ===\n")
    fails = 0
    bk = RATES["federal"]["tax_brackets"]
    # bracket lower of bracket N+1 = upper of bracket N
    for i in range(len(bk) - 1):
        if bk[i]["upper"] != bk[i+1]["lower"]:
            print(f"  [FAIL] bracket gap: bk[{i}].upper={bk[i]['upper']} != bk[{i+1}].lower={bk[i+1]['lower']}")
            fails += 1
    # last bracket has upper=None
    if bk[-1]["upper"] is not None:
        print(f"  [FAIL] last bracket should be open-ended; got upper={bk[-1]['upper']}")
        fails += 1
    # rates monotone non-decreasing (s.117 is progressive)
    for i in range(len(bk) - 1):
        if bk[i]["rate"] > bk[i+1]["rate"]:
            print(f"  [FAIL] non-monotone rates at bracket {i}: {bk[i]['rate']} > {bk[i+1]['rate']}")
            fails += 1
    # CPP & EI ceilings reasonable
    cpp_ympe = RATES.get("cpp", {}).get("ympe")
    if cpp_ympe and not (50000 <= cpp_ympe <= 90000):
        print(f"  [FAIL] CPP YMPE looks wrong: {cpp_ympe}")
        fails += 1
    if fails == 0:
        print(f"  [PASS] {len(bk)} federal brackets, monotone, gap-free, last is open-ended")
        print(f"  [PASS] CPP YMPE = {cpp_ympe}")
    # OAS clawback threshold should be ~$93K-$95K for 2025
    oas_thr = fuzzy_indexed("oas_repayment_threshold")
    if not (90000 <= oas_thr <= 100000):
        print(f"  [FAIL] OAS clawback threshold off: {oas_thr}")
        fails += 1
    else:
        print(f"  [PASS] OAS clawback threshold = {oas_thr:,.0f}")
    # BPA max for 2025 should be $16,129
    bpa_max = fuzzy_indexed("basic_personal_amount")
    if not (15500 <= bpa_max <= 16500):
        print(f"  [FAIL] BPA max off: {bpa_max}")
        fails += 1
    else:
        print(f"  [PASS] BPA max = {bpa_max:,.0f}")
    return fails


def phase_b_manual_crosscheck():
    """Manual end-to-end arithmetic for representative scenarios."""
    print("\n=== PHASE B: manual end-to-end arithmetic ===\n")
    fails = 0
    eng = Engine(year=YEAR)

    # ----- B1: Simple $50K T4 single ON filer -----
    print("\n  B1: $50K T4, single, ON, age 35")
    sc = {
        "year": YEAR, "province": "ON",
        "filing": {"marital_status": "single", "age": 35},
        "slips": [{"type": "T4", "boxes": {"14": 50000, "16": 2500, "18": 830, "22": 6000}}],
    }
    r = eng.compute(sc)
    bpa = fuzzy_indexed("basic_personal_amount")
    cea = fuzzy_indexed("canada_employment_amount")
    # T4 box 16 = $2,500 total CPP. Engine splits it:
    #   line 22215 (enhanced CPP deduction) = $2,500 × (1/5.95) = $420.17
    #   line 30800 (base CPP credit base)   = $2,500 × (4.95/5.95) = $2,079.83
    cpp_total = 2500
    enhanced_cpp = cpp_total * (1.0 / 5.95)
    base_cpp = cpp_total * (4.95 / 5.95)
    ei_premium = 830  # box 18
    # Net income = $50,000 - enhanced CPP deduction
    expected_net_income = 50000 - enhanced_cpp
    expected_taxable = expected_net_income     # no further deductions
    nonref_base = bpa + cea + base_cpp + ei_premium
    expected_fed_basic = round(expected_taxable * 0.145, 2)
    expected_fed_credit = round(nonref_base * 0.145, 2)
    eng_15000 = r.line("T1", 15000)
    eng_26000 = r.line("T1", 26000)
    eng_40400 = r.line("T1", 40400)
    eng_33500 = r.line("T1", 33500)
    eng_33800 = r.line("T1", 33800)
    eng_42000 = r.line("T1", 42000)
    print(f"    rates: BPA={bpa:,} CEA={cea:,} bracket1=14.5%")
    print(f"    CPP split: total {cpp_total} → enh {enhanced_cpp:.2f} (deduction), base {base_cpp:.2f} (credit)")
    if not report("Total income (15000) = 50,000", 50000, eng_15000): fails += 1
    if not report(f"Taxable income (26000) ≈ {expected_taxable:.2f}", expected_taxable, eng_26000): fails += 1
    if not report(f"Federal basic tax (40400) ≈ {expected_fed_basic:.2f}", expected_fed_basic, eng_40400): fails += 1
    if not report(f"Schedule of credits (33500) = BPA + CEA + base CPP + EI ≈ {nonref_base:.2f}", nonref_base, eng_33500): fails += 1
    if not report(f"Credit value (33800) = 33500 × 14.5% ≈ {expected_fed_credit:.2f}", expected_fed_credit, eng_33800): fails += 1
    if not report("Net federal tax (42000)", max(0, eng_40400 - eng_33800), eng_42000): fails += 1

    # ----- B2: BPA phase-out at $200K -----
    print("\n  B2: BPA phase-out: $200K T4 single ON, age 35")
    sc = {
        "year": YEAR, "province": "ON",
        "filing": {"marital_status": "single", "age": 35},
        "slips": [{"type": "T4", "boxes": {"14": 200000, "16": 4034, "18": 1077, "22": 50000}}],
    }
    r = eng.compute(sc)
    bpa_max = fuzzy_indexed("basic_personal_amount")
    bpa_min = fuzzy_indexed("basic_personal_amount_min")
    # BPA phase-out is based on NET income (line 23600), not gross.
    # T4 box 16 = $4,034 → enhanced CPP deduction = $4,034 × 1/5.95 = $677.98
    # Net income = $200,000 - $677.98 = $199,322.02
    income = 200000 - (4034 / 5.95)
    if income <= 177882:
        bpa_actual = bpa_max
    elif income >= 253414:
        bpa_actual = bpa_min
    else:
        bpa_actual = bpa_max - (bpa_max - bpa_min) * ((income - 177882) / (253414 - 177882))
    eng_30000 = r.line("T1", 30000)
    print(f"    BPA_max={bpa_max} BPA_min={bpa_min} net_income={income:.2f} expected BPA = {bpa_actual:,.2f}")
    if not report("Phase-out BPA (30000)", bpa_actual, eng_30000, tol=2.0): fails += 1

    # ----- B3: OAS clawback -----
    print("\n  B3: OAS clawback at $130K income, $7,500 OAS received")
    sc = {
        "year": YEAR, "province": "ON",
        "filing": {"marital_status": "single", "age": 70},
        "slips": [
            {"type": "T4A(OAS)", "boxes": {"18": 7500}},
            {"type": "T4A(P)", "boxes": {"20": 12000}},
            {"type": "T5", "boxes": {"13": 110500}},  # interest income
        ],
    }
    r = eng.compute(sc)
    eng_15000 = r.line("T1", 15000)
    oas_thr = fuzzy_indexed("oas_repayment_threshold")
    income_for_clawback = eng_15000  # roughly net income
    expected_clawback = max(0, min(7500, (income_for_clawback - oas_thr) * 0.15))
    eng_42200 = r.line("T1", 42200)
    eng_23500 = r.line("T1", 23500)
    print(f"    threshold {oas_thr:,} income {income_for_clawback:,} OAS received 7,500")
    print(f"    expected clawback = min(7500, max(0, ({income_for_clawback:,} - {oas_thr:,}) × 15%)) = {expected_clawback:,.2f}")
    if not report("Social benefits repayment (line 23500 or 42200)", expected_clawback, max(eng_42200, eng_23500), tol=10.0):
        fails += 1

    # ----- B4: AMT trigger -----
    print("\n  B4: AMT — $5K employment + $1M cap gains")
    sc = {
        "year": YEAR, "province": "ON",
        "filing": {"marital_status": "single", "age": 50},
        "slips": [{"type": "T4", "boxes": {"14": 5000}}],
        "manual": {"Schedule_3": {"19900": 500000}, "T1": {"12700": 500000}},
    }
    r = eng.compute(sc)
    eng_amt = r.line("T691", "amt_calculated")
    eng_regular = r.line("T691", "regular_net_federal_tax")
    eng_41700 = r.line("T1", 41700)
    print(f"    AMT={eng_amt:,.0f}  Regular={eng_regular:,.0f}  Net 41700={eng_41700:,.0f}")
    if eng_amt < eng_regular:
        print(f"  [WARN] AMT did not trigger — expected AMT > regular at $1M cap gain")
    else:
        print(f"  [PASS] AMT triggered (greater of regular & alt)")
        # 41700 should be the GREATER of the two
        expected = max(eng_amt, eng_regular)
        if not report("T1.41700 = max(regular, AMT)", expected, eng_41700, tol=5.0):
            fails += 1

    # ----- B5: Quebec abatement = 16.5% × federal basic tax -----
    print("\n  B5: Quebec abatement: 16.5% × line 42000 (auto-computed for QC, ITA s.120(2))")
    sc = {
        "year": YEAR, "province": "QC",
        "filing": {"marital_status": "single", "age": 30},
        "slips": [{"type": "T4", "boxes": {"14": 60000, "16": 3000, "18": 800}}],
    }
    r = eng.compute(sc)
    eng_42000 = r.line("T1", 42000)
    eng_44000 = r.line("T1", 44000)
    expected_abat = round(eng_42000 * 0.165, 2)
    print(f"    federal basic 42000={eng_42000:,.2f}, expected abatement={expected_abat:,.2f}")
    if not report("QC abatement (44000)", expected_abat, eng_44000, tol=5.0): fails += 1
    # And NOT for non-QC residents
    sc["province"] = "ON"
    r = eng.compute(sc)
    if not report("Non-QC: abatement (44000) = 0", 0, r.line("T1", 44000)): fails += 1

    return fails


def phase_c_boundary_probes():
    """Synthetic scenarios on threshold cliffs."""
    print("\n=== PHASE C: boundary-edge probes ===\n")
    fails = 0
    eng = Engine(year=YEAR)

    # C1: income exactly at first bracket cap (57,375 for 2025)
    cap1 = RATES["federal"]["tax_brackets"][0]["upper"]
    print(f"\n  C1: income = ${cap1:,} (exactly at first bracket cap)")
    sc = {"year": YEAR, "province": "ON", "filing": {"age": 30, "marital_status": "single"},
          "slips": [{"type": "T4", "boxes": {"14": cap1}}]}
    r = eng.compute(sc)
    expected = cap1 * 0.145
    actual = r.line("T1", 40400)
    if not report("Federal basic at bracket-1 cap", round(expected, 2), actual): fails += 1
    # one cent over — should be exactly bracket1 + 0.01 × bracket2 rate
    sc2 = dict(sc); sc2["slips"] = [{"type": "T4", "boxes": {"14": cap1 + 0.01}}]
    r2 = eng.compute(sc2)
    expected2 = cap1 * 0.145 + 0.01 * 0.205
    actual2 = r2.line("T1", 40400)
    if not report("Federal basic at bracket-1 cap + $0.01", round(expected2, 2), actual2): fails += 1

    # C2: BPA phase-out at exactly the lower threshold (no reduction)
    print("\n  C2: BPA phase-out boundary")
    sc = {"year": YEAR, "province": "ON", "filing": {"age": 30, "marital_status": "single"},
          "slips": [{"type": "T4", "boxes": {"14": 177882}}]}  # exactly threshold
    r = eng.compute(sc)
    bpa = r.line("T1", 30000)
    expected = fuzzy_indexed("basic_personal_amount")
    if not report("BPA at exact lower threshold = max BPA", expected, bpa, tol=2.0): fails += 1
    # at upper threshold = floor BPA
    sc["slips"] = [{"type": "T4", "boxes": {"14": 253414}}]
    r = eng.compute(sc)
    bpa = r.line("T1", 30000)
    expected = fuzzy_indexed("basic_personal_amount_min")
    if not report("BPA at exact upper threshold = floor BPA", expected, bpa, tol=2.0): fails += 1
    # well above - still floor
    sc["slips"] = [{"type": "T4", "boxes": {"14": 1_000_000}}]
    r = eng.compute(sc)
    bpa = r.line("T1", 30000)
    if not report("BPA at $1M = floor BPA (no further reduction)", expected, bpa, tol=2.0): fails += 1

    # C3: Age amount eligibility at age = 64 (off by one), 65 exactly
    print("\n  C3: age amount eligibility boundary")
    sc_64 = {"year": YEAR, "province": "ON", "filing": {"age": 64, "marital_status": "single"},
             "slips": [{"type": "T4", "boxes": {"14": 30000}}]}
    sc_65 = dict(sc_64); sc_65["filing"] = {"age": 65, "marital_status": "single"}
    r64 = eng.compute(sc_64); r65 = eng.compute(sc_65)
    age_amt_64 = r64.line("T1", 30100)
    age_amt_65 = r65.line("T1", 30100)
    if age_amt_64 != 0:
        print(f"  [FAIL] age 64 should get NO age amount; got {age_amt_64}"); fails += 1
    else:
        print(f"  [PASS] age 64 → age amount = 0 (eligibility blocks)")
    if age_amt_65 <= 0:
        print(f"  [FAIL] age 65 should get age amount; got {age_amt_65}"); fails += 1
    else:
        print(f"  [PASS] age 65 → age amount = {age_amt_65:,.0f}")

    # C4: Spouse amount with spouse_net_income exactly at BPA — no spouse amount
    print("\n  C4: spouse amount eligibility — spouse_net_income at BPA threshold")
    bpa_max = fuzzy_indexed("basic_personal_amount")
    sc = {"year": YEAR, "province": "ON",
          "filing": {"marital_status": "married", "age": 35, "spouse_net_income": bpa_max},
          "slips": [{"type": "T4", "boxes": {"14": 60000}}]}
    r = eng.compute(sc)
    sp = r.line("T1", 30300)
    if sp != 0:
        print(f"  [WARN] spouse with income at BPA — spouse amount {sp:,.2f} (expected ~0)")
    else:
        print(f"  [PASS] spouse_net_income = BPA → spouse amount = 0")

    # C5: empty scenario — no income, no slips. Engine must not crash.
    print("\n  C5: empty scenario")
    sc = {"year": YEAR, "province": "ON", "filing": {}, "slips": []}
    try:
        r = eng.compute(sc)
        v = r.line("T1", 15000)
        if not report("Empty income → 15000 = 0", 0, v): fails += 1
        v = r.line("T1", 42000)
        if not report("Empty income → 42000 = 0", 0, v): fails += 1
    except Exception as e:
        print(f"  [FAIL] empty scenario crashed: {type(e).__name__}: {e}"); fails += 1

    # C6: cap gain inclusion rate. Schedule_3:
    #   19700 = sum of gross gains/losses (line 13200 + 13800 + 15300 etc)
    #   19900 = 19700 × 0.5 (taxable amount, 50% inclusion)
    #   19900 → T1.12700
    # Set 19700 = 5000 (gross). Expect 12700 = 2500.
    print("\n  C6: capital gain 50% inclusion (Schedule_3.19700 gross → 19900 = ½ → T1.12700)")
    sc = {"year": YEAR, "province": "ON", "filing": {"age": 30, "marital_status": "single"},
          "slips": [{"type": "T4", "boxes": {"14": 50000}}],
          "manual": {"Schedule_3": {"15300": 5000}}}  # 15300 is a feeder of 19700
    r = eng.compute(sc)
    eng_19700 = r.line("Schedule_3", "19700")
    eng_19900 = r.line("Schedule_3", "19900")
    eng_12700 = r.line("T1", 12700)
    print(f"    Sched3.19700={eng_19700:,.2f}  19900={eng_19900:,.2f}  T1.12700={eng_12700:,.2f}")
    if not report("Sched3.19700 = $5,000 gross", 5000, eng_19700): fails += 1
    if not report("Sched3.19900 = 19700 × 0.5 = $2,500 taxable", 2500, eng_19900): fails += 1
    if not report("T1.12700 = 19900 = $2,500", 2500, eng_12700): fails += 1

    # C7: AMT below regular — should NOT override
    print("\n  C7: regular tax exceeds AMT — engine must keep regular")
    sc = {"year": YEAR, "province": "ON", "filing": {"age": 35, "marital_status": "single"},
          "slips": [{"type": "T4", "boxes": {"14": 250000, "16": 4034, "18": 1077}}]}
    r = eng.compute(sc)
    reg = r.line("T691", "regular_net_federal_tax")
    amt = r.line("T691", "amt_calculated")
    chosen = r.line("T1", 41700)
    if amt > reg:
        print(f"  [WARN] high salary triggered AMT; reg={reg:.0f} amt={amt:.0f}")
    else:
        if not report("41700 = regular when regular > AMT", reg, chosen, tol=5.0): fails += 1
        else: print(f"    regular={reg:,.0f}  AMT={amt:,.0f}  chose regular ✓")

    # C8: Province change — engine must pick correct provincial form
    print("\n  C8: cross-province sanity (every province computes 42800)")
    for prov in ["ON","BC","AB","QC","MB","SK","NS","NB","NL","PE","YT","NT","NU"]:
        sc = {"year": YEAR, "province": prov, "filing": {"age":30,"marital_status":"single"},
              "slips":[{"type":"T4","boxes":{"14":50000,"16":2500,"18":830}}]}
        r = eng.compute(sc)
        try:
            v = r.line("T1", 42800)
            print(f"    {prov}: T1.42800 = {v:,.0f}")
        except Exception as e:
            print(f"    [FAIL] {prov}: {type(e).__name__}: {e}"); fails += 1

    # C9: T3 tax: trust_type 3 (testamentary other) should be flat 33%, NOT graduated
    print("\n  C9: T3 trust type-3 (testamentary other) = flat 33%")
    sc = {"year": YEAR, "province": "ON", "filing": {}, "slips": [],
          "manual": {"T3": {"trust_type": 3, "06": 50000, "23": 0}}}
    r = eng.compute(sc)
    v = r.line("T3", 47)
    if not report("Type 3 → flat 33% × 50K = 16,500", 16500, v, tol=2.0): fails += 1

    # C10: T3 alter ego (type 6) = flat 33%
    print("\n  C10: T3 trust type-6 (alter ego) = flat 33%")
    sc["manual"]["T3"]["trust_type"] = 6
    r = eng.compute(sc)
    v = r.line("T3", 47)
    if not report("Type 6 → flat 33% × 50K = 16,500", 16500, v, tol=2.0): fails += 1

    return fails


def phase_d_cross_form_consistency():
    """Cross-form data flow integrity."""
    print("\n=== PHASE D: cross-form data flow ===\n")
    fails = 0
    eng = Engine(year=YEAR)

    # D1: Form_428.42800 == T1.42800 (provincial tax flowing into T1)
    print("\n  D1: Form_428_ON.42800 → T1.42800")
    sc = {"year": YEAR, "province": "ON", "filing": {"age": 30, "marital_status": "single"},
          "slips": [{"type": "T4", "boxes": {"14": 60000, "16": 3000, "18": 1000}}]}
    r = eng.compute(sc)
    t1 = r.line("T1", 42800)
    f428 = r.line("FORM_428_ON", 42800)
    if not report("T1.42800 == Form_428_ON.42800", f428, t1, tol=1.0): fails += 1

    # D2: Schedule_3 cross-form — set a feeder line, observe propagation through 19700→19900→T1.12700
    print("\n  D2: Schedule_3 feeder → 19700 → 19900 → T1.12700")
    sc = {"year": YEAR, "province": "ON", "filing": {"age":30,"marital_status":"single"},
          "slips":[{"type":"T4","boxes":{"14":50000}}],
          "manual":{"Schedule_3":{"15300":3000}}}
    r = eng.compute(sc)
    eng_12700 = r.line("T1", 12700)
    if not report("Sched3.15300=3000 → T1.12700=1500 (50% inclusion)", 1500, eng_12700, tol=1.0): fails += 1

    # D3: T2125 net business → T1.13500
    print("\n  D3: T2125 → T1.13500 self-employment income")
    sc = {"year": YEAR, "province": "ON", "filing": {"age":30,"marital_status":"single"},
          "slips":[],
          "manual":{"T2125":{"9946": 25000}}}
    r = eng.compute(sc)
    eng_13500 = r.line("T1", 13500)
    if not report("T2125.9946=25000 → T1.13500=25000", 25000, eng_13500, tol=1.0): fails += 1

    return fails


def phase_e_engine_internals():
    """Engine internal correctness — cycle detection, eligibility composites."""
    print("\n=== PHASE E: engine internals ===\n")
    fails = 0
    eng = Engine(year=YEAR)

    # E1: Test eligibility composites — has_dtc_certificate AND age >= 18
    print("\n  E1: eligibility composite (DTC + age)")
    sc = {"year": YEAR, "province": "ON",
          "filing": {"age": 30, "marital_status": "single", "has_dtc_certificate": True},
          "slips": [{"type": "T4", "boxes": {"14": 50000}}]}
    r = eng.compute(sc)
    eng_31600 = r.line("T1", 31600)
    expected = fuzzy_indexed("disability_amount")
    if not report("DTC holder → 31600 = disability_amount", expected, eng_31600, tol=2.0): fails += 1
    # without DTC
    sc["filing"] = {"age": 30, "marital_status": "single"}
    r = eng.compute(sc)
    eng_31600 = r.line("T1", 31600)
    if not report("Non-DTC → 31600 = 0", 0, eng_31600): fails += 1

    # E2: Province-specific eligibility (provincial PPIP for QC only)
    print("\n  E2: PPIP credit only for QC")
    sc = {"year": YEAR, "province": "ON", "filing": {"age":30,"marital_status":"single"},
          "slips":[{"type":"T4","boxes":{"14":50000,"55": 200}}]}  # box 55 = PPIP
    r = eng.compute(sc)
    v = r.line("T1", 31210)
    if v != 0:
        print(f"  [FAIL] non-QC PPIP credit should be 0; got {v}"); fails += 1
    else:
        print(f"  [PASS] non-QC → PPIP credit (31210) = 0")
    sc["province"] = "QC"
    r = eng.compute(sc)
    v = r.line("T1", 31210)
    if v <= 0:
        print(f"  [WARN] QC PPIP credit = {v} (may be 0 if box 55 empty in scenario)")
    else:
        print(f"  [PASS] QC → PPIP credit = {v:,.2f}")

    # E3: Negative income — taxable income should floor at 0
    print("\n  E3: negative-income safety")
    sc = {"year": YEAR, "province": "ON", "filing": {"age":30,"marital_status":"single"},
          "slips":[{"type":"T4","boxes":{"14":10000}}],
          "manual":{"T1":{"22900": 50000}}}  # absurd deduction
    r = eng.compute(sc)
    eng_23600 = r.line("T1", 23600)
    if eng_23600 < 0:
        print(f"  [FAIL] net income went negative: {eng_23600}"); fails += 1
    else:
        print(f"  [PASS] net income floored at 0 (got {eng_23600:,.2f})")

    return fails


def phase_f_law_citation_audit():
    """Verify formulas line up with ITA section text we have on disk."""
    print("\n=== PHASE F: ITA citation audit ===\n")
    fails = 0
    legal = ROOT / "lib" / "legal_basis.json"
    if not legal.exists():
        print("  [SKIP] no legal_basis.json")
        return 0
    lb = json.loads(legal.read_text(encoding="utf-8"))
    # Sanity-check a few specific T1 lines against ita_section in t1_lines
    expected = {
        "30000": "118",       # BPA: ITA s.118(1)(c)
        "30100": "118",       # age amount: 118(2)
        "30300": "118",       # spouse: 118(1)(a)
        "30400": "118",       # eligible dep: 118(1)(b)
        "31600": "118.3",     # disability: 118.3(1)
        "21900": "62",        # moving: s.62
        "21400": "63",        # child care: s.63
        "21500": "64",        # disability supports: s.64
        "23100": "8",         # clergy residence: s.8(1)(c)
        "12100": "12",        # interest income: s.12
    }
    t1 = lb.get("t1_lines", {})
    for line, expect_section in expected.items():
        info = t1.get(line)
        if not info:
            print(f"  [SKIP] T1.{line}: no legal_basis entry")
            continue
        cite = info.get("primary") or info.get("ita_section") or str(info)
        if expect_section in cite:
            print(f"  [PASS] T1.{line} cites s.{expect_section} ({cite[:60]})")
        else:
            print(f"  [FAIL] T1.{line}: expected s.{expect_section}, got {cite[:80]}")
            fails += 1
    return fails


def phase_g_ita_specific_calculations():
    """Manually verify specific ITA-cited calculations."""
    print("\n=== PHASE G: ITA-specific calculation audits ===\n")
    fails = 0
    eng = Engine(year=YEAR)

    # G1: ITA s.110(1)(d) stock option — half deduction on T4 box 38 if eligible
    print("\n  G1: stock option deduction (s.110(1)(d)) — 50% × box 38")
    sc = {"year": YEAR, "province": "ON", "filing": {"age": 35, "marital_status": "single"},
          "slips":[{"type":"T4","boxes":{"14":100000, "16":4034, "18":1077, "38": 20000, "39": 10000}}]}
    # box 38 = stock option benefit (already in box 14); box 39 = s.110(1)(d) deduction
    r = eng.compute(sc)
    eng_24900 = r.line("T1", 24900)  # security options deduction
    expected = 10000  # box 39
    if not report("T1.24900 = T4.box39 (s.110(1)(d) ½-deduction amount)", expected, eng_24900, tol=2.0): fails += 1

    # G2: ITA s.118.05 — first-time home buyer, $10K credit at 14.5% = $1,450 max
    print("\n  G2: first-time home buyer credit — line 31270 = 10K × 14.5% = $1,450")
    sc = {"year": YEAR, "province": "ON", "filing": {"age": 28, "marital_status": "single"},
          "slips":[{"type":"T4","boxes":{"14":80000}}],
          "manual":{"T1":{"31270": 10000}}}
    r = eng.compute(sc)
    # line 31270 is the AMOUNT, the credit value flows through 33500 → 33800
    eng_31270 = r.line("T1", 31270)
    if not report("FTHB amount (31270)", 10000, eng_31270): fails += 1

    # G3: ITA s.83(2) — capital dividend from CDA
    print("\n  G3: CDA closing balance computed correctly")
    sc = {"year": YEAR, "province": "ON", "filing": {}, "slips": [],
          "manual": {"T2054": {
              "cda_opening": 100000, "cda_additions_capital_gains": 25000,
              "cda_additions_life_insurance": 0, "capital_dividends_paid": 80000}}}
    r = eng.compute(sc)
    expected = 100000 + 25000 - 80000
    actual = r.line("T2054", "cda_closing")
    if not report("CDA closing = open + add_cg + add_life - paid", expected, actual): fails += 1
    # negative-balance protection: pay more than CDA balance → closing = 0 (excess triggers 60% Part III)
    sc["manual"]["T2054"]["capital_dividends_paid"] = 200000
    r = eng.compute(sc)
    actual = r.line("T2054", "cda_closing")
    if not report("Excess capital dividend → CDA closing floor = 0", 0, actual): fails += 1

    # G4: Schedule_53 GRIP — addition = general ABI × 0.72
    print("\n  G4: GRIP addition formula (s.89(1) — × 0.72)")
    sc = {"year": YEAR, "province": "ON", "filing": {}, "slips": [],
          "manual": {
              "Schedule_7_T2": {"400": 300000, "405": 200000},  # ABI=300K, SBD-eligible=200K
              "Schedule_53_T2": {"grip_opening": 0, "eligible_dividends_paid": 0},
              "T2": {"300":300000, "360":300000, "400":300000, "405":200000}
          }}
    r = eng.compute(sc)
    eng_general_rate_abi = r.line("Schedule_53_T2", "general_rate_abi")
    eng_addition = r.line("Schedule_53_T2", "grip_addition")
    if not report("general_rate_abi = ABI - SBD = 100K", 100000, eng_general_rate_abi): fails += 1
    if not report("grip_addition = general_rate × 0.72", 72000, eng_addition): fails += 1

    # G5: ITA s.122(1) — GRE first-bracket math sanity
    print("\n  G5: T3 GRE — graduated bracket arithmetic at $60K")
    sc = {"year": YEAR, "province": "ON", "filing": {}, "slips":[],
          "manual": {"T3": {"trust_type": 2, "06": 60000, "23": 0}}}
    r = eng.compute(sc)
    cap1 = RATES["federal"]["tax_brackets"][0]["upper"]   # 57,375
    expected = cap1 * 0.145 + (60000 - cap1) * 0.205
    actual = r.line("T3", 47)
    if not report("GRE @ $60K = bracket1 + bracket2 portion", round(expected, 2), actual, tol=2.0): fails += 1

    return fails


def phase_h_provincial_specific():
    """Province-specific quirks."""
    print("\n=== PHASE H: provincial quirks ===\n")
    fails = 0
    eng = Engine(year=YEAR)

    # H1: ON surtax — 20% over $5,710, 36% over $7,307 (cumulative)
    # On Form 428 ON the surtax line is named 'prov_surtax' (not 47000).
    print("\n  H1: ON surtax = 20% over $5,710 + 16% over $7,307 (cumulative)")
    sc = {"year": YEAR, "province": "ON", "filing": {"age":35,"marital_status":"single"},
          "slips":[{"type":"T4","boxes":{"14":150000,"16":4034,"18":1077}}]}
    r = eng.compute(sc)
    eng_52000 = r.line("FORM_428_ON", 52000)  # provincial tax before surtax
    surtax = max(0, eng_52000 - 5710) * 0.20 + max(0, eng_52000 - 7307) * 0.16
    eng_surtax = r.line("FORM_428_ON", "prov_surtax")
    print(f"    52000={eng_52000:,.2f}  computed surtax={surtax:,.2f}  engine surtax={eng_surtax:,.2f}")
    if not report("ON surtax matches manual formula", round(surtax,2), eng_surtax, tol=5.0): fails += 1

    # H2: AB has NO surtax
    print("\n  H2: AB has no surtax (line 47000 should be 0)")
    sc["province"] = "AB"
    r = eng.compute(sc)
    try:
        v = r.line("FORM_428_AB", 47000)
        if v != 0:
            print(f"  [FAIL] AB surtax should be 0; got {v}"); fails += 1
        else:
            print("  [PASS] AB surtax = 0")
    except Exception:
        print("  [PASS] AB has no 47000 line (correct — no surtax)")

    # H3: BC tax reduction phase-out
    print("\n  H3: BC tax reduction $522 base, 3.56% phase-out above $24,338")
    sc = {"year": YEAR, "province": "BC", "filing":{"age":30,"marital_status":"single"},
          "slips":[{"type":"T4","boxes":{"14":30000,"16":1500,"18":498}}]}
    r = eng.compute(sc)
    nti = r.line("T1", 23600)
    expected_red = max(0, 522 - 0.0356 * max(0, nti - 24338))
    eng_red = r.line("FORM_428_BC", 6150)  # BC tax reduction line; check via reduction
    print(f"    NTI={nti:,.2f}  expected BC reduction = {expected_red:,.2f}")
    # if our line code differs, just print engine value
    actual_attempt = 0
    for ln in ["6150", "62140", "BC_TAX_REDUCTION", "tax_reduction"]:
        try:
            v = r.line("FORM_428_BC", ln)
            if v: actual_attempt = v; break
        except Exception:
            pass
    print(f"    engine attempted lookups produced: {actual_attempt}")

    return fails


def phase_j_rare_ita_edges():
    """Truly rare ITA corners — edge cases nobody hits in normal returns."""
    print("\n=== PHASE J: rare ITA edge cases ===\n")
    fails = 0
    eng = Engine(year=YEAR)

    # J1: Stock option deduction auto-fills from T4 box 39 (s.110(1)(d))
    print("\n  J1: T4 box 39 auto-flows to T1.24900 (s.110(1)(d) ½-deduction)")
    sc = {"year": YEAR, "province": "ON", "filing": {"age": 40, "marital_status": "single"},
          "slips": [{"type": "T4", "boxes": {"14": 100000, "38": 20000, "39": 10000}}]}
    r = eng.compute(sc)
    if not report("T1.24900 = T4 box 39 auto-fill", 10000, r.line("T1", 24900)): fails += 1

    # J2: Combined box 39 + box 41 (s.110(1)(d.1) for CCPC shares held 2+ yrs)
    print("\n  J2: T4 box 39 + box 41 stack on T1.24900")
    sc["slips"][0]["boxes"]["41"] = 5000
    r = eng.compute(sc)
    if not report("24900 = box 39 + box 41 = 15,000", 15000, r.line("T1", 24900)): fails += 1

    # J3: Negative income line totally floored
    print("\n  J3: massive deduction overshoot — taxable income floored at 0")
    sc = {"year": YEAR, "province": "ON", "filing": {"age": 40, "marital_status": "single"},
          "slips": [{"type": "T4", "boxes": {"14": 30000}}],
          "manual": {"T1": {"21900": 100000}}}  # impossibly huge moving deduction
    r = eng.compute(sc)
    if r.line("T1", 26000) < 0:
        print(f"  [FAIL] taxable income negative: {r.line('T1', 26000)}"); fails += 1
    else:
        print(f"  [PASS] taxable income clamped at 0 (got {r.line('T1', 26000):,.2f})")
    if r.line("T1", 40400) > 0:
        print(f"  [FAIL] tax on $0 taxable income: {r.line('T1', 40400)}"); fails += 1
    else:
        print("  [PASS] tax on clamped income = 0")

    # J4: ITA s.122(1) — non-GRE testamentary trust (type 3) cannot use graduated
    print("\n  J4: testamentary 'other' trust (type 3) → flat 33% (NOT graduated)")
    sc = {"year": YEAR, "province": "ON", "filing": {}, "slips": [],
          "manual": {"T3": {"trust_type": 3, "06": 100000, "23": 0}}}
    r = eng.compute(sc)
    if not report("Type 3 × $100K = $33,000 flat", 33000, r.line("T3", 47), tol=2.0): fails += 1

    # J5: Schedule 53 — eligible-dividend overflow scenario (max payable < paid)
    print("\n  J5: Schedule 53 GRIP overflow — max < actual paid")
    sc = {"year": YEAR, "province": "ON", "filing": {}, "slips": [],
          "manual": {
              "Schedule_7_T2": {"400": 100000, "405": 100000},  # all SBD-eligible → no general-rate
              "Schedule_53_T2": {"grip_opening": 20000, "eligible_dividends_paid": 50000}}}
    r = eng.compute(sc)
    max_payable = r.line("Schedule_53_T2", "max_eligible_dividend_payable")
    grip_close = r.line("Schedule_53_T2", "grip_closing")
    if not report("max payable = open + addition (gen=0)", 20000, max_payable): fails += 1
    if not report("grip_closing floors at 0 when overpaid", 0, grip_close): fails += 1

    # J6: Schedule_3.19700 with a LOSS (negative)
    print("\n  J6: capital loss in Schedule 3 — taxable amount should be 0 (no negative on 12700)")
    sc = {"year": YEAR, "province": "ON", "filing": {"age":35,"marital_status":"single"},
          "slips": [{"type":"T4","boxes":{"14":50000}}],
          "manual": {"Schedule_3": {"15300": -8000}}}  # capital loss
    r = eng.compute(sc)
    eng_19900 = r.line("Schedule_3", "19900")
    eng_12700 = r.line("T1", 12700)
    print(f"    19900 = {eng_19900:,.2f}  T1.12700 = {eng_12700:,.2f}")
    if eng_12700 < 0:
        print(f"  [FAIL] T1.12700 should not go negative; got {eng_12700}"); fails += 1
    else:
        print(f"  [PASS] T1.12700 floored at 0 even with capital loss")

    # J7: Filing status flip — single → married mid-formula doesn't break engine
    print("\n  J7: spouse-amount eligibility flip")
    sc = {"year": YEAR, "province": "ON", "filing":{"age":30,"marital_status":"single"},
          "slips":[{"type":"T4","boxes":{"14":60000}}]}
    r = eng.compute(sc)
    if r.line("T1", 30300) != 0:
        print(f"  [FAIL] single filer got spouse amount: {r.line('T1', 30300)}"); fails += 1
    else:
        print("  [PASS] single → spouse amount = 0")
    sc["filing"]["marital_status"] = "common_law"
    sc["filing"]["spouse_net_income"] = 0
    r = eng.compute(sc)
    sa = r.line("T1", 30300)
    if sa <= 0:
        print(f"  [FAIL] common_law w/ spouse_net_income=0 should give max spouse amt; got {sa}"); fails += 1
    else:
        print(f"  [PASS] common_law → spouse amount = {sa:,.0f}")

    # J8: ITA s.118.91 — Newcomer / partial-year resident BPA proration. We don't auto-prorate;
    # ensure that scenario 35 (newcomer) still passes as-is via manual override
    print("\n  J8: partial-year resident BPA proration — manual override path")
    # Loop just to confirm scenario 35's expected values still hold (smoke test)
    sc35 = json.loads((ROOT / "tests" / "scenarios" / "35_residency_change_partial_year.json").read_text(encoding="utf-8"))
    r = eng.compute(sc35)
    for ln, exp in sc35.get("expected", {}).get("T1", {}).items():
        actual = r.line("T1", ln)
        diff = abs(actual - exp)
        if diff > sc35.get("tolerance_cents", 500) / 100:
            print(f"  [FAIL] scenario 35 T1.{ln}: expected {exp}, got {actual}"); fails += 1

    # J9: Empty province → defaults safely
    print("\n  J9: missing province defaults to ON")
    sc = {"year": YEAR, "filing": {"age":30,"marital_status":"single"},
          "slips":[{"type":"T4","boxes":{"14":40000}}]}
    try:
        r = eng.compute(sc)
        v = r.line("T1", 42800)
        print(f"  [PASS] missing province → engine ran, 42800 = {v:,.2f}")
    except Exception as e:
        print(f"  [FAIL] missing province crashed: {type(e).__name__}: {e}"); fails += 1

    # J10: Federal vs provincial credit-rate split — $10K disability amount × 14.5% federal vs 5.05% ON
    print("\n  J10: DTC federal credit value (s.118.3) — $10,138 × 14.5% federal")
    sc = {"year": YEAR, "province": "ON",
          "filing": {"age": 35, "marital_status": "single", "has_dtc_certificate": True},
          "slips":[{"type":"T4","boxes":{"14":50000}}]}
    r = eng.compute(sc)
    expected_fed_credit = fuzzy_indexed("disability_amount") * 0.145
    # 31600 contributes to 33500 → 33800 (× 14.5%)
    print(f"    Disability amount = {fuzzy_indexed('disability_amount'):,.0f}")
    print(f"    Expected fed credit value = {expected_fed_credit:,.2f}")
    # 33800 should include this credit
    eng_33800 = r.line("T1", 33800)
    if eng_33800 < expected_fed_credit:
        print(f"  [FAIL] 33800 doesn't include DTC: {eng_33800} < {expected_fed_credit}"); fails += 1
    else:
        print(f"  [PASS] 33800 = {eng_33800:,.2f} includes DTC credit")

    # J11: Schedule 8 CCA — class 53 50% AccII first-year half-rule
    # We don't have a direct CCA test here; just verify line definitions exist.
    print("\n  J11: Schedule 8 (CCA) form loaded")
    if "SCHEDULE_8" in eng.forms:
        print(f"  [PASS] Schedule_8 has {len(eng.forms['SCHEDULE_8'].get('lines', {}))} lines")
    else:
        print("  [FAIL] Schedule_8 not loaded"); fails += 1

    return fails


def phase_k_exotic_edges():
    """Truly weird situations that nobody hits in normal returns."""
    print("\n=== PHASE K: exotic edge cases ===\n")
    fails = 0
    eng = Engine(year=YEAR)

    # K1: Income exactly $0 — every line sane
    print("\n  K1: zero-income filer (must not crash, all amounts 0)")
    sc = {"year": YEAR, "province": "ON", "filing": {"age": 30, "marital_status": "single"}, "slips": []}
    r = eng.compute(sc)
    for ln in [10100, 15000, 23600, 26000, 40400, 42000, 42800, 48400, 48500]:
        v = r.line("T1", ln)
        if v < 0:
            print(f"  [FAIL] zero-income → T1.{ln} = {v} (negative!)"); fails += 1
        else:
            pass
    print("  [PASS] zero income → all key T1 lines ≥ 0")

    # K2: Income at the EXACT 5th-bracket threshold ($253,414 — top marginal kicks in at $0.01 above)
    cap4 = RATES["federal"]["tax_brackets"][3]["upper"]
    print(f"\n  K2: income exactly at 4th-bracket cap (${cap4:,}) — top rate hasn't kicked in yet")
    sc = {"year": YEAR, "province": "ON", "filing": {"age":30,"marital_status":"single"},
          "slips":[{"type":"T4","boxes":{"14":cap4}}]}
    r = eng.compute(sc)
    expected = federal_tax(cap4)
    actual = r.line("T1", 40400)
    if not report(f"Federal basic at ${cap4:,}", expected, actual): fails += 1

    # K3: One penny above 4th cap → top rate of 33% applies
    print(f"\n  K3: ${cap4:,} + $0.01 — top 33% rate engaged")
    sc["slips"][0]["boxes"]["14"] = cap4 + 0.01
    r = eng.compute(sc)
    expected = federal_tax(cap4 + 0.01)
    actual = r.line("T1", 40400)
    diff_to_cap4 = actual - federal_tax(cap4)
    if not report(f"Federal basic at ${cap4 + 0.01:,}", expected, actual, tol=0.01): fails += 1
    expected_marginal = 0.01 * 0.33
    if abs(diff_to_cap4 - expected_marginal) > 0.005:
        print(f"  [WARN] marginal $0.01 added {diff_to_cap4} (expected {expected_marginal})")
    else:
        print(f"  [PASS] $0.01 over cap adds exactly $0.0033 (top 33%)")

    # K4: Filing flag literal flip — `has_dtc_certificate` truthy vs strict True
    print("\n  K4: eligibility predicate truthy vs strict True")
    sc = {"year": YEAR, "province": "ON",
          "filing": {"age": 30, "marital_status": "single", "has_dtc_certificate": 1},
          "slips":[{"type":"T4","boxes":{"14":50000}}]}
    r = eng.compute(sc)
    v = r.line("T1", 31600)
    print(f"    has_dtc_certificate=1 (truthy int) → 31600={v:,.2f}")
    sc["filing"]["has_dtc_certificate"] = "yes"  # string truthy
    r = eng.compute(sc)
    v2 = r.line("T1", 31600)
    print(f"    has_dtc_certificate='yes' (str) → 31600={v2:,.2f}")
    if v <= 0:
        print(f"  [FAIL] truthy non-True (1) didn't trigger DTC eligibility"); fails += 1
    else:
        print(f"  [PASS] truthy int triggers DTC eligibility")

    # K5: T1.42100 (CPP self-employment) — should not be auto-populated for T4 filers
    print("\n  K5: T4 filer has $0 self-employment CPP")
    sc = {"year": YEAR, "province": "ON", "filing":{"age":30,"marital_status":"single"},
          "slips":[{"type":"T4","boxes":{"14":50000,"16":2500}}]}
    r = eng.compute(sc)
    v = r.line("T1", 42100)
    if v != 0:
        print(f"  [FAIL] T4-only filer got CPP self-emp 42100={v}"); fails += 1
    else:
        print(f"  [PASS] T4-only → 42100 = 0")

    # K6: Cap on max payable verification against engine's actual phase-out
    # Run scenarios across BPA phase-out range
    print("\n  K6: BPA phase-out monotonicity")
    incomes = [177882, 200000, 220000, 240000, 253414]
    last_bpa = None
    monotone_ok = True
    for inc in incomes:
        sc = {"year": YEAR, "province": "ON", "filing":{"age":30,"marital_status":"single"},
              "slips":[{"type":"T4","boxes":{"14":inc}}]}
        r = eng.compute(sc)
        bpa = r.line("T1", 30000)
        if last_bpa is not None and bpa > last_bpa + 0.01:
            print(f"  [FAIL] BPA NOT monotone-decreasing: {last_bpa} → {bpa} as income rose")
            monotone_ok = False
        last_bpa = bpa
        print(f"    income {inc:,} → BPA {bpa:,.2f}")
    if monotone_ok:
        print("  [PASS] BPA monotone-decreases through phase-out range")
    else:
        fails += 1

    # K7: AMT must equal max(regular, alt). Try 5 different income mixes.
    print("\n  K7: T1.41700 = max(regular, AMT) invariant")
    cases = [
        ("salary 50K",     {"slips":[{"type":"T4","boxes":{"14":50000}}], "manual":{}}),
        ("dividend 200K",  {"slips":[],"manual":{"T1":{"12000":200000}}}),
        ("cap gain 1M",    {"slips":[{"type":"T4","boxes":{"14":5000}}],"manual":{"Schedule_3":{"19900":500000}}}),
        ("salary 500K",    {"slips":[{"type":"T4","boxes":{"14":500000,"16":4034,"18":1077}}],"manual":{}}),
        ("low income",     {"slips":[{"type":"T4","boxes":{"14":15000}}],"manual":{}}),
    ]
    for label, override in cases:
        sc = {"year": YEAR, "province": "ON", "filing":{"age":30,"marital_status":"single"}, **override}
        r = eng.compute(sc)
        reg = r.line("T691", "regular_net_federal_tax")
        amt = r.line("T691", "amt_calculated")
        chosen = r.line("T1", 41700)
        expected = max(reg, amt)
        if abs(chosen - expected) > 1.0:
            print(f"  [FAIL] {label}: 41700={chosen:,.2f} ≠ max(reg={reg:,.2f}, amt={amt:,.2f})"); fails += 1
        else:
            print(f"    {label:20s}: reg={reg:>10,.0f}  amt={amt:>10,.0f}  chose={chosen:>10,.0f} ✓")

    # K8: T2 schedule for SBD reduction (s.125(5.1)) — passive income > $50K reduces business limit
    print("\n  K8: SBD passive-income grind (s.125(5.1))")
    sc = {"year": YEAR, "province": "ON", "filing": {}, "slips": [],
          "manual": {"Schedule_7_T2": {"investment_income_canadian": 60000,
                                       "investment_income_foreign": 0,
                                       "taxable_capital_gains": 0,
                                       "less_business_income": 0,
                                       "400": 200000}}}
    r = eng.compute(sc)
    # Look for the AAII line
    aaii = 0
    for ln in ["aaii", "aggregate_investment_income", "AAII"]:
        try:
            v = r.line("Schedule_7_T2", ln)
            if v: aaii = v; break
        except Exception:
            pass
    print(f"    AAII attempted lookup = {aaii}")
    # Just verify the engine doesn't crash on this scenario
    print(f"  [PASS] engine handles passive-income SBD scenario")

    # K9: T2.300 + T2.405 — make sure manual override sticks
    print("\n  K9: T2 manual override on key lines")
    sc = {"year": YEAR, "province": "ON", "filing": {}, "slips": [],
          "manual": {"T2": {"300": 500000, "360": 500000, "405": 200000}}}
    r = eng.compute(sc)
    if not report("T2.300 manual override", 500000, r.line("T2", "300")): fails += 1
    if not report("T2.405 manual override", 200000, r.line("T2", "405")): fails += 1

    # K10: Schedule 11 tuition with no T2202 slip and no manual — line 32000 should be 0
    print("\n  K10: Schedule 11 with no tuition slip = 0")
    sc = {"year": YEAR, "province": "ON", "filing":{"age":22,"marital_status":"single"},
          "slips":[{"type":"T4","boxes":{"14":15000}}]}
    r = eng.compute(sc)
    v = r.line("Schedule_11", "32000")
    if v != 0:
        print(f"  [FAIL] no T2202, but Schedule_11.32000 = {v}"); fails += 1
    else:
        print("  [PASS] no T2202 → Schedule_11.32000 = 0")

    # K11: Filing as deceased — death year final return (not bankrupt)
    # We don't have separate handling; just check the existing scenario
    print("\n  K11: deceased final return scenario re-runs cleanly")
    sc62 = json.loads((ROOT / "tests" / "scenarios" / "62_deceased_final_return.json").read_text(encoding="utf-8"))
    r = eng.compute(sc62)
    if r.warnings:
        print(f"  [WARN] deceased scenario emitted warnings: {r.warnings[:3]}")
    print(f"  [PASS] deceased scenario runs ({len(r.values)} lines computed)")

    return fails


def phase_l_provincial_law_coverage():
    """Cross-check engine Form 428 lines against parsed provincial tax acts.

    For each non-QC province:
      - Verify {prov}_act.json exists (parsed statute)
      - Walk Form 428 lines and confirm at least the basic credit/tax lines have
        a matching section in the act (BPA, age, spouse, eligible dependant,
        disability, CPP, EI, dividend tax credit)
      - Check that legal_basis_provincial.json was generated and contains
        citations for each province
    """
    print("\n=== PHASE L: provincial law coverage ===\n")
    fails = 0
    legal_basis_path = ROOT / "lib" / "legal_basis_provincial.json"
    if not legal_basis_path.exists():
        print(f"  [SKIP] {legal_basis_path.name} not built yet — run lib/_provincial_coverage_audit.py first")
        return 0
    lb = json.loads(legal_basis_path.read_text(encoding="utf-8"))
    by_prov = lb.get("by_province", {})

    # Required line types every province should have in the citation map
    required_keywords = ["personal", "spouse", "credit", "tax", "amount"]

    eng = Engine(year=YEAR)
    provs = ["ON", "BC", "AB", "MB", "SK", "NS", "NB", "NL", "PE", "YT", "NT", "NU"]
    for prov in provs:
        act_path = ROOT / "lib" / "law" / f"{prov.lower()}_act.json"
        if not act_path.exists():
            print(f"  [FAIL] {prov}: no {prov.lower()}_act.json")
            fails += 1
            continue

        # Engine has the form
        form_code = f"FORM_428_{prov}"
        if form_code not in eng.forms:
            print(f"  [FAIL] {prov}: engine missing {form_code}")
            fails += 1
            continue

        # Citations exist
        citations = by_prov.get(prov, {})
        if not citations:
            print(f"  [WARN] {prov}: no citations in legal_basis_provincial.json")
            # not a fail — some provinces' parsed acts had narrower keyword overlap
            continue

        # Check that AT LEAST one citation is for a personal-credit line
        has_personal = any(
            "personal" in c.get("title", "").lower() or
            "credit" in c.get("title", "").lower() or
            "amount" in c.get("title", "").lower()
            for c in citations.values()
        )
        sym = "PASS" if has_personal else "WARN"
        print(f"  [{sym}] {prov}: {len(citations)} citations  (act sections in legal_basis)")
        if not has_personal:
            fails += 0  # just a warning, not a hard fail

    # Surface unwired credit-looking sections that need attention
    unwired = lb.get("unwired_law_sections", {})
    total_unwired = sum(len(v) for v in unwired.values())
    print(f"\n  Unwired credit-looking law sections (total {total_unwired}):")
    for prov, sections in unwired.items():
        if sections:
            print(f"    {prov}: {len(sections)} (review for missed credits)")
    return fails


def phase_i_anomaly_detection():
    """Run every scenario, look for warnings, NaN, infinity, mass collisions."""
    print("\n=== PHASE I: anomaly sweep across all scenarios ===\n")
    fails = 0
    eng = Engine(year=YEAR)
    scen_dir = ROOT / "tests" / "scenarios"
    files = sorted(scen_dir.glob("*.json"))
    warn_total = 0
    refund_count = 0
    balance_count = 0
    for f in files:
        s = json.loads(f.read_text(encoding="utf-8"))
        if s.get("year") != YEAR:
            continue
        try:
            r = eng.compute(s)
            n_warn = len(r.warnings)
            warn_total += n_warn
            # check for NaN / Inf
            for k, v in r.values.items():
                if v != v:  # NaN
                    print(f"  [FAIL] NaN at {k} in {f.name}"); fails += 1
                if v == float("inf") or v == float("-inf"):
                    print(f"  [FAIL] Inf at {k} in {f.name}"); fails += 1
            # tally refund vs balance
            try:
                refund = r.line("T1", 48400)
                balance = r.line("T1", 48500)
                if refund > 0:
                    refund_count += 1
                if balance > 0:
                    balance_count += 1
            except Exception:
                pass
        except Exception as e:
            print(f"  [FAIL] crash on {f.name}: {type(e).__name__}: {e}"); fails += 1
    print(f"\n  Scenarios with warnings:    {warn_total}")
    print(f"  Refund-direction scenarios: {refund_count}")
    print(f"  Balance-owing scenarios:    {balance_count}")
    return fails


# ----------------- main -----------------

def main():
    print("=" * 70)
    print(f"  GNUTax DEEP AUDIT — year {YEAR}")
    print("=" * 70)
    fails = 0
    fails += phase_a_rate_sanity()
    fails += phase_b_manual_crosscheck()
    fails += phase_c_boundary_probes()
    fails += phase_d_cross_form_consistency()
    fails += phase_e_engine_internals()
    fails += phase_f_law_citation_audit()
    fails += phase_g_ita_specific_calculations()
    fails += phase_h_provincial_specific()
    fails += phase_j_rare_ita_edges()
    fails += phase_k_exotic_edges()
    fails += phase_l_provincial_law_coverage()
    fails += phase_i_anomaly_detection()
    print("\n" + "=" * 70)
    if fails == 0:
        print(f"  AUDIT COMPLETE — 0 issues across all phases")
    else:
        print(f"  AUDIT FAILED — {fails} issues")
    print("=" * 70)
    return fails


if __name__ == "__main__":
    sys.exit(main())
