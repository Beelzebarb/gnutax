"""Corporate audit Pass 5 — CO-17 + AT1 + niche schedules.

Targets:
  CO-17:
    1. Annexe C — QC CCA Class 8 multi-year
    2. Annexe E — Multi-PE allocation to QC
    3. Annexe T — Tax holiday for new corp
    4. CO-737.SI — Foreign researcher exemption phase-down
    5. CO-1029.8.36.SM — QC SR&ED CCPC SME (30%) vs large (14%)
    6. CO-771 — QC SBD with hours threshold

  AT1:
    7. Sch 1 — AB SBD with associated allocation
    8. Sch 2 — Multi-PE AB allocation
    9. Sch 3 — AB CCA Class 8
   10. Sch 5 — Royalty credit
   11. Sch 13 — AB FTC with cap
   12. Sch 17 — AB AAII reduction
   13. Sch 21 — AB IEG (Innovation Employment Grant)

  Niche T2:
   14. Sch 11 — Imputed interest on shareholder loan
   15. Sch 13 — Capital gain reserve continuity
   16. Sch 17 — Credit union patronage dividend
   17. Sch 38 — Part VI tax (FI capital > $1B)
   18. Sch 42 — ITC + FTC excess CF aggregation
   19. Sch 88 — Internet business disclosure (info)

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
    print("Corporate Pass 5 — CO-17 + AT1 + niche schedules")
    print("=" * 78)
    fails = 0

    # =====================================================================
    # CO-17 ANNEXE C — QC CCA continuity
    # =====================================================================
    print()
    print("-- CO-17 Annexe C (QC CCA) --")
    fails += run_case(
        "QC Class 8: open 0, add $80K → CCA $24K (1.5x AccII × 20%), close $56K",
        {"year": 2025, "province": "QC",
         "filing": base_filing("QC"),
         "state_in": {"qc_corp_class_8_ucc": 0},
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "CO17_ANNEXE_C": {"qc_additions_class_8": 80000, "qc_dispositions_class_8": 0},
         }},
        {
            "CO17_ANNEXE_C.qc_cca_class_8": 24000,         # (0+80*1.5)*0.20 = 24
            "CO17_ANNEXE_C.qc_uccc_class_8_close": 56000,  # 80 - 24
        },
        also_check_state={"qc_corp_class_8_ucc": 56000}
    )

    # =====================================================================
    # CO-17 ANNEXE E — Multi-PE allocation to QC
    # =====================================================================
    # 60% revenue / 40% wages at QC PE → ratio = (0.6 + 0.4) / 2 = 0.5
    print()
    print("-- CO-17 Annexe E (multi-PE allocation) --")
    fails += run_case(
        "QC corp $400K TI, 60% rev/40% wages at QC PE → ratio 0.5",
        {"year": 2025, "province": "QC",
         "filing": base_filing("QC", qc_single_pe=False),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 400000, "total_expenses": 0},
             "CO17_ANNEXE_E": {
                 "qc_revenue_total": 1000000, "qc_wages_total": 500000,
                 "qc_revenue_at_qc_pe": 600000, "qc_wages_at_qc_pe": 200000,
             },
         }},
        {
            "CO17_ANNEXE_E.qc_allocation_ratio": 0.5,
            "CO17_ANNEXE_E.qc_taxable_income_allocated": 200000,  # 400K × 0.5
        }
    )

    # =====================================================================
    # CO-737.SI — Foreign researcher phase-down
    # =====================================================================
    # $80K salary, year 3 → 75% exemption = $60K
    print()
    print("-- CO-737.SI (foreign researcher) --")
    fails += run_case(
        "Foreign researcher Y3 salary $80K → 75% × $80K = $60K deduction",
        {"year": 2025, "province": "QC",
         "filing": base_filing("QC", qc_foreign_researcher_year=3),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "CO_737_SI": {"salary_to_qualifying_researcher": 80000},
         }},
        {
            "CO_737_SI.exemption_pct": 0.75,
            "CO_737_SI.deduction": 60000,
        }
    )

    # =====================================================================
    # CO-1029.8.36.SM — QC SR&ED CCPC SME at 30%
    # =====================================================================
    print()
    print("-- CO-1029.8.36.SM (QC SR&ED) --")
    fails += run_case(
        "QC SR&ED CCPC SME: $50K expenditures × 30% = $15K credit",
        {"year": 2025, "province": "QC",
         "filing": base_filing("QC", qc_ccpc_sme=True),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "CO_1029_8_36_SM": {"sr_ed_qualifying_expenditures": 50000},
         }},
        {
            "CO_1029_8_36_SM.sr_ed_rate": 0.30,
            "CO_1029_8_36_SM.sr_ed_credit": 15000,
            "CO17.qc_credit_research_dev": 15000,
        }
    )

    fails += run_case(
        "QC SR&ED large corp: $50K × 14% = $7K credit",
        {"year": 2025, "province": "QC",
         "filing": base_filing("QC", qc_ccpc_sme=False),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "CO_1029_8_36_SM": {"sr_ed_qualifying_expenditures": 50000},
         }},
        {"CO_1029_8_36_SM.sr_ed_credit": 7000}
    )

    # =====================================================================
    # CO-771 — QC SBD with hours threshold
    # =====================================================================
    print()
    print("-- CO-771 (QC SBD hours threshold) --")
    fails += run_case(
        "QC corp 6000 hours → eligible for SBD 3.25% × $200K = $6,500",
        {"year": 2025, "province": "QC",
         "filing": base_filing("QC", qc_qualifying_hours=6000),
         "manual": {"T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0}}},
        {
            "CO_771.sbd_rate_eff": 0.0325,
            "CO_771.sbd_amount": 6500,
        }
    )

    fails += run_case(
        "QC corp 5000 hours → NOT eligible (under 5500) → SBD 0%",
        {"year": 2025, "province": "QC",
         "filing": base_filing("QC", qc_qualifying_hours=5000),
         "manual": {"T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0}}},
        {"CO_771.sbd_rate_eff": 0, "CO_771.sbd_amount": 0}
    )

    # =====================================================================
    # AT1 Sch 1 — AB SBD with associated allocation
    # =====================================================================
    print()
    print("-- AT1 Sch 1 (AB SBD with associated allocation) --")
    fails += run_case(
        "AB CCPC $400K ABI, 50% allocation → SBD on $250K × 2% = $5K",
        {"year": 2025, "province": "AB",
         "filing": base_filing("AB", has_associated_corps=True, ab_sbd_allocation_pct=0.5),
         "manual": {"T2_SCHEDULE_125": {"total_revenue": 400000, "total_expenses": 0}}},
        {
            "AT1_SCHEDULE_1.ab_business_limit": 250000,
            "AT1_SCHEDULE_1.ab_sbd_amount": 5000,  # min(400K, 250K) × 2%
        }
    )

    # =====================================================================
    # AT1 Sch 2 — Multi-PE AB allocation
    # =====================================================================
    print()
    print("-- AT1 Sch 2 (multi-PE AB) --")
    fails += run_case(
        "AB corp $300K, 70% rev / 50% wages at AB PE → ratio 0.6",
        {"year": 2025, "province": "AB",
         "filing": base_filing("AB", ab_single_pe=False),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 300000, "total_expenses": 0},
             "AT1_SCHEDULE_2": {
                 "ab_revenue_total": 1000000, "ab_wages_total": 400000,
                 "ab_revenue_at_ab_pe": 700000, "ab_wages_at_ab_pe": 200000,
             },
         }},
        {
            "AT1_SCHEDULE_2.ab_allocation_ratio": 0.6,
            "AT1_SCHEDULE_2.ab_taxable_income_allocated": 180000,  # 300K × 0.6
        }
    )

    # =====================================================================
    # AT1 Sch 5 — Royalty credit
    # =====================================================================
    print()
    print("-- AT1 Sch 5 (royalty credit) --")
    fails += run_case(
        "AB royalty $100K × 10% rate = $10K credit",
        {"year": 2025, "province": "AB",
         "filing": base_filing("AB", ab_royalty_credit_rate=0.10),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "AT1_SCHEDULE_5": {"qualifying_royalties": 100000},
         }},
        {"AT1_SCHEDULE_5.royalty_credit": 10000,
         "AT1.ab_royalty_credit": 10000}
    )

    # =====================================================================
    # AT1 Sch 21 — Innovation Employment Grant
    # =====================================================================
    # Current SR&ED $1M, 3-yr base avg $400K
    # Base amount: min($1M, $4M) × 8% = $80K
    # Incremental: ($1M - $400K) × 12% = $72K
    # IEG = $80K + $72K = $152K
    print()
    print("-- AT1 Sch 21 (Innovation Employment Grant) --")
    fails += run_case(
        "AB IEG: current $1M, base avg $400K → $80K + $72K = $152K",
        {"year": 2025, "province": "AB",
         "filing": base_filing("AB"),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "AT1_SCHEDULE_21": {"current_sr_ed": 1000000, "average_base_period": 400000},
         }},
        {
            "AT1_SCHEDULE_21.base_amount": 80000,
            "AT1_SCHEDULE_21.incremental_amount": 72000,
            "AT1_SCHEDULE_21.ieg_credit": 152000,
            "AT1.ab_ieg_credit": 152000,
        }
    )

    # =====================================================================
    # T2 Sch 11 — Imputed interest on shareholder loan
    # =====================================================================
    print()
    print("-- T2 Sch 11 (shareholder loans) --")
    # $100K loan at 0% rate, prescribed rate 5%
    # Imputed interest = 100K × 0.05 = $5K
    fails += run_case(
        "$100K shareholder loan at 0%, prescribed 5% → $5K imputed interest",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", imputed_interest_rate=0.05),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "T2_SCHEDULE_11": {"loans_to_shareholders": 100000, "loans_to_officers": 0},
         }},
        {"T2_SCHEDULE_11.interest_imputed_low_rate": 5000}
    )

    # =====================================================================
    # T2 Sch 13 — Capital gain reserve continuity
    # =====================================================================
    print()
    print("-- T2 Sch 13 (capital gain reserve) --")
    # Y1: $100K reserve added, $0 used → close $100K
    fails += run_case(
        "Sch 13: $100K cap gain reserve added → close $100K",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON"),
         "state_in": {"corp_capital_gain_reserve": 0},
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "T2_SCHEDULE_13": {"capital_gain_reserve_addition": 100000,
                                "capital_gain_reserve_used": 0},
         }},
        {"T2_SCHEDULE_13.capital_gain_reserve_close": 100000},
        also_check_state={"corp_capital_gain_reserve": 100000}
    )

    # =====================================================================
    # T2 Sch 17 — Credit union patronage dividend
    # =====================================================================
    print()
    print("-- T2 Sch 17 (credit union) --")
    fails += run_case(
        "Credit union pays $50K patronage dividends → $50K deduction",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", is_credit_union=True),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 500000, "total_expenses": 0},
             "T2_SCHEDULE_17": {"patronage_dividends_paid": 50000},
         }},
        {"T2_SCHEDULE_17.credit_union_deduction": 50000}
    )

    fails += run_case(
        "Non-credit-union: patronage deduction = 0",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", is_credit_union=False),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 500000, "total_expenses": 0},
             "T2_SCHEDULE_17": {"patronage_dividends_paid": 50000},
         }},
        {"T2_SCHEDULE_17.credit_union_deduction": 0}
    )

    # =====================================================================
    # T2 Sch 38 — Part VI tax on capital
    # =====================================================================
    # FI with $5B capital → ($5B - $1B) × 1.25% = $50M
    print()
    print("-- T2 Sch 38 (Part VI capital tax) --")
    fails += run_case(
        "FI with $5B taxable capital → 1.25% × $4B excess = $50M",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", is_financial_institution=True,
                              corporation_type="OTHER", foreign_business_income_amount=200000),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "T2_SCHEDULE_38": {"taxable_capital_employed_canada": 5000000000},
         }},
        {"T2_SCHEDULE_38.part_vi_tax": 50000000}
    )

    fails += run_case(
        "Non-FI: Part VI tax = 0",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", is_financial_institution=False),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 200000, "total_expenses": 0},
             "T2_SCHEDULE_38": {"taxable_capital_employed_canada": 5000000000},
         }},
        {"T2_SCHEDULE_38.part_vi_tax": 0}
    )

    # =====================================================================
    # T2 Sch 42 — ITC + FTC excess aggregation (info-only check)
    # =====================================================================
    print()
    print("-- T2 Sch 42 (ITC + FTC excess CF) --")
    # Run the ITC SR&ED case from Pass 3 and verify Sch 42 shows the CF
    fails += run_case(
        "Sch 42: $40K SR&ED → $14K earned, $10K used, $4K CF",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", itc_sr_ed_eligible_corp=True),
         "manual": {
             "T2_SCHEDULE_125": {"total_revenue": 20000, "total_expenses": 0},
             "T2_SCHEDULE_31": {"qualifying_expenditures": 40000},
         }},
        {
            "T2_SCHEDULE_42.itc_used_this_year": 10000,
            "T2_SCHEDULE_42.itc_cf_close": 4000,
        }
    )

    print()
    print(f"=== Corporate Pass 5: {fails} line(s) failed ===")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
