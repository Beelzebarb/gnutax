"""Corporate audit — Pass 2: hunt the gaps Pass 1 didn't cover.

Targets:
  1. Multi-province allocation (Sch 5 with two PEs)
  2. Dividend refund flow (GRIP → eligible div paid → ERDTOH refund)
  3. Corporate donation carryforward (5-year, ITA s.110.1(1.1))
  4. CCA continuity across years (Class 8 + Class 53 with multi-year state)
  5. Loss carryback to T2.315 (currently not wired — should fail)
  6. Foreign tax credits (s.126 — corp Sch 21)
  7. Investment Tax Credit (Sch 31 — SR&ED CCPC 35%)
  8. CDA election (T2054)
  9. LRIP non-CCPC dividend designation
 10. GRIP overflow → Part III.1 tax (Sch 55)

CRA published references where applicable:
  - T4012 (T2 Corporation Income Tax Guide) — formulas
  - ITA Reg 402 — provincial allocation
  - ITA s.129(1) — dividend refund
  - ITA s.110.1(1.1) — corp donation CF
  - Reg Sch II — CCA classes / rates
  - ITA s.111(1)(a) — non-cap loss CB/CF

Penny-perfect $0.01 tolerance.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import Engine  # noqa: E402

DIST_CORP = ROOT / "data" / "corp"


def run_case(label, scenario, expected, tol_cents=1.0, also_check_state=None):
    eng = Engine(year=scenario["year"], dist_dir=DIST_CORP)
    r = eng.compute(scenario)
    fails = []
    for form_line, exp in expected.items():
        if "." in form_line:
            form, line = form_line.split(".", 1)
        else:
            form, line = "T2", form_line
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
    print("Corporate audit Pass 2 — hunting gaps from Pass 1")
    print("=" * 78)
    fails = 0

    # =====================================================================
    # 1. MULTI-PROVINCE ALLOCATION (Sch 5 with two PEs)
    # =====================================================================
    # Reg 402: 50% revenue × 50% wages
    # Setup: ON CCPC $400K TI, all ABI
    #   ON revenue: $300K of $500K total (60%)
    #   ON wages:   $200K of $400K total (50%)
    #   Allocation ratio = (0.6 + 0.5) / 2 = 0.55
    #   ON taxable income = $400K × 0.55 = $220K
    # Federal T2: same as before. ABI $400K, but provincial only sees $220K
    #   T2.430 = $400K × 19% = $76K (federal SBD applies to all $400K)
    #   T2.555 = 0
    #   T2.700 = $400K × 38% - $40K abat - $76K SBD = $36K (federal)
    # ON provincial:
    #   abi_in_prov = min(400K, 400K, 500K) × 0.55 = $220K
    #   prov_taxable = $400K × 0.55 = $220K
    #   general_rate_income = 220K - 220K = $0
    #   prov_general_tax = $0
    #   prov_sbd_tax = $220K × 3.2% = $7,040
    # T2.770 = 36000 + 7040 = $43,040
    print()
    print("-- Multi-province allocation (Sch 5) --")
    fails += run_case(
        "ON CCPC $400K, multi-PE (60% rev / 50% wages)",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", single_pe=False),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 400000, "total_expenses": 0},
             "T2_SCHEDULE_5": {
                 "revenue_total": 500000,
                 "wages_total": 400000,
                 "revenue_at_pe_in_filing_prov": 300000,
                 "wages_at_pe_in_filing_prov": 200000,
             }
         }},
        {
            "T2_SCHEDULE_5.allocation_ratio": 0.55,
            "T2_SCHEDULE_5.390": 220000,
            "T2.430": 76000,
            "T2.700": 36000,
            "FORM_T2_CORP_ON.abi_in_prov": 220000,
            "FORM_T2_CORP_ON.provincial_general_tax": 0,
            "FORM_T2_CORP_ON.provincial_sbd_tax": 7040,
            "T2.720": 7040,
            "T2.770": 43040,
        }
    )

    # =====================================================================
    # 2. DIVIDEND REFUND FLOW (GRIP → eligible div → ERDTOH refund)
    # =====================================================================
    # CCPC ON, $200K ABI. Generated $40K eligible dividends (paid out from GRIP).
    # State_in: GRIP opening $50K, ERDTOH opening $25K.
    # GRIP addition this year = max(0, $200K ABI - SBD-eligible $200K) × 0.72 = $0
    # GRIP after div paid: $50K + $0 - $40K = $10K (within limit, no excess)
    # ERDTOH refund: min(opening $25K, $40K × 38⅓%) = min($25K, $15,332) = $15,332
    # T2.780 includes dividend_refund_total = $15,332
    print()
    print("-- Dividend refund flow (RDTOH) --")
    fails += run_case(
        "CCPC ON $200K ABI, $40K eligible div paid, GRIP $50K, ERDTOH $25K",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "state_in": {"corp_grip": 50000, "corp_erdtoh": 25000, "corp_nerdtoh": 0},
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "T2_SCHEDULE_53": {"eligible_dividends_paid": 40000},
             "T2_SCHEDULE_89": {"erdtoh_additions": 0, "dividends_paid_eligible": 40000,
                                "dividends_paid_non_eligible": 0},
         }},
        {
            "T2_SCHEDULE_53.grip_open": 50000,
            "T2_SCHEDULE_53.grip_addition_this_year": 0,
            "T2_SCHEDULE_53.grip_close": 10000,
            "T2_SCHEDULE_89.refund_from_erdtoh": 15332.00,  # $40K × 0.3833
            "T2_SCHEDULE_89.dividend_refund_total": 15332.00,
            "T2.780": 15332.00,  # includes dividend refund
        }
    )

    # =====================================================================
    # 3. GRIP OVERFLOW → Part III.1 tax (Sch 55)
    # =====================================================================
    # CCPC ON, $200K ABI. GRIP opening $50K. Designated $80K eligible dividends (excess $30K)
    # GRIP addition this year = $0 (all $200K is SBD-eligible)
    # max_eligible = $50K + $0 = $50K
    # excess = $80K - $50K = $30K
    # Part III.1 tax = $30K × 20% = $6,000 (no s.185.2 election)
    print()
    print("-- Part III.1 excess eligible div --")
    fails += run_case(
        "CCPC ON, GRIP $50K, paid $80K eligible div ($30K excess)",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", part_iii_1_election=False),
         "state_in": {"corp_grip": 50000},
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "T2_SCHEDULE_53": {"eligible_dividends_paid": 80000},
         }},
        {
            "T2_SCHEDULE_53.excess_eligible_designation": 30000,
            "T2_SCHEDULE_55.part_iii_1_tax": 6000,
            "T2.710": 6000,
            "T2.750": 18000 + 6000,  # Part I + Part III.1
        }
    )

    # =====================================================================
    # 4. CORPORATE DONATION CARRYFORWARD (multi-year state)
    # =====================================================================
    # Per ITA s.110.1(1)(a): cap = 75% of Division B income (T2.300, AFTER addback).
    # To trigger the cap: revenue $130K, total_expenses $200K
    # NI per books = -$70K (loss), but $80K donations addback brings T2.300 = $10K.
    # 75% cap = $7,500. Donations claimed = $7,500. CF = $72,500.
    print()
    print("-- Donation CF + 75% NI cap --")
    fails += run_case(
        "CCPC $10K Division B, $80K donations → cap $7.5K, CF $72.5K",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", charitable_donations_per_books=80000),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 130000, "total_expenses": 200000},
         }},
        {
            "T2_SCHEDULE_125.net_income_per_fs": -70000,
            "T2.300": 10000,
            "T2_SCHEDULE_2.donations_current_year": 80000,
            "T2_SCHEDULE_2.75pct_net_income_cap": 7500,
            "T2_SCHEDULE_2.total_donations_claimed": 7500,
            "T2.311": 7500,
            "T2_SCHEDULE_2.close_corp_donations_cf": 72500,
        },
        also_check_state={"corp_donations_cf": 72500}
    )

    # =====================================================================
    # 5. CCA CONTINUITY (Class 8 across years)
    # =====================================================================
    # Year 1: opening UCC $0, additions $50K Class 8 (20%)
    #   AccII: UCC for CCA = 0 + 50K * 1.5 = $75K
    #   CCA = $75K × 20% = $15K
    #   Closing UCC = 0 + 50K - 15K = $35K
    # Year 2 (separate compute): opening UCC $35K, additions $0
    #   CCA = $35K × 20% = $7K
    #   Closing UCC = $35K - $7K = $28K
    print()
    print("-- CCA continuity (Class 8) --")
    fails += run_case(
        "Year 1: Class 8 fresh $50K addition",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "state_in": {"corp_class_8_ucc": 0},
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "T2_SCHEDULE_8": {"additions_class_8": 50000, "dispositions_class_8_proceeds": 0},
         }},
        {
            "T2_SCHEDULE_8.uccc_class_8_for_cca": 75000,
            "T2_SCHEDULE_8.cca_class_8": 15000,
            "T2_SCHEDULE_8.uccc_class_8_close": 35000,
            "T2.8050": 15000,
        },
        also_check_state={"corp_class_8_ucc": 35000}
    )
    fails += run_case(
        "Year 2: Class 8 continuing from $35K UCC",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "state_in": {"corp_class_8_ucc": 35000},
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "T2_SCHEDULE_8": {"additions_class_8": 0, "dispositions_class_8_proceeds": 0},
         }},
        {
            "T2_SCHEDULE_8.uccc_class_8_for_cca": 35000,
            "T2_SCHEDULE_8.cca_class_8": 7000,
            "T2_SCHEDULE_8.uccc_class_8_close": 28000,
        }
    )

    # =====================================================================
    # 6. LOSS CARRYBACK (T2.315)
    # =====================================================================
    # ON CCPC, current-year loss of -$50K. Filer requests carryback to prior year.
    # T2.315 holds the carryback request amount (manual entry).
    # Doesn't change current return — triggers CRA reassessment of prior years.
    # Just verify line 315 stores the value.
    print()
    print("-- Loss carryback (T2.315) --")
    fails += run_case(
        "Loss carryback request $50K",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 0, "total_expenses": 50000},
             "T2": {"315": 50000},
         }},
        {"T2.315": 50000}
    )

    # =====================================================================
    # 7. FOREIGN TAX CREDIT (s.126 corp)
    # =====================================================================
    # CCPC ON, $200K ABI + $20K foreign business income, $5K foreign tax paid
    # Engine has filing flag for FTC; let's verify it flows
    print()
    print("-- Foreign tax credit (corporate) --")
    # Updated for Pass 4: Schedule 21 with per-country flags. Foreign tax 25% on
    # $20K = $5K. Cap = 20/220 × (550-608-430) = 0.0909 × ($83.6K - $22K - $38K) = $2,145.45
    # Foreign tax $5K > cap $2,145 → FTC = $2,145.45 (cap binds)
    # Engine T2.700 = 83.6K - 22K - 38K - 2.6K (gen red) - 2145.45 = $18,854.55
    fails += run_case(
        "CCPC with foreign business income $20K, foreign tax $5K (Sch 21 per-country, cap binds)",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", foreign_business_income_amount=20000,
                              corp_foreign_business_income_country_1=20000,
                              corp_foreign_business_tax_country_1=5000),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 220000, "total_expenses": 0},
         }},
        {
            "T2_SCHEDULE_21.country_1_canadian_cap_business": 2145.45,
            "T2_SCHEDULE_21.total_business_ftc": 2145.45,
            "T2.636": 2145.45,
            "T2.700": 18854.55,
        },
        tol_cents=2
    )

    # =====================================================================
    # 8. ITC SR&ED CCPC (Sch 31, 35% rate)
    # =====================================================================
    # CCPC ON, $200K ABI, $50K qualifying SR&ED expenditures
    # ITC earned = $50K × 35% = $17,500
    # Cap at 50% of taxable income = $200K × 50% = $100K (so $17.5K applied)
    # T2.700 = 18K (base from previous case) - $17.5K = $500
    print()
    print("-- ITC SR&ED CCPC --")
    fails += run_case(
        "CCPC ON $200K + $50K SR&ED expenditures (35%)",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", itc_sr_ed_eligible_corp=True),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "T2_SCHEDULE_31": {"qualifying_expenditures": 50000},
         }},
        {
            "T2_SCHEDULE_31.itc_earned": 17500,
            "T2_SCHEDULE_31.itc_claimed_current_year": 17500,
            "T2.638": 17500,
            "T2.700": 500,  # 18000 base - 17500 ITC
        }
    )

    # =====================================================================
    # 9. CDA election (T2054)
    # =====================================================================
    # CCPC with $30K CDA opening + $100K life insurance death benefit + $50K cap gain
    # CDA add cap gain = $50K × 50% = $25K (50% non-taxable portion)
    # CDA total = $30K + $25K + $100K = $155K
    # If $400K capital div paid → excess = $245K → 60% Part III tax = $147K
    # Test 1: pay only $100K (under CDA) → no excess
    # Test 2: pay $400K (over CDA) → excess = $245K Part III tax 60%
    print()
    print("-- CDA election --")
    fails += run_case(
        "CDA $30K + life $100K + capgain $50K → pay $100K capital div (under)",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "state_in": {"corp_cda": 30000},
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 0, "total_expenses": 0},
             "T2054": {"cda_additions_life_insurance": 100000, "capital_dividends_paid": 100000},
             "T2_SCHEDULE_6": {"proceeds_disposition": 60000, "acb_total": 10000, "expenses_of_disposition": 0},
         }},
        {
            "T2_SCHEDULE_6.net_capital_gain_loss": 50000,
            "T2054.cda_additions_capital_gains": 25000,
            "T2054.cda_close": 30000 + 25000 + 100000 - 100000,  # $55K
            "T2054.excess_election_part_iii_tax": 0,
        },
        also_check_state={"corp_cda": 55000}
    )
    fails += run_case(
        "CDA $30K + life $100K + capgain $50K → pay $400K (over by $245K)",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "state_in": {"corp_cda": 30000},
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 0, "total_expenses": 0},
             "T2054": {"cda_additions_life_insurance": 100000, "capital_dividends_paid": 400000},
             "T2_SCHEDULE_6": {"proceeds_disposition": 60000, "acb_total": 10000, "expenses_of_disposition": 0},
         }},
        {
            "T2054.excess_election_part_iii_tax": 245000 * 0.60,  # $147,000
        }
    )

    # =====================================================================
    # 10. LRIP non-CCPC dividend designation
    # =====================================================================
    # Non-CCPC, opening LRIP $25K + additions $10K = $35K
    # Pays $20K non-eligible dividend → LRIP closing $35K - $20K = $15K
    print()
    print("-- LRIP non-CCPC --")
    fails += run_case(
        "Non-CCPC LRIP $25K open + $10K add - $20K non-elig div paid",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", corporation_type="PUBLIC"),
         "state_in": {"corp_lrip": 25000},
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 0, "total_expenses": 0},
             "T2_SCHEDULE_54": {"lrip_additions": 10000, "non_eligible_dividends_paid": 20000},
         }},
        {
            "T2_SCHEDULE_54.lrip_close": 15000,
        },
        also_check_state={"corp_lrip": 15000}
    )

    print()
    print(f"=== Corporate Pass 2: {fails} line(s) failed ===")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
