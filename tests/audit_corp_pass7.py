"""Corporate audit Pass 7 — Sch 19/25/28/32/35/73/74 + new CCA classes + film credits + QC R&D wage + NU/NT.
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
    for c in ["1", "8", "10", "12", "14_1", "39", "50", "52", "53", "54", "55"]:
        f.setdefault(f"class_{c}_closed", False)
    f.update(extra)
    return f


def main():
    print("=" * 78)
    print("Corporate Pass 7 — niche schedules, more CCA, film, QC R&D wage, NU/NT")
    print("=" * 78)
    fails = 0

    # =====================================================================
    # New CCA classes 39, 52, 54, 55
    # =====================================================================
    print()
    print("-- New CCA classes --")
    fails += run_case(
        "Class 39 (broadcasting 25%): open 0, add $40K",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":100000,"total_expenses":0},
                    "T2_SCHEDULE_8":{"additions_class_39":40000}}},
        {"T2_SCHEDULE_8.cca_class_39": (40000 * 1.5) * 0.25,  # $15K
         "T2_SCHEDULE_8.uccc_class_39_close": 40000 - 15000}
    )

    fails += run_case(
        "Class 52 (computer software intangibles 100% no AccII): open 0, add $30K",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":100000,"total_expenses":0},
                    "T2_SCHEDULE_8":{"additions_class_52":30000}}},
        {"T2_SCHEDULE_8.cca_class_52": 30000,
         "T2_SCHEDULE_8.uccc_class_52_close": 0}
    )

    fails += run_case(
        "Class 55 (zero-emission cars 40%): open 0, add $50K",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":100000,"total_expenses":0},
                    "T2_SCHEDULE_8":{"additions_class_55":50000}}},
        {"T2_SCHEDULE_8.cca_class_55": (50000 * 1.5) * 0.40,  # $30K
         "T2_SCHEDULE_8.uccc_class_55_close": 50000 - 30000}
    )

    # Class 54: zero-emission passenger with $61K cap and 100% bonus
    # Add $80K (1 vehicle), bonus eligible $61K
    # CCA = $61K bonus + (0 + ($80K - $61K) × 1.5) × 30% = $61K + $8,550 = $69,550
    # Closing = $80K - $69,550 = $10,450
    fails += run_case(
        "Class 54 (zero-emission passenger): add $80K, $61K bonus eligible",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", class_54_eligible_bonus=61000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":100000,"total_expenses":0},
                    "T2_SCHEDULE_8":{"additions_class_54":80000,
                                      "dispositions_class_54_proceeds":0}}},
        {
            "T2_SCHEDULE_8.additions_class_54_bonus_eligible": 61000,
            "T2_SCHEDULE_8.cca_class_54": 61000 + 19000 * 1.5 * 0.30,  # $61K + $8,550 = $69,550
            "T2_SCHEDULE_8.uccc_class_54_close": 80000 - (61000 + 19000 * 1.5 * 0.30),
        }
    )

    # =====================================================================
    # Sch 19 — Non-resident shareholder info
    # =====================================================================
    print()
    print("-- Sch 19 Non-resident shareholders --")
    fails += run_case(
        "Sch 19: 35% non-resident ownership → specified_non_resident flag = 1",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", non_resident_shareholders_count=2,
                              non_resident_ownership_pct=0.35),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"T2_SCHEDULE_19.specified_non_resident_flag": 1}
    )
    fails += run_case(
        "Sch 19: 10% non-resident → flag = 0",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", non_resident_shareholders_count=1,
                              non_resident_ownership_pct=0.10),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"T2_SCHEDULE_19.specified_non_resident_flag": 0}
    )

    # =====================================================================
    # Sch 25 — Foreign affiliate inventory (FAPI)
    # =====================================================================
    print()
    print("-- Sch 25 Foreign affiliate FAPI --")
    fails += run_case(
        "FAPI inclusion $50K from CFA",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", foreign_affiliates_count=2, controlled_foreign_affiliates_count=1,
                              fapi_inclusion_amount=50000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0},
                    "T2_SCHEDULE_25":{"total_acb_fa_shares":1000000}}},
        {
            "T2_SCHEDULE_25.fa_count": 2,
            "T2_SCHEDULE_25.controlled_fa_count": 1,
            "T2_SCHEDULE_25.fapi_inclusion": 50000,
        }
    )

    # =====================================================================
    # Sch 28 — Election not to be CCPC
    # =====================================================================
    print()
    print("-- Sch 28 Election not to be CCPC --")
    fails += run_case(
        "CCPC elects not to be CCPC under s.89(11): SBD lost",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", election_not_ccpc_s89_11=True),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {
            "T2_SCHEDULE_28.election_made": 1,
            "T2_SCHEDULE_28.lost_sbd_amount": 200000 * 0.19,
        }
    )

    # =====================================================================
    # Sch 32 — SR&ED detail with PMD
    # =====================================================================
    print()
    print("-- Sch 32 SR&ED detail --")
    # Salary $100K, materials $20K, third-party $10K, lease $5K
    # PMD labour gross-up = 100K × 0.65 = $65K
    # Total qualifying = 100K + 20K + 10K + 5K + 65K = $200K
    fails += run_case(
        "Sch 32: $100K salary + 20K materials + 10K 3rd party + 5K lease → PMD $65K, total $200K",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "manual": {
             "T2_SCHEDULE_125":{"total_revenue":300000,"total_expenses":0},
             "T2_SCHEDULE_32": {
                 "salary_sr_ed": 100000, "materials_sr_ed": 20000,
                 "third_party_payments": 10000, "lease_costs": 5000,
             },
         }},
        {
            "T2_SCHEDULE_32.pmd_labour_gross_up": 65000,
            "T2_SCHEDULE_32.total_qualifying_expenditures": 200000,
        }
    )

    # =====================================================================
    # Sch 35 — FI taxable capital detail
    # =====================================================================
    print()
    print("-- Sch 35 FI taxable capital --")
    # LT debt $5B + capital stock $2B + RE $1B + contrib surplus $0 + reserves $0
    # Investment allowance $1B → taxable capital = $7B
    fails += run_case(
        "Sch 35: $5B LT debt + $2B stock + $1B RE - $1B inv allow = $7B taxable cap",
        {"year": 2025, "province": "ON", "filing": base_filing("ON"),
         "manual": {
             "T2_SCHEDULE_125":{"total_revenue":1000000,"total_expenses":0},
             "T2_SCHEDULE_35": {
                 "long_term_debt": 5000000000, "capital_stock": 2000000000,
                 "retained_earnings": 1000000000, "contributed_surplus": 0,
                 "reserves_for_capital": 0, "investment_allowance": 1000000000,
             },
         }},
        {"T2_SCHEDULE_35.taxable_capital_employed_canada": 7000000000}
    )

    # =====================================================================
    # Sch 73 — Life insurance
    # =====================================================================
    print()
    print("-- Sch 73 Life insurance --")
    fails += run_case(
        "Life insurer: premiums $200M + investment $50M - claim $100M - dividends $10M = $140M",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", is_life_insurer=True, corporation_type="OTHER",
                              foreign_business_income_amount=200000000),
         "manual": {
             "T2_SCHEDULE_125":{"total_revenue":200000000,"total_expenses":0},
             "T2_SCHEDULE_73": {
                 "policyholder_premiums": 200000000,
                 "investment_income_general": 50000000,
                 "claim_reserves": 100000000, "policy_dividends": 10000000,
             },
         }},
        {"T2_SCHEDULE_73.life_insurer_taxable_income": 140000000}
    )

    # =====================================================================
    # Sch 74 — Foreign branch
    # =====================================================================
    print()
    print("-- Sch 74 Foreign branch --")
    # Non-resident corp, branch revenue $1M - expenses $700K = $300K branch NI
    # Repatriated $200K, treaty rate 5% → branch tax $10K
    fails += run_case(
        "Non-resident corp branch: net $300K, repatriate $200K @ 5% treaty = $10K branch tax",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", is_non_resident_corp=True, branch_tax_rate_treaty=0.05,
                              corporation_type="NON_RESIDENT"),
         "manual": {
             "T2_SCHEDULE_125":{"total_revenue":1000000,"total_expenses":700000},
             "T2_SCHEDULE_74": {
                 "branch_revenue": 1000000, "branch_expenses": 700000,
                 "branch_repatriation_to_parent": 200000,
             },
         }},
        {
            "T2_SCHEDULE_74.branch_net_income": 300000,
            "T2_SCHEDULE_74.branch_tax_payable": 10000,
            "T2.728": 10000,
        }
    )

    # =====================================================================
    # ON film credits
    # =====================================================================
    print()
    print("-- ON Film/Digital Media credits --")
    fails += run_case(
        "ON OFTTC: $500K labour × 35% = $175K",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", on_ofttc_labour=500000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":1000000,"total_expenses":0}}},
        {"ON_FILM_CREDITS.ofttc_credit": 175000}
    )
    fails += run_case(
        "ON OPSTC: $1M production costs × 21.5% = $215K",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", on_opstc_eligible_costs=1000000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":1000000,"total_expenses":0}}},
        {"ON_FILM_CREDITS.opstc_credit": 215000}
    )
    fails += run_case(
        "ON OCASE: $200K × 18% = $36K",
        {"year": 2025, "province": "ON",
         "filing": base_filing("ON", on_ocase_labour=200000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":1000000,"total_expenses":0}}},
        {"ON_FILM_CREDITS.ocase_credit": 36000}
    )

    # =====================================================================
    # BC film credits
    # =====================================================================
    print()
    print("-- BC Film/Digital Media credits --")
    fails += run_case(
        "BC PSTC: $500K labour × 28% = $140K",
        {"year": 2025, "province": "BC",
         "filing": base_filing("BC", bc_pstc_labour=500000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":1000000,"total_expenses":0}}},
        {"BC_FILM_CREDITS.pstc_credit": 140000}
    )

    # =====================================================================
    # QC R&D wage credit (CO-1029.7)
    # =====================================================================
    print()
    print("-- QC R&D wage credit (CO-1029.7) --")
    fails += run_case(
        "QC CCPC SME R&D wage $200K × 30% = $60K",
        {"year": 2025, "province": "QC",
         "filing": base_filing("QC", qc_ccpc_sme=True),
         "manual": {
             "T2_SCHEDULE_125":{"total_revenue":500000,"total_expenses":0},
             "CO_1029_7": {"rd_wages_qualifying": 200000},
         }},
        {"CO_1029_7.rd_wage_credit": 60000}
    )

    # =====================================================================
    # NU/NT corp credits
    # =====================================================================
    print()
    print("-- NU/NT Risk Capital ITC --")
    fails += run_case(
        "NU Risk Capital $100K × 15% = $15K",
        {"year": 2025, "province": "NU",
         "filing": base_filing("NU", nu_risk_capital_investment=100000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"NU_CORP_CREDITS.nu_rcitc_credit": 15000}
    )
    fails += run_case(
        "NT Risk Capital $80K × 15% = $12K",
        {"year": 2025, "province": "NT",
         "filing": base_filing("NT", nt_risk_capital_investment=80000),
         "manual": {"T2_SCHEDULE_125":{"total_revenue":200000,"total_expenses":0}}},
        {"NT_CORP_CREDITS.nt_rcitc_credit": 12000}
    )

    print()
    print(f"=== Corporate Pass 7: {fails} line(s) failed ===")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
