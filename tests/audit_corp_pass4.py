"""Corporate audit Pass 4 — closing the deepest gaps.

Targets:
  1. Schedule 21 — per-country FTC (business + non-business), 5 countries
  2. T2_SURPLUS — exempt / taxable / hybrid / pre-acquisition surplus deductions (s.113)
  3. Schedule 27 — M&P profits ratio with Reg 5202 (100/85 capital gross-up)
  4. Cross-corp Part IV — connected-corp dividend refund passes through
  5. GIFI Schedule 100 balance-sheet check
  6. GIFI Schedule 125 income-statement totals match T2.125

Penny-perfect $0.01.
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
    print("Corporate audit Pass 4 — deep gap closure")
    print("=" * 78)
    fails = 0

    # =====================================================================
    # 1. Schedule 21 — Per-country FTC (business)
    # =====================================================================
    # ON CCPC, $200K total income.
    # Country 1: $30K foreign biz income, $9K foreign tax paid.
    #   Sch 21 cap = $30K / $200K × (line 550 - line 608 - line 430)
    #   line 550 = 200K × 38% = $76K
    #   line 608 = $20K abate
    #   ABI = 200K - 30K foreign biz = $170K
    #   line 430 = min(170K, 200K, 500K) × 19% = $32.3K
    #   cap = 30/200 × (76 - 20 - 32.3) = 0.15 × 23.7K = $3,555
    #   FTC = min($9K, $3,555) = $3,555
    #   Excess = $9K - $3,555 = $5,445 → CF
    print()
    print("-- Schedule 21 per-country business FTC --")
    fails += run_case(
        "Country 1: $30K foreign biz, $9K tax → cap $3,555, excess $5,445 CF",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", foreign_business_income_amount=30000,
                              corp_foreign_business_income_country_1=30000,
                              corp_foreign_business_tax_country_1=9000),
         "manual": {"T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0}}},
        {
            "T2_SCHEDULE_21.country_1_foreign_income_business": 30000,
            "T2_SCHEDULE_21.country_1_foreign_tax_business": 9000,
            "T2_SCHEDULE_21.country_1_canadian_cap_business": 3555,
            "T2_SCHEDULE_21.country_1_ftc_business": 3555,
            "T2_SCHEDULE_21.country_1_business_excess": 5445,
            "T2_SCHEDULE_21.total_business_ftc": 3555,
            "T2.636": 3555,
        },
        also_check_state={"corp_ftc_business_cf": 5445}
    )

    # =====================================================================
    # 2. Schedule 21 — Multi-country
    # =====================================================================
    # 3 countries with foreign income, all under cap → all fully deductible
    # 3 countries with foreign income, foreign tax 20% rate > Canadian effective ~11.85%
    # so cap binds for all. Total FTC = sum of caps.
    # cap_i = foreign_income_i / 200K × ($76K - $20K - $32.3K) = foreign_income_i × 0.1185
    fails += run_case(
        "3 countries: $5K/$10K/$15K, 20% foreign tax — cap binds, total $3,555",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", foreign_business_income_amount=30000,
                              corp_foreign_business_income_country_1=5000,
                              corp_foreign_business_tax_country_1=1000,
                              corp_foreign_business_income_country_2=10000,
                              corp_foreign_business_tax_country_2=2000,
                              corp_foreign_business_income_country_3=15000,
                              corp_foreign_business_tax_country_3=3000),
         "manual": {"T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0}}},
        {
            # Each country is capped at foreign_income_i / 200K × $23,700
            "T2_SCHEDULE_21.country_1_ftc_business": 592.50,
            "T2_SCHEDULE_21.country_2_ftc_business": 1185.00,
            "T2_SCHEDULE_21.country_3_ftc_business": 1777.50,
            "T2_SCHEDULE_21.total_business_ftc": 3555.00,
            "T2.636": 3555.00,
        }
    )

    # =====================================================================
    # 3. Surplus accounts — exempt surplus dividend (100% deduction)
    # =====================================================================
    # CCPC ON, $200K Cdn income + $50K dividend from foreign affiliate (exempt surplus)
    # T2.300 = $250K
    # s.113(1)(a) deduction = $50K (full)
    # T2.320 = $50K (s.113 deduction)
    # T2.360 = $250K - $50K = $200K
    # Tax on $200K all-ABI CCPC = $24,400 (Pass 1 baseline)
    print()
    print("-- T2_SURPLUS s.113 dividend deductions --")
    fails += run_case(
        "$200K Cdn + $50K exempt-surplus div → 100% deduct",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "state_in": {"corp_exempt_surplus": 100000},
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 250000, "total_expenses": 0},
             "T2_SURPLUS": {"dividend_from_exempt_surplus": 50000},
         }},
        {
            "T2_SURPLUS.deduction_exempt": 50000,
            "T2_SURPLUS.total_s113_deduction": 50000,
            "T2.320": 50000,
            "T2.360": 200000,                    # $250K - $50K
            "T2_SURPLUS.exempt_surplus_close": 50000,
        },
        also_check_state={"corp_exempt_surplus": 50000}
    )

    # =====================================================================
    # 4. Surplus — Taxable surplus with FAT factor
    # =====================================================================
    # FAT 1.25 (foreign tax effectively 20%), $40K dividend → deduction = 40 × 1.25 = $50K
    fails += run_case(
        "$40K taxable-surplus div, FAT 1.25 → $50K deduction",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", corp_fat_factor=1.25),
         "state_in": {"corp_taxable_surplus": 100000},
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "T2_SURPLUS": {"dividend_from_taxable_surplus": 40000},
         }},
        {
            "T2_SURPLUS.deduction_taxable": 50000,
            "T2_SURPLUS.total_s113_deduction": 50000,
        }
    )

    # =====================================================================
    # 5. Surplus — Hybrid surplus (50% deduction)
    # =====================================================================
    fails += run_case(
        "$60K hybrid-surplus div → 50% = $30K deduction",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", corp_fat_factor=0),
         "state_in": {"corp_hybrid_surplus": 100000},
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "T2_SURPLUS": {"dividend_from_hybrid_surplus": 60000},
         }},
        {
            "T2_SURPLUS.deduction_hybrid_50pct": 30000,
        }
    )

    # =====================================================================
    # 6. Schedule 27 — M&P profits ratio with Reg 5202 (100/85 gross-up)
    # =====================================================================
    # M&P labour $80K, M&P capital $40K
    # Total labour $100K, total capital $50K
    # Numerator = 80K + 40K × (100/85) = 80K + 47,058.82 = $127,058.82
    # Denominator = 100K + 50K = $150K
    # Ratio = 127,058.82 / 150K = 0.8470588...
    print()
    print("-- Schedule 27 M&P profits ratio (Reg 5202) --")
    fails += run_case(
        "M&P 80K labour + 40K capital / total 100K + 50K → ratio 0.8471",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 100000, "total_expenses": 0},
             "T2_SCHEDULE_27": {
                 "mp_labour_cost": 80000, "mp_capital_cost": 40000,
                 "total_labour_cost": 100000, "total_capital_cost": 50000,
             },
         }},
        {
            "T2_SCHEDULE_27.numerator": round(80000 + 40000 * (100/85), 2),
            "T2_SCHEDULE_27.denominator": 150000,
            "T2_SCHEDULE_27.mp_profits_ratio": round((80000 + 40000 * (100/85)) / 150000, 6),
        },
        tol_cents=2
    )

    # =====================================================================
    # 7. Cross-corp Part IV — connected dividend refund flow
    # =====================================================================
    # CCPC receiving $30K dividend from connected payer corp.
    # The payer received a $11.5K refund (38⅓% × $30K).
    # Per s.186(1)(b), Part IV = 11.5K (passes through).
    # Receiver's Part IV via Sch 3 = 11.5K.
    print()
    print("-- Cross-corp connected dividend Part IV --")
    fails += run_case(
        "$30K connected div, payer refund $11.5K → receiver Part IV $11.5K",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", connected_corp_dividend_refund_received=11500),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 30000, "total_expenses": 0},
             "T2_SCHEDULE_3": {"div_from_connected_canadian": 30000},
         }},
        {
            "T2_SCHEDULE_3.part_iv_on_connected": 11500,
            "T2_SCHEDULE_3.part_iv_tax_payable": 11500,
            "T2.712": 11500,
        }
    )

    # =====================================================================
    # 8. GIFI Sch 125 totals
    # =====================================================================
    # Revenue $500K, COGS $200K, opex $150K
    # Total revenue = $500K
    # Total COGS = $200K
    # Total expenses = COGS + opex = $350K
    # Net income = $500K - $350K = $150K
    print()
    print("-- GIFI Sch 125 income statement --")
    fails += run_case(
        "Sch 125: rev $500K - COGS $200K - opex $150K = NI $150K",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "manual": {
             "T2_SCHEDULE_125": {
                 "sales_revenue": 500000,
                 "cogs_materials": 100000, "cogs_labour": 60000, "cogs_other": 40000,
                 "salaries_wages": 80000, "rent_occupancy": 30000, "other_opex": 40000,
             },
         }},
        {
            "T2_SCHEDULE_125.total_revenue": 500000,
            "T2_SCHEDULE_125.total_cogs": 200000,
            "T2_SCHEDULE_125.gross_profit": 300000,
            "T2_SCHEDULE_125.total_expenses": 200000 + 80000 + 30000 + 40000,  # 350K
            "T2_SCHEDULE_125.net_income_per_fs": 150000,
            "T2.125": 150000,
        }
    )

    # =====================================================================
    # 9. GIFI Sch 100 balance-sheet check
    # =====================================================================
    # Assets $1M, Liabilities $400K, Equity $600K → balance check = 0
    print()
    print("-- GIFI Sch 100 balance sheet --")
    fails += run_case(
        "Sch 100: $1M assets / $400K liab / $600K equity → balance check = 0",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 0, "total_expenses": 0},
             "T2_SCHEDULE_100": {
                 "cash": 200000, "accounts_receivable": 100000, "inventory": 200000,
                 "fixed_assets_gross": 600000, "accumulated_depreciation": 100000,
                 "accounts_payable": 100000, "current_taxes_payable": 50000,
                 "long_term_debt": 250000,
                 "common_shares": 100000, "retained_earnings": 500000,
             },
         }},
        {
            "T2_SCHEDULE_100.total_current_assets": 500000,
            "T2_SCHEDULE_100.fixed_assets_net": 500000,
            "T2_SCHEDULE_100.total_long_term_assets": 500000,
            "T2_SCHEDULE_100.total_assets": 1000000,
            "T2_SCHEDULE_100.total_current_liabilities": 150000,
            "T2_SCHEDULE_100.total_long_term_liabilities": 250000,
            "T2_SCHEDULE_100.total_liabilities": 400000,
            "T2_SCHEDULE_100.total_equity": 600000,
            "T2_SCHEDULE_100.balance_check": 0,
        }
    )

    print()
    print(f"=== Corporate Pass 4: {fails} line(s) failed ===")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
