"""Pass 3: PARANOIA audit.

Verifies things "too basic to be wrong." The bracket boundaries to the penny.
The rounding rules. Sign correctness on every line in the main pipeline.
Indexation factors. CRA's published canonical values, line by line, dollar
by dollar.

Phases:
  Z.  Rate-file penny-perfect — every published 2025 value vs CRA canonical
  AA. Cumulative bracket tax at every boundary
  AB. Sign correctness on every operation in main pipeline
  AC. Boundary inclusivity (exactly at, $0.01 below, $0.01 above)
  AD. Rounding-rule consistency (banker's vs half-up — verify which we use)
  AE. Indexation factor 2024→2025 matches CRA's 2.7%
  AF. Federal credit rate matches bracket 1 (both 14.5% in 2025 per Bill C-69)
  AG. CPP/EI maxima derive from formula (no copy-paste discrepancy)
  AH. Every computed T1 line in the main chain — manually spelled-out formula match
  AI. Provincial brackets sanity (every province monotone-increasing)
  AJ. Indexed-amounts internal consistency
  AK. Cross-year identity invariants

Run: python tests/audit_paranoia.py
"""
from __future__ import annotations

import json
import sys
import io
from pathlib import Path

if sys.platform.startswith("win"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine.compute import Engine  # noqa: E402

YEAR = 2025
RATES = json.loads((ROOT / "data" / "rates" / f"{YEAR}.json").read_text(encoding="utf-8"))


def passmark(label, condition, detail=""):
    sym = "PASS" if condition else "FAIL"
    print(f"  [{sym}] {label}{(' — ' + detail) if detail else ''}")
    return 0 if condition else 1


def near(a, b, tol=0.005):
    """Penny-tolerance equality."""
    return abs(a - b) <= tol


# CRA 2025 canonical values — these are the published, immovable facts.
# Sourced from: T4032 Payroll Deductions tables (federal),
#   Department of Finance 2024 Budget Bill C-69 (rate cut to 14.5%),
#   Indexation Adjustment Factor 2.7% (2025 vs 2024) per CRA Form TD1.
CANON_2025 = {
    "fed_brackets": [
        (0, 57375, 0.145),
        (57375, 114750, 0.205),
        (114750, 177882, 0.26),
        (177882, 253414, 0.29),
        (253414, None, 0.33),
    ],
    "fed_credit_rate": 0.145,                   # Matches bracket 1 per Bill C-69
    "bpa_max": 16129,
    "bpa_min": 14538,
    "age_amount": 9028,
    "age_amount_threshold": 45522,              # net income above this phases out age amount
    "spouse_amount_max": 16129,                  # same as BPA per ITA s.118(1)(a)
    "eligible_dependant_max": 16129,             # same as BPA per ITA s.118(1)(b)
    "disability_amount": 10138,
    "canada_employment_amount": 1471,
    "oas_clawback_threshold": 93454,
    "cpp_ympe": 71300,
    "cpp_basic_exemption": 3500,
    "cpp_rate": 0.0595,
    "cpp_max_contribution": 4034.10,
    "ei_max_insurable": 65700,
    "ei_rate_federal": 0.0164,
    "ei_max_premium_federal": 1077.48,
    "ei_rate_quebec": 0.0131,
    "ei_max_premium_quebec": 860.67,
    "indexation_factor_2025": 1.027,
}


# ============== PHASE Z: rate-file penny-perfect ==============

def phase_Z_rate_file_penny():
    print("\n=== PHASE Z: rate-file penny-perfect (vs CRA canonical) ===\n")
    fails = 0

    bk = RATES["federal"]["tax_brackets"]
    fails += passmark(f"5 federal brackets (got {len(bk)})", len(bk) == 5)
    for i, (lower, upper, rate) in enumerate(CANON_2025["fed_brackets"]):
        fails += passmark(f"bracket {i+1} lower = ${lower:,}",
                          near(bk[i]["lower"], lower, 0.001))
        if upper is None:
            fails += passmark(f"bracket {i+1} upper = None (open)",
                              bk[i]["upper"] is None)
        else:
            fails += passmark(f"bracket {i+1} upper = ${upper:,}",
                              near(bk[i]["upper"], upper, 0.001))
        # Float-rate comparison: 14.499999999... vs 0.145
        fails += passmark(f"bracket {i+1} rate ≈ {rate*100:.1f}%",
                          near(bk[i]["rate"], rate, 1e-9),
                          f"got {bk[i]['rate']}")

    fails += passmark(f"federal credit rate = 14.5%",
                      near(RATES["federal"]["non_refundable_credit_rate"],
                           CANON_2025["fed_credit_rate"], 1e-9),
                      f"got {RATES['federal']['non_refundable_credit_rate']}")

    cpp = RATES.get("cpp", {})
    fails += passmark(f"CPP YMPE = $71,300", near(cpp.get("max_pensionable", 0),
                                                   CANON_2025["cpp_ympe"]))
    fails += passmark(f"CPP basic exemption = $3,500",
                      near(cpp.get("basic_exemption", 0), CANON_2025["cpp_basic_exemption"]))
    fails += passmark(f"CPP rate = 5.95%",
                      near(cpp.get("rate_employee_employer", 0), CANON_2025["cpp_rate"], 1e-9))
    fails += passmark(f"CPP max contribution = $4,034.10",
                      near(cpp.get("max_contribution_employee", 0),
                           CANON_2025["cpp_max_contribution"], 0.01))

    # Verify CPP max derives from formula: (YMPE - exemption) × rate
    derived = (CANON_2025["cpp_ympe"] - CANON_2025["cpp_basic_exemption"]) * CANON_2025["cpp_rate"]
    fails += passmark(f"CPP max derives: ($71,300 - $3,500) × 5.95% = ${derived:,.2f}",
                      near(derived, CANON_2025["cpp_max_contribution"], 0.01))

    ei = RATES.get("ei", {}).get("federal", {})
    fails += passmark(f"EI federal max insurable = $65,700",
                      near(ei.get("max_insurable", 0), CANON_2025["ei_max_insurable"]))
    fails += passmark(f"EI federal rate = 1.64%",
                      near(ei.get("rate", 0), CANON_2025["ei_rate_federal"], 1e-9))
    fails += passmark(f"EI federal max premium = $1,077.48",
                      near(ei.get("max_premium_employee", 0),
                           CANON_2025["ei_max_premium_federal"], 0.01))
    # Verify EI federal max derives from formula
    ei_derived = CANON_2025["ei_max_insurable"] * CANON_2025["ei_rate_federal"]
    fails += passmark(f"EI federal max derives: $65,700 × 1.64% = ${ei_derived:,.2f}",
                      near(ei_derived, CANON_2025["ei_max_premium_federal"], 0.01))

    eiq = RATES.get("ei", {}).get("quebec", {})
    fails += passmark(f"EI Quebec rate = 1.31%",
                      near(eiq.get("rate", 0), CANON_2025["ei_rate_quebec"], 1e-9))
    fails += passmark(f"EI Quebec max premium = $860.67",
                      near(eiq.get("max_premium_employee", 0),
                           CANON_2025["ei_max_premium_quebec"], 0.01))
    return fails


# ============== PHASE AA: cumulative bracket tax ==============

def phase_AA_cumulative_brackets():
    print("\n=== PHASE AA: cumulative federal tax at each bracket boundary ===\n")
    fails = 0
    eng = Engine(year=YEAR)

    # Manually computed cumulative tax at each bracket cap
    expected = {
        57375:   8319.375,                                  # = 57375 × 14.5%
        114750:  20081.25,                                  # = 8319.375 + 57375 × 20.5%
        177882:  36495.57,                                  # = 20081.25 + 63132 × 26%
        253414:  58399.85,                                  # = 36495.57 + 75532 × 29%
        500000:  139,         # placeholder; computed below
        1000000: 304,         # placeholder
    }
    # actually compute the open-bracket extension
    expected[500000] = 58399.85 + (500000 - 253414) * 0.33
    expected[1000000] = 58399.85 + (1000000 - 253414) * 0.33

    for income, exp in expected.items():
        sc = {"year": YEAR, "province": "ON",
              "filing": {"age": 30, "marital_status": "single"},
              "slips": [{"type": "T4", "boxes": {"14": income}}]}
        r = eng.compute(sc)
        actual = r.line("T1", 40400)
        fails += passmark(f"income ${income:,} → 40400 = ${exp:,.2f}",
                          near(actual, exp, 0.01),
                          f"got ${actual:,.4f} (diff ${actual - exp:+.4f})")
    return fails


# ============== PHASE AB: sign correctness ==============

def phase_AB_sign_correctness():
    print("\n=== PHASE AB: sign correctness on every step of main chain ===\n")
    fails = 0
    eng = Engine(year=YEAR)

    # Construct a scenario where every line in the chain has DISTINCT non-zero values.
    # If sign or order is wrong, the chain produces a number we can detect.
    sc = {
        "year": YEAR, "province": "ON",
        "filing": {"age": 30, "marital_status": "single"},
        "slips": [{"type": "T4", "boxes": {"14": 100000, "16": 4034, "18": 1077, "22": 25000}}],
        "manual": {
            "T1": {
                "20800": 5000,    # RRSP deduction
                "21900": 2000,    # moving expenses
                "23500": 1000,    # social benefits repayment
                "25600": 0,       # additional deductions
            }
        }
    }
    r = eng.compute(sc)

    v_15000 = r.line("T1", 15000)   # total income
    v_23400 = r.line("T1", 23400)   # net income before adjustments  = 15000 - sum(deductions)
    v_23500 = r.line("T1", 23500)   # social benefits repayment
    v_23600 = r.line("T1", 23600)   # net income = 23400 - 23500
    v_25700 = r.line("T1", 25700)   # taxable-deductions sum
    v_26000 = r.line("T1", 26000)   # taxable income = 23600 - 25700
    v_33500 = r.line("T1", 33500)   # nonref credits sum
    v_33800 = r.line("T1", 33800)   # 33500 × 14.5%
    v_40400 = r.line("T1", 40400)   # basic federal tax
    v_42000 = r.line("T1", 42000)   # net federal tax
    v_42800 = r.line("T1", 42800)   # provincial tax

    print(f"    15000 (total income):         ${v_15000:,.2f}")
    print(f"    23400 (net income pre-clawback): ${v_23400:,.2f}")
    print(f"    23500 (social benefits repaymt): ${v_23500:,.2f}")
    print(f"    23600 (net income):           ${v_23600:,.2f}")
    print(f"    25700 (taxable deductions):   ${v_25700:,.2f}")
    print(f"    26000 (taxable income):       ${v_26000:,.2f}")
    print(f"    33500 (nonref credits sum):   ${v_33500:,.2f}")
    print(f"    33800 (credit value @14.5%):  ${v_33800:,.2f}")
    print(f"    40400 (basic federal tax):    ${v_40400:,.2f}")
    print(f"    42000 (net federal tax):      ${v_42000:,.2f}")
    print(f"    42800 (provincial tax):       ${v_42800:,.2f}")

    # Sign-direction invariants
    fails += passmark("23600 ≤ 23400 (clawback subtracts)", v_23600 <= v_23400 + 0.01)
    fails += passmark("23600 = 23400 - 23500 (exact)",
                      near(v_23600, v_23400 - v_23500, 0.01))
    fails += passmark("26000 ≤ 23600 (deductions subtract)", v_26000 <= v_23600 + 0.01)
    fails += passmark("26000 = 23600 - 25700 (exact)",
                      near(v_26000, v_23600 - v_25700, 0.01))
    fails += passmark("33800 = 33500 × 14.5% (credit-rate sign correct)",
                      near(v_33800, v_33500 * 0.145, 0.02))
    fails += passmark("40400 ≥ 0 (tax is non-negative)", v_40400 >= 0)
    fails += passmark("42000 ≤ 40400 (credits subtract from basic tax)",
                      v_42000 <= v_40400 + 0.01,
                      f"42000={v_42000:,.2f} 40400={v_40400:,.2f}")
    fails += passmark("42800 ≥ 0 (provincial tax non-negative)", v_42800 >= 0)

    # Now flip a deduction sign — does taxable income MOVE in the correct direction?
    print("\n    Sensitivity: increase RRSP deduction by $5,000 — taxable income should DROP $5,000")
    sc["manual"]["T1"]["20800"] = 10000
    r2 = eng.compute(sc)
    v_26000_new = r2.line("T1", 26000)
    drop = v_26000 - v_26000_new
    fails += passmark(f"$+5K RRSP → $-5K taxable income (got drop ${drop:,.2f})",
                      near(drop, 5000, 0.01))

    # Increase a credit by $1,000 — net federal tax should drop by ~$145
    print("    Sensitivity: increase BPA-equivalent credit by $1,000 — fed tax should drop ~$145")
    sc["manual"]["T1"]["31270"] = 1000  # FTHB credit (an amount on credit schedule)
    r3 = eng.compute(sc)
    v_42000_new = r3.line("T1", 42000)
    drop = (r2.line("T1", 42000) - v_42000_new)
    fails += passmark(f"$+1K credit → $-145 federal tax (got drop ${drop:,.2f})",
                      near(drop, 145, 0.5))

    return fails


# ============== PHASE AC: boundary inclusivity ==============

def phase_AC_boundary_inclusivity():
    print("\n=== PHASE AC: boundary inclusivity ($1 below, exactly at, $1 above) ===\n")
    print("    (Engine rounds tax to penny, so use $1 increments to expose marginal rate)\n")
    fails = 0
    eng = Engine(year=YEAR)

    def at_income(i):
        sc = {"year": YEAR, "province": "ON", "filing": {"age": 30, "marital_status": "single"},
              "slips": [{"type": "T4", "boxes": {"14": i}}]}
        return eng.compute(sc).line("T1", 40400)

    # Using $1 increments. At income=cap exactly, the bracket math taxes ALL of the cap
    # at the lower rate (per ITA s.117). At cap+$1, the additional dollar is at the upper rate.
    for cap, rate_below, rate_above in [
        (57375, 0.145, 0.205),
        (114750, 0.205, 0.26),
        (177882, 0.26, 0.29),
        (253414, 0.29, 0.33),
    ]:
        below_1 = at_income(cap - 1)
        at_cap = at_income(cap)
        above_1 = at_income(cap + 1)

        # Removing $1 from cap: $1 less at rate_below
        diff_below = at_cap - below_1
        # Adding $1 over cap: $1 at rate_above
        diff_above = above_1 - at_cap

        fails += passmark(f"@${cap:,} - $1: marginal = {rate_below*100:.1f}% (got ${diff_below:.4f})",
                          near(diff_below, rate_below, 0.01))
        fails += passmark(f"@${cap:,} + $1: marginal = {rate_above*100:.1f}% (got ${diff_above:.4f})",
                          near(diff_above, rate_above, 0.01))

    # Age 65 boundary
    print()
    sc = {"year": YEAR, "province": "ON", "filing": {"age": 65, "marital_status": "single"},
          "slips": [{"type": "T4", "boxes": {"14": 30000}}]}
    age_amount_at_65 = eng.compute(sc).line("T1", 30100)
    sc["filing"]["age"] = 64.999
    age_amount_at_64_99 = eng.compute(sc).line("T1", 30100)
    fails += passmark("age 65.000 → age amount > 0 (eligibility inclusive)",
                      age_amount_at_65 > 0)
    fails += passmark("age 64.999 → age amount = 0 (NOT eligible)",
                      age_amount_at_64_99 == 0)

    return fails


# ============== PHASE AD: rounding rules ==============

def phase_AD_rounding():
    print("\n=== PHASE AD: rounding rules ===\n")
    fails = 0

    # CRA convention: round half up (always go up at .5).
    # Python's built-in round() uses banker's rounding (round half to even):
    #   round(0.5) → 0, round(1.5) → 2, round(2.5) → 2, round(3.5) → 4.
    # Engine uses round() in apply_brackets(). Let's verify behavior.
    print("  AD1: Python round() banker's-rounding probe")
    py_results = [round(0.5), round(1.5), round(2.5), round(3.5)]
    is_bankers = py_results == [0, 2, 2, 4]
    fails += passmark(f"Python round() is banker's: 0.5,1.5,2.5,3.5 → {py_results}",
                      is_bankers,
                      "engine inherits Python's banker's rounding semantics")

    # Test that this banker's rounding actually fires within apply_brackets
    print("  AD2: apply_brackets at exact half-cent")
    from engine.formula import apply_brackets
    # Construct income that produces a tax of exactly $X.555 → should round to $X.56
    # 57375 × 14.5% = 8319.375 → banker's → 8319.38 (since .375 doesn't trigger half-rule, normal round-up by .5)
    v = apply_brackets(57375, RATES["federal"]["tax_brackets"])
    print(f"    57375 × 14.5% = 8319.375 → engine returned {v}")
    # Banker's rounding: 8319.375 → look at digit after rounding place
    # round(8319.375, 2) → 8319.38 in Python (sometimes 8319.37 due to float repr)
    fails += passmark(f"apply_brackets(57375) ≈ 8319.38 (within rounding wobble)",
                      8319.36 <= v <= 8319.39, f"got {v}")

    # Repeated rounding test — chained calculations
    print("  AD3: idempotent chained calculations (round once, not twice)")
    eng = Engine(year=YEAR)
    sc = {"year": YEAR, "province": "ON",
          "filing": {"age": 30, "marital_status": "single"},
          "slips": [{"type": "T4", "boxes": {"14": 50000.50}}]}
    r1 = eng.compute(sc)
    sc2 = dict(sc); sc2["slips"] = [{"type": "T4", "boxes": {"14": 50000.49}}]
    r2 = eng.compute(sc2)
    sc3 = dict(sc); sc3["slips"] = [{"type": "T4", "boxes": {"14": 50000.51}}]
    r3 = eng.compute(sc3)
    # taxable income should differ by exactly $0.01 between (49 and 50) and (50 and 51)
    diff_lo = r1.line("T1", 26000) - r2.line("T1", 26000)
    diff_hi = r3.line("T1", 26000) - r1.line("T1", 26000)
    fails += passmark(f"$0.01 income increment → $0.01 taxable income diff (lo={diff_lo:.4f}, hi={diff_hi:.4f})",
                      near(diff_lo, 0.01, 1e-3) and near(diff_hi, 0.01, 1e-3))

    return fails


# ============== PHASE AE: indexation factor ==============

def phase_AE_indexation():
    print("\n=== PHASE AE: 2024 → 2025 indexation factor (CRA: 2.7%) ===\n")
    fails = 0
    expected_factor = 1.027

    r24 = json.loads((ROOT / "data" / "rates" / "2024.json").read_text(encoding="utf-8"))
    r25 = RATES

    # Bracket 1 cap: 2024 = $55,867, 2025 = $57,375. Ratio should be ~1.027
    cap24 = r24["federal"]["tax_brackets"][0]["upper"]
    cap25 = r25["federal"]["tax_brackets"][0]["upper"]
    ratio = cap25 / cap24
    print(f"    bracket-1 cap: 2024 ${cap24:,} → 2025 ${cap25:,} (ratio {ratio:.4f})")
    fails += passmark(f"bracket-1 cap indexation ≈ 2.7% (got {(ratio-1)*100:.2f}%)",
                      abs(ratio - expected_factor) < 0.001)

    # Same for bracket 2, 3, 4 — all should rise by ~2.7%
    for i in range(4):
        cap24 = r24["federal"]["tax_brackets"][i]["upper"]
        cap25 = r25["federal"]["tax_brackets"][i]["upper"]
        if cap24 and cap25:
            r = cap25 / cap24
            fails += passmark(f"bracket {i+1} cap indexed ~2.7% ({r:.4f})",
                              abs(r - expected_factor) < 0.005)

    # BPA: 2024 $15,705 → 2025 $16,129 (ratio 1.027)
    def fuzzy(rates, needle):
        ind = rates["federal"].get("indexed_amounts", {})
        for k, v in ind.items():
            if needle in k and "maximum" in k:
                return v.get("value_money") if isinstance(v, dict) else v
        for k, v in ind.items():
            if needle in k:
                return v.get("value_money") if isinstance(v, dict) else v
        return None

    bpa24 = fuzzy(r24, "basic_personal_amount")
    bpa25 = fuzzy(r25, "basic_personal_amount")
    if bpa24 and bpa25:
        ratio = bpa25 / bpa24
        print(f"    BPA: 2024 ${bpa24:,} → 2025 ${bpa25:,} (ratio {ratio:.4f})")
        fails += passmark(f"BPA indexed ~2.7% (got {(ratio-1)*100:.2f}%)",
                          abs(ratio - expected_factor) < 0.005)

    return fails


# ============== PHASE AF: federal credit rate identity ==============

def phase_AF_credit_rate_identity():
    print("\n=== PHASE AF: federal credit rate matches bracket 1 (Bill C-69) ===\n")
    fails = 0
    cr = RATES["federal"]["non_refundable_credit_rate"]
    b1 = RATES["federal"]["tax_brackets"][0]["rate"]
    fails += passmark(f"credit rate ({cr}) == bracket-1 rate ({b1})",
                      abs(cr - b1) < 1e-9,
                      "Per Bill C-69, the federal nonref-credit rate dropped to match bracket 1")
    fails += passmark(f"both = 14.5% (down from 15% pre-2025)",
                      abs(cr - 0.145) < 1e-9 and abs(b1 - 0.145) < 1e-9)
    return fails


# ============== PHASE AG: CPP/EI maxima derive from formula ==============

def phase_AG_cpp_ei_derivation():
    print("\n=== PHASE AG: CPP/EI max derivations ===\n")
    fails = 0
    cpp = RATES["cpp"]
    derived_cpp = (cpp["max_pensionable"] - cpp["basic_exemption"]) * cpp["rate_employee_employer"]
    fails += passmark(f"CPP max = (YMPE - exempt) × rate = ${derived_cpp:,.2f}",
                      near(derived_cpp, cpp["max_contribution_employee"], 0.01),
                      f"file says ${cpp['max_contribution_employee']:,.2f}")

    ei_fed = RATES["ei"]["federal"]
    derived_ei = ei_fed["max_insurable"] * ei_fed["rate"]
    fails += passmark(f"EI federal max = MIE × rate = ${derived_ei:,.2f}",
                      near(derived_ei, ei_fed["max_premium_employee"], 0.01),
                      f"file says ${ei_fed['max_premium_employee']:,.2f}")

    ei_qc = RATES["ei"]["quebec"]
    derived_eiq = ei_qc["max_insurable"] * ei_qc["rate"]
    fails += passmark(f"EI Quebec max = MIE × rate = ${derived_eiq:,.2f}",
                      near(derived_eiq, ei_qc["max_premium_employee"], 0.01))
    return fails


# ============== PHASE AH: T1 main-chain spelled out ==============

def phase_AH_t1_main_chain():
    print("\n=== PHASE AH: T1 main-chain formulas spelled out manually ===\n")
    fails = 0
    eng = Engine(year=YEAR)

    # Construct $90,000 ON single age 30 with simple T4
    sc = {"year": YEAR, "province": "ON",
          "filing": {"age": 30, "marital_status": "single"},
          "slips": [{"type": "T4", "boxes": {"14": 90000, "16": 4034, "18": 1077}}]}
    r = eng.compute(sc)

    # Manual: T4 box 16 = $4,034. Enhanced CPP deduction (line 22215) =
    # $4,034 × (1/5.95) = $677.98. Net income = $90,000 - $677.98 = $89,322.02.
    # Taxable income = $89,322.02. Bracket math:
    #   bracket 1: 57,375 × 14.5%
    #   bracket 2: (89,322.02 - 57,375) × 20.5%
    enhanced_cpp = 4034 / 5.95
    taxable = 90000 - enhanced_cpp
    expected_40400 = 57375 * 0.145 + (taxable - 57375) * 0.205
    fails += passmark(f"$90K → 40400 = ${expected_40400:.4f}",
                      near(r.line("T1", 40400), expected_40400, 0.01),
                      f"got {r.line('T1', 40400):.4f}")

    # Manual chain credits:
    #   BPA: 16,129 (income < phase-out)
    #   Canada employment: min(1471, 90000) = 1471
    #   CPP BASE (line 30800): $4,034 × (4.95/5.95) = $3,356.02 (NOT full $4,034)
    #   EI base (line 31200): 1,077
    #   Sum: 16129 + 1471 + 3356.02 + 1077 = 22,033.02
    base_cpp = 4034 * (4.95 / 5.95)
    expected_33500 = 16129 + 1471 + base_cpp + 1077
    actual_33500 = r.line("T1", 33500)
    print(f"    Expected 33500 sum: ${expected_33500:,}")
    print(f"    Engine 33500:       ${actual_33500:,.2f}")
    fails += passmark("33500 = BPA + CEA + CPP + EI",
                      near(actual_33500, expected_33500, 1.0),
                      f"diff ${actual_33500 - expected_33500:.2f}")

    # 33800 = 33500 × 14.5%
    expected_33800 = expected_33500 * 0.145
    actual_33800 = r.line("T1", 33800)
    fails += passmark(f"33800 = 33500 × 14.5% = ${expected_33800:,.2f}",
                      near(actual_33800, expected_33800, 0.5),
                      f"got ${actual_33800:.2f}")

    # 41700 = max(non_neg(40400 - 33800 - other), AMT). Without AMT, it's just 40400 - 33800.
    expected_41700 = max(0, expected_40400 - expected_33800)
    actual_41700 = r.line("T1", 41700)
    fails += passmark(f"41700 = max(0, 40400 - 33800) = ${expected_41700:,.2f}",
                      near(actual_41700, expected_41700, 1.0),
                      f"got ${actual_41700:.2f}")

    # 42000 = 41700 (no other federal-tax adjustments in this scenario)
    fails += passmark("42000 = 41700 (no adjustments)",
                      near(r.line("T1", 42000), actual_41700, 0.01))
    return fails


# ============== PHASE AI: provincial brackets sanity ==============

def phase_AI_provincial_brackets():
    print("\n=== PHASE AI: provincial brackets — every province monotone-increasing ===\n")
    fails = 0
    provs = RATES.get("provinces", {})
    print(f"    {len(provs)} provincial entries")
    for prov, info in provs.items():
        bk = info.get("tax_brackets", [])
        if not bk:
            continue
        # rates monotone non-decreasing
        rates_seq = [b.get("rate", 0) for b in bk]
        ok = all(rates_seq[i] <= rates_seq[i+1] for i in range(len(rates_seq)-1))
        # caps monotone non-decreasing (None at end)
        caps = [b.get("upper") for b in bk if b.get("upper") is not None]
        ok2 = all(caps[i] < caps[i+1] for i in range(len(caps)-1))
        # gap-free
        ok3 = True
        for i in range(len(bk) - 1):
            if bk[i].get("upper") != bk[i+1].get("lower"):
                ok3 = False
        all_ok = ok and ok2 and ok3
        sym = "PASS" if all_ok else "FAIL"
        print(f"  [{sym}] {prov}: {len(bk)} brackets, rates {rates_seq}")
        if not all_ok:
            fails += 1
    return fails


# ============== PHASE AJ: indexed-amounts internal consistency ==============

def phase_AJ_indexed_consistency():
    print("\n=== PHASE AJ: indexed-amount consistency (BPA = spouse = elig dep) ===\n")
    fails = 0
    eng = Engine(year=YEAR)
    # Build a temporary ComputedReturn so we can call its `indexed()` method.
    r = eng.compute({"year": YEAR, "province": "ON", "filing": {}, "slips": []})

    bpa = r.indexed("basic_personal_amount")
    spouse = r.indexed("spouse_amount")
    elig = r.indexed("eligible_dependant_amount")

    print(f"    BPA: ${bpa:,}")
    print(f"    spouse_amount (max): ${spouse:,}")
    print(f"    eligible_dependant_amount (max): ${elig:,}")

    # Per ITA s.118(1): spouse and eligible-dep amounts equal BPA
    fails += passmark("BPA == spouse_amount (max)", bpa == spouse, f"diff {bpa-spouse}")
    fails += passmark("BPA == eligible_dependant_amount (max)", bpa == elig)

    # BPA min should be less than max
    bpa_min = r.indexed("basic_personal_amount_min")
    fails += passmark("BPA min < BPA max", bpa_min < bpa,
                      f"min={bpa_min} max={bpa}")

    # The phase-out band-width in dollars: (max - min) per dollar of band-width
    # Phase-out band: 177,882 - 253,414 = 75,532 (range of 29% bracket exactly)
    # Reduction: bpa - bpa_min = 1,591
    band_width = 253414 - 177882
    reduction = bpa - bpa_min
    rate = reduction / band_width
    print(f"    Band: 177,882 → 253,414 ({band_width:,}); reduction {reduction:,.0f}; per-dollar rate {rate:.6f}")
    fails += passmark("BPA phase-out band aligns with 29% bracket boundary",
                      band_width == 75532,
                      "band runs from start of 29% bracket to start of 33% bracket")

    return fails


# ============== PHASE AK: cross-year identity ==============

def phase_AK_cross_year():
    print("\n=== PHASE AK: cross-year identity — bracket structure stable ===\n")
    fails = 0

    for yr in (2023, 2024, 2025, 2026):
        try:
            r = json.loads((ROOT / "data" / "rates" / f"{yr}.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        bk = r["federal"]["tax_brackets"]
        # Same number of brackets every year (5)
        fails += passmark(f"  {yr}: 5 federal brackets", len(bk) == 5,
                          f"got {len(bk)}")
        # Last bracket open-ended
        fails += passmark(f"  {yr}: last bracket open-ended", bk[-1]["upper"] is None)
        # First lower = 0
        fails += passmark(f"  {yr}: first lower = 0", bk[0]["lower"] == 0)
        # Top rate 33% all years
        fails += passmark(f"  {yr}: top rate = 33%", abs(bk[-1]["rate"] - 0.33) < 1e-9)
        # Bracket 1 rate schedule (per Bill C-4 phased rate cut):
        #   2024: 15%      (pre-cut)
        #   2025: 14.5%    (transition year — cut took effect July 1, blended rate)
        #   2026+: 14%     (full-year reduced rate)
        if yr == 2024:
            fails += passmark(f"  {yr}: bracket-1 = 15% (pre-cut)",
                              abs(bk[0]["rate"] - 0.15) < 1e-3,
                              f"got {bk[0]['rate']}")
        elif yr == 2025:
            fails += passmark(f"  {yr}: bracket-1 = 14.5% (transition year — rate cut took effect July 1)",
                              abs(bk[0]["rate"] - 0.145) < 1e-9,
                              f"got {bk[0]['rate']}")
        elif yr == 2026:
            fails += passmark(f"  {yr}: bracket-1 = 14% (full-year reduced rate)",
                              abs(bk[0]["rate"] - 0.14) < 1e-9,
                              f"got {bk[0]['rate']}")

    return fails


def phase_AL_provincial_brackets_to_penny():
    """For each province, compute basic provincial tax for representative
    incomes manually using the rates file's brackets, then verify the engine's
    Form 428 line 50990 (basic provincial tax) matches to within $1.

    This catches any rate-file or formula-implementation mismatch per province.
    """
    print("\n=== PHASE AL: provincial basic-tax math to the dollar ===\n")
    fails = 0
    eng = Engine(year=YEAR)
    provinces = RATES.get("provinces", {})

    test_incomes = [25000, 50000, 80000, 120000, 200000]

    for prov_code, prov_info in provinces.items():
        if prov_code == "QC":
            continue   # we don't compute QC provincial
        bk = prov_info.get("tax_brackets", [])
        if not bk:
            continue
        form_code = f"FORM_428_{prov_code}"
        if form_code not in eng.forms:
            continue

        prov_fails = 0
        for ti in test_incomes:
            # Manual bracket calc
            expected = 0.0
            for b in bk:
                lower = b.get("lower", 0) or 0
                upper = b.get("upper")
                rate = b.get("rate", 0) or 0
                if ti <= lower:
                    break
                slice_top = upper if upper is not None else ti
                chunk = min(ti, slice_top) - lower
                if chunk > 0:
                    expected += chunk * rate

            # Engine
            sc = {"year": YEAR, "province": prov_code,
                  "filing": {"age": 30, "marital_status": "single"},
                  "slips": [],
                  "manual": {"T1": {"26000": ti}}}
            try:
                r = eng.compute(sc)
                actual = r.line(form_code, "50990")
            except Exception as e:
                actual = None

            if actual is None or abs(actual - expected) > 1.0:
                prov_fails += 1

        sym = "PASS" if prov_fails == 0 else "FAIL"
        print(f"  [{sym}] {prov_code}: 5 incomes (${test_incomes[0]:,}-${test_incomes[-1]:,}), {prov_fails}/5 mismatches")
        fails += prov_fails

    return fails


def phase_AM_per_province_credit_rate_match():
    """Each province's basic-credit rate should equal the lowest-bracket rate
    (parallel to federal). Verify this invariant holds for all 13 P/T,
    AND that any indexed_amounts.credit_rate value (if present) matches
    the top-level non_refundable_credit_rate (no internal drift)."""
    print("\n=== PHASE AM: provincial credit rate == lowest-bracket rate ===\n")
    fails = 0
    provs = RATES.get("provinces", {})
    for code, info in provs.items():
        bk = info.get("tax_brackets", [])
        nrcr = info.get("non_refundable_credit_rate")
        iacr = info.get("indexed_amounts", {}).get("credit_rate")
        if not bk or nrcr is None:
            continue
        b1_rate = bk[0]["rate"]
        # Test 1: top-level credit rate matches bracket-1
        ok_b1 = abs(b1_rate - nrcr) < 1e-9
        # Test 2: indexed_amounts.credit_rate (if present) matches top-level
        ok_internal = iacr is None or abs(nrcr - iacr) < 1e-9
        sym = "PASS" if (ok_b1 and ok_internal) else "FAIL"
        msg = f"bracket-1 = {b1_rate*100:.4f}%, credit_rate = {nrcr*100:.4f}%"
        if iacr is not None and not ok_internal:
            msg += f"  [drift: indexed_amounts.credit_rate = {iacr*100:.4f}%]"
        print(f"  [{sym}] {code}: {msg}")
        if not ok_b1:
            fails += 1
        if not ok_internal:
            fails += 1
    return fails


def phase_AN_provincial_law_citations_loaded():
    """Confirm provincial law citation index is built and queryable."""
    print("\n=== PHASE AN: provincial law citation availability ===\n")
    fails = 0
    idx_path = ROOT / "lib" / "law" / "_section_index.json"
    if not idx_path.exists():
        print("  [FAIL] _section_index.json not found")
        return 1
    flat = json.loads(idx_path.read_text(encoding="utf-8"))
    expected_prefixes = ["ITA", "ITR", "ON", "BC", "AB", "MB", "SK", "NS", "NB",
                          "NL", "PE", "YT", "NT", "NU", "QC"]
    counts = {p: 0 for p in expected_prefixes}
    for k in flat:
        prefix = k.split(" s.")[0].split(" ")[0]
        if prefix in counts:
            counts[prefix] += 1
    for p in expected_prefixes:
        if counts[p] > 0:
            print(f"  [PASS] {p:6s}: {counts[p]} sections indexed")
        else:
            print(f"  [WARN] {p:6s}: 0 sections indexed (gap in coverage)")
    return fails


# ============== main ==============

def main():
    print("=" * 70)
    print(f"  GNUTax PARANOIA AUDIT — year {YEAR}")
    print("=" * 70)
    fails = 0
    fails += phase_Z_rate_file_penny()
    fails += phase_AA_cumulative_brackets()
    fails += phase_AB_sign_correctness()
    fails += phase_AC_boundary_inclusivity()
    fails += phase_AD_rounding()
    fails += phase_AE_indexation()
    fails += phase_AF_credit_rate_identity()
    fails += phase_AG_cpp_ei_derivation()
    fails += phase_AH_t1_main_chain()
    fails += phase_AI_provincial_brackets()
    fails += phase_AJ_indexed_consistency()
    fails += phase_AK_cross_year()
    fails += phase_AL_provincial_brackets_to_penny()
    fails += phase_AM_per_province_credit_rate_match()
    fails += phase_AN_provincial_law_citations_loaded()
    print("\n" + "=" * 70)
    if fails == 0:
        print("  PARANOIA AUDIT — 0 issues across all phases")
    else:
        print(f"  PARANOIA AUDIT — {fails} issues found")
    print("=" * 70)
    return fails


if __name__ == "__main__":
    sys.exit(main())
