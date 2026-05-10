"""Corporate audit Pass 6 — Sch 8 expanded CCA + provincial credits + thin cap + EIFEL + special corps.

Targets:
  Sch 8 expanded:
    1. Class 1 buildings (4%, AccII)
    2. Class 10 vehicles (30%, AccII)
    3. Class 12 small tools (100%, no AccII)
    4. Class 14.1 ECE post-2017 (5%)
    5. Class 50 computer hardware (55%)
    6. Recapture: dispose at proceeds > UCC
    7. Terminal loss: class closed with UCC remaining

  Provincial credits:
    8. ON M&P credit (5%)
    9. ON Innovation TC (3.5% refundable)
   10. ON ROITC (10% capped at $45K)
   11. ON Co-op Education TC
   12. BC SR&ED 10% (CCPC refundable / non-CCPC nonref)
   13. BC Mining Exploration 20%
   14. MB R&D 15%, SK R&D 10%, etc.

  Sch 43 Thin Capitalization
   15. Excess debt → denied interest

  Sch 130 EIFEL
   16. Tax EBITDA + denied IFE

  Sch 12 Resource
   17. CCEE 100%, CDE 30%, COGPE 10%

  Sch 71 Substantive CCPC
   18. Investment income → 10⅔% additional tax

  Special corps
   19. s.130 investment corp 16⅔%
   20. s.135 cooperative deduction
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
    # Per-class closed flags default to False for all 7 classes
    for c in ["1", "8", "10", "12", "14_1", "50", "53"]:
        f.setdefault(f"class_{c}_closed", False)
    f.update(extra)
    return f


def main():
    print("=" * 78)
    print("Corporate Pass 6 — expanded CCA + provincial credits + thin cap + EIFEL")
    print("=" * 78)
    fails = 0

    # =====================================================================
    # 1-5. CCA per class
    # =====================================================================
    print()
    print("-- Sch 8 expanded: each CCA class --")
    # Class 1 (4%, AccII): open 0, add $200K → CCA = (0+200K*1.5)*0.04 = $12K
    fails += run_case(
        "Class 1 (buildings 4%): open 0, add $200K",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "state_in": {},
         "manual": {"T2_SCHEDULE_125":{"total_revenue":300000,"total_expenses":0},
                    "T2_SCHEDULE_8":{"additions_class_1":200000}}},
        {"T2_SCHEDULE_8.cca_class_1": 12000,
         "T2_SCHEDULE_8.uccc_class_1_close": 188000}
    )
    # Class 10 (30%, AccII): open 0, add $30K → (0+30*1.5)*.30 = $13.5K
    fails += run_case(
        "Class 10 (vehicles 30%): open 0, add $30K",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "state_in": {},
         "manual": {"T2_SCHEDULE_125":{"total_revenue":100000,"total_expenses":0},
                    "T2_SCHEDULE_8":{"additions_class_10":30000}}},
        {"T2_SCHEDULE_8.cca_class_10": 13500,
         "T2_SCHEDULE_8.uccc_class_10_close": 16500}
    )
    # Class 12 (100%, no AccII): open 0, add $5K → 100% deduction
    fails += run_case(
        "Class 12 (small tools 100%): open 0, add $5K",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "state_in": {},
         "manual": {"T2_SCHEDULE_125":{"total_revenue":50000,"total_expenses":0},
                    "T2_SCHEDULE_8":{"additions_class_12":5000}}},
        {"T2_SCHEDULE_8.cca_class_12": 5000,
         "T2_SCHEDULE_8.uccc_class_12_close": 0}
    )
    # Class 14.1 (5%, AccII): open 0, add $100K → (0+100K*1.5)*.05 = $7.5K
    fails += run_case(
        "Class 14.1 (ECE 5%): open 0, add $100K",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "state_in": {},
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0},
                    "T2_SCHEDULE_8":{"additions_class_14_1":100000}}},
        {"T2_SCHEDULE_8.cca_class_14_1": 7500,
         "T2_SCHEDULE_8.uccc_class_14_1_close": 92500}
    )
    # Class 50 (55%, AccII): open 0, add $20K → (0+20K*1.5)*.55 = $16.5K
    fails += run_case(
        "Class 50 (computer 55%): open 0, add $20K",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "state_in": {},
         "manual": {"T2_SCHEDULE_125":{"total_revenue":50000,"total_expenses":0},
                    "T2_SCHEDULE_8":{"additions_class_50":20000}}},
        {"T2_SCHEDULE_8.cca_class_50": 16500,
         "T2_SCHEDULE_8.uccc_class_50_close": 3500}
    )

    # =====================================================================
    # 6. Recapture: open $50K UCC, dispose for $80K (proceeds > UCC)
    # Pre-CCA UCC = 50K - 80K = -$30K → recapture = $30K, no CCA
    # Class 8 with recapture
    # =====================================================================
    print()
    print("-- CCA recapture --")
    fails += run_case(
        "Class 8: $50K UCC, dispose $80K → $30K recapture",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "state_in": {"corp_class_8_ucc": 50000},
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0},
                    "T2_SCHEDULE_8":{"additions_class_8":0,"dispositions_class_8_proceeds":80000}}},
        {
            "T2_SCHEDULE_8.uccc_class_8_pre_cca": -30000,
            "T2_SCHEDULE_8.recapture_class_8": 30000,
            "T2_SCHEDULE_8.cca_class_8": 0,
            "T2_SCHEDULE_8.uccc_class_8_close": 0,
            "T2_SCHEDULE_8.total_recapture": 30000,
        }
    )

    # =====================================================================
    # 7. Terminal loss: class 8 with $20K UCC, last asset disposed for $5K → $15K terminal
    # =====================================================================
    print()
    print("-- CCA terminal loss --")
    fails += run_case(
        "Class 8: $20K UCC, last asset disposed $5K, class closed → $15K terminal loss",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", class_8_closed=True),
         "state_in": {"corp_class_8_ucc": 20000},
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0},
                    "T2_SCHEDULE_8":{"additions_class_8":0,"dispositions_class_8_proceeds":5000}}},
        {
            "T2_SCHEDULE_8.uccc_class_8_pre_cca": 15000,
            "T2_SCHEDULE_8.terminal_loss_class_8": 15000,
            "T2_SCHEDULE_8.cca_class_8": 0,
            "T2_SCHEDULE_8.uccc_class_8_close": 0,
            "T2_SCHEDULE_8.total_terminal_loss": 15000,
        }
    )

    # =====================================================================
    # 8-11. ON corporate credits
    # =====================================================================
    print()
    print("-- ON corporate credits --")
    # ON M&P credit = 5% × M&P income. M&P income from Sch 27.
    # Sch 27 ratio = 1.0 if all M&P. M&P income = T2.555 × ratio.
    # Non-CCPC, $300K full-rate → M&P income = $300K × 1.0 = $300K
    # ON M&P credit = $300K × 5% = $15,000
    fails += run_case(
        "ON M&P 5% on $300K M&P income",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", corporation_type="PUBLIC", foreign_business_income_amount=300000),
         "manual": {
             "T2_SCHEDULE_125":{"total_revenue":300000,"total_expenses":0},
             "T2_SCHEDULE_27":{"mp_labour_cost":100,"mp_capital_cost":100,
                                "total_labour_cost":100,"total_capital_cost":100},
         }},
        {
            "T2_SCHEDULE_27.mp_profits_ratio": 1.0,
            "T2_SCHEDULE_27.mp_profits": 300000,
            "ON_CORP_CREDITS.on_mp_credit": 15000,
        }
    )

    # ON Innovation TC: 3.5% on $1M expenditures = $35K
    fails += run_case(
        "ON Innovation TC: $1M expenditures × 3.5% = $35K",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", on_innovation_tc_expenditures=1000000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"ON_CORP_CREDITS.on_innovation_credit": 35000}
    )

    # ON ROITC: 10% × $300K capped at $45K
    fails += run_case(
        "ON ROITC: $300K × 10% = $30K (under $45K cap)",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", on_roitc_capital_amount=300000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"ON_CORP_CREDITS.on_roitc_credit": 30000}
    )

    fails += run_case(
        "ON ROITC: $500K × 10% = $50K → capped at $45K",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", on_roitc_capital_amount=500000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"ON_CORP_CREDITS.on_roitc_credit": 45000}
    )

    # =====================================================================
    # 12-13. BC SR&ED + Mining
    # =====================================================================
    print()
    print("-- BC corporate credits --")
    fails += run_case(
        "BC SR&ED CCPC: $100K expend × 10% refundable = $10K",
        {"year": 2025, "province": "BC",
         "filing": base_filing("BC", bc_sr_ed_expenditures=100000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {
            "BC_CORP_CREDITS.bc_sr_ed_credit_refundable": 10000,
            "BC_CORP_CREDITS.bc_sr_ed_credit_nonref": 0,
        }
    )
    fails += run_case(
        "BC SR&ED non-CCPC: $100K × 10% non-refundable",
        {"year": 2025, "province": "BC",
         "filing": base_filing("BC", corporation_type="PUBLIC", bc_sr_ed_expenditures=100000,
                              foreign_business_income_amount=200000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {
            "BC_CORP_CREDITS.bc_sr_ed_credit_refundable": 0,
            "BC_CORP_CREDITS.bc_sr_ed_credit_nonref": 10000,
        }
    )

    fails += run_case(
        "BC Mining Exploration: $50K × 20% = $10K refundable",
        {"year": 2025, "province": "BC",
         "filing": base_filing("BC", bc_mining_exploration_expenditures=50000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"BC_CORP_CREDITS.bc_mining_exploration": 10000}
    )

    # =====================================================================
    # 14. MB / SK R&D
    # =====================================================================
    print()
    print("-- Other provincial R&D credits --")
    fails += run_case(
        "MB R&D 15%: $40K × 15% = $6K",
        {"year": 2025, "province": "MB",
         "filing": base_filing("MB", mb_rd_expenditures=40000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"MB_CORP_CREDITS.mb_rd_credit": 6000}
    )
    fails += run_case(
        "SK R&D 10%: $40K × 10% = $4K",
        {"year": 2025, "province": "SK",
         "filing": base_filing("SK", sk_rd_expenditures=40000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"SK_CORP_CREDITS.sk_rd_credit": 4000}
    )

    # =====================================================================
    # 15. Sch 43 Thin Capitalization
    # =====================================================================
    print()
    print("-- Sch 43 Thin Capitalization --")
    # Equity $100K. Debt to non-residents $300K. Permitted debt = $150K.
    # Excess = $150K. Ratio = $150K / $300K = 0.5
    # Interest paid $20K → denied = $20K × 0.5 = $10K
    fails += run_case(
        "Equity $100K, NR debt $300K, interest $20K → $10K denied",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "manual": {
             "T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0},
             "T2_SCHEDULE_43":{
                 "specified_non_resident_debt_avg": 300000,
                 "equity_avg": 100000,
                 "interest_paid_to_non_residents": 20000,
             }
         }},
        {
            "T2_SCHEDULE_43.permitted_debt": 150000,
            "T2_SCHEDULE_43.excess_debt": 150000,
            "T2_SCHEDULE_43.denied_interest_ratio": 0.5,
            "T2_SCHEDULE_43.denied_interest": 10000,
        }
    )

    # =====================================================================
    # 16. Sch 130 EIFEL
    # =====================================================================
    print()
    print("-- Sch 130 EIFEL --")
    # T2.360 = $500K, IFE = $300K, IFR = $50K
    # Tax EBITDA = $500K + $300K - $50K + $0 CCA = $750K
    # Permitted IFE = $750K × 30% + $50K IFR = $225K + $50K = $275K
    # Denied = $300K - $275K = $25K
    fails += run_case(
        "EIFEL: TI $500K, IFE $300K, IFR $50K → denied $25K",
        {"year": 2025, "province": "ON", "filing": base_filing("ON",
                                                                foreign_business_income_amount=500000),
         "manual": {
             "T2_SCHEDULE_125":{"total_revenue":500000,"total_expenses":0},
             "T2_SCHEDULE_130":{
                 "interest_financing_expense": 300000,
                 "interest_financing_revenue": 50000,
             }
         }},
        {
            "T2_SCHEDULE_130.tax_ebitda": 750000,
            "T2_SCHEDULE_130.permitted_ife": 275000,
            "T2_SCHEDULE_130.denied_ife": 25000,
        }
    )

    # =====================================================================
    # 17. Sch 12 Resource
    # =====================================================================
    print()
    print("-- Sch 12 Resource (CCEE/CDE/COGPE) --")
    # CCEE open 0, add $100K → 100% deduction = $100K
    # CDE open 0, add $50K → (0 + 50K × 1.5) × 30% = $22.5K
    # COGPE open 0, add $20K → (0 + 20K × 1.5) × 10% = $3K
    fails += run_case(
        "CCEE $100K, CDE $50K, COGPE $20K resource deductions",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "manual": {
             "T2_SCHEDULE_125":{"total_revenue":500000,"total_expenses":0},
             "T2_SCHEDULE_12":{"ccee_additions": 100000, "cde_additions": 50000,
                                "cogpe_additions": 20000},
         }},
        {
            "T2_SCHEDULE_12.ccee_deduction": 100000,
            "T2_SCHEDULE_12.cde_deduction": 22500,
            "T2_SCHEDULE_12.cogpe_deduction": 3000,
            "T2_SCHEDULE_12.total_resource_deduction": 125500,
        }
    )

    # =====================================================================
    # 18. Sch 71 Substantive CCPC
    # =====================================================================
    print()
    print("-- Sch 71 Substantive CCPC --")
    fails += run_case(
        "Substantive CCPC with $30K investment income → 10⅔% × $30K",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", corporation_type="OTHER", substantive_ccpc=True),
         "manual": {
             "T2_SCHEDULE_125":{"total_revenue":300000,"total_expenses":0},
             "T2_SCHEDULE_7":{"aii_interest_income": 30000},
         }},
        {"T2_SCHEDULE_71.additional_tax": 30000 * 0.10667}
    )

    # =====================================================================
    # 19. s.130 Investment Corporation
    # =====================================================================
    print()
    print("-- s.130 Investment Corporation --")
    fails += run_case(
        "Investment corp $200K TI → 16⅔% = $33,333.33",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", is_investment_corp_s130=True,
                              foreign_business_income_amount=200000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"T2_INVESTMENT_CORP.investment_corp_tax": 200000 * 0.16667}
    )

    # =====================================================================
    # 20. s.135 Cooperative
    # =====================================================================
    print()
    print("-- s.135 Cooperative --")
    fails += run_case(
        "Coop with $50K patronage to non-members → $50K deduction",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", is_cooperative_s135=True),
         "manual": {
             "T2_SCHEDULE_125":{"total_revenue":300000,"total_expenses":0},
             "T2_COOP":{"patronage_to_members": 30000, "patronage_to_non_members": 50000},
         }},
        {"T2_COOP.coop_deduction": 50000}
    )

    print()
    print(f"=== Corporate Pass 6: {fails} line(s) failed ===")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
