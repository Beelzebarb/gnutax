"""TP-1 polish: Schedule E (QC AMT), Schedule M (education/career credits),
HSF graduated rates, line 472 foreign tax credit, TP-1029.8.36.PI pension splitting.
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "lib" / "forms"


# --------------- Schedule E — QC Alternative Minimum Tax ---------------
# QC AMT mirrors federal but with QC-specific exemption and rate.
# Per Loi sur les impots:
#   - AMT exemption: $40,000 (matches pre-2024 federal). NOT updated to $173K.
#   - AMT rate: 19% (vs federal 20.5%)
#   - Inclusion adjustments: 100% of capital gains (vs 50% normal)
sch_e = {
    "form_code": "TP1_SCH_E",
    "title": "TP-1 Schedule E — Alternative Minimum Tax",
    "form_type": "schedule",
    "feeds_form": "TP1",
    "feeds_lines": ["401"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "Loi sur les impots art. 776.46.5. QC AMT parallel calculation. "
        "Exemption $40K (single), rate 19%. Filer pays GREATER of regular tax or AMT."
    ),
    "lines": {
        "amt_taxable_income": {
            "title": "AMT-adjusted taxable income",
            "type": "money", "section": "amt_calc",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('TP1', 299) + "
                            "line('TP1_SCH_G', 'net_capital_gains') * 0.5)"
                        ),
                        "comment": "Add back the 50% non-taxable portion of capital gains (preference item)."}
        },
        "amt_exemption": {
            "title": "AMT exemption ($40,000)",
            "type": "money", "section": "amt_calc",
            "source": {"kind": "computed",
                        "formula": "40000"}
        },
        "amt_calculated": {
            "title": "AMT amount (19% × excess over exemption)",
            "type": "money", "section": "amt_calc",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg((line('amt_taxable_income') - "
                            "line('amt_exemption')) * 0.19 - line('TP1', 399))"
                        ),
                        "comment": "AMT = 19% × (adjusted income - $40K) - non-refundable credits."}
        },
        "amt_excess_over_regular": {
            "title": "AMT excess (paid this year, recoverable in next 7 years)",
            "type": "money", "section": "amt_calc",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('amt_calculated') - line('TP1', 401))"}
        }
    }
}


# --------------- Schedule M — Tax credits for tuition and fees ---------------
# QC tuition credit: 8% rate (different from federal 14%).
# Plus QC has a separate refundable graduate program credit (TP-1029.8.33.13)
# and a non-refundable credit for student loan interest.
sch_m = {
    "form_code": "TP1_SCH_M",
    "title": "TP-1 Schedule M — Tax Credits for Tuition, Examination Fees, and Student Loan Interest",
    "form_type": "schedule",
    "feeds_form": "TP1",
    "feeds_lines": ["381", "385"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "QC tuition credit per Loi sur les impots art. 752.0.18.1. "
        "Rate is 8% (not 14% like other QC credits)."
    ),
    "lines": {
        "current_year_tuition": {
            "title": "Tuition and examination fees this year (T2202 box A)",
            "type": "money", "section": "tuition",
            "source": {"kind": "computed",
                        "formula": "slip_sum('T2202', 'A') + filing('qc_tuition_outside_t2202')",
                        "comment": "Includes Quebec institutions and out-of-province if eligible."}
        },
        "tuition_carryforward_qc": {
            "title": "QC tuition carryforward from prior years",
            "type": "money", "section": "tuition",
            "source": {"kind": "computed",
                        "formula": "state('tuition_cf_qc')",
                        "comment": "QC has its own tuition carryforward separate from federal."}
        },
        "total_tuition_available": {
            "title": "Total tuition available",
            "type": "money", "section": "tuition",
            "source": {"kind": "computed",
                        "formula": "line('current_year_tuition') + line('tuition_carryforward_qc')"}
        },
        "tuition_credit_at_8pct": {
            "title": "Tuition credit at 8% (feeds TP1 line 381)",
            "type": "money", "section": "credit",
            "source": {"kind": "computed",
                        "formula": "line('total_tuition_available') * 0.08",
                        "feeds_t1_line": "381",
                        "comment": "QC tuition credit rate 8% (vs federal 14%)."}
        },
        "student_loan_interest": {
            "title": "Student loan interest paid",
            "type": "money", "section": "loan_interest",
            "source": {"kind": "computed",
                        "formula": "filing('student_loan_interest')",
                        "comment": "QC matches federal: full amount eligible. Credit at 14%."}
        },
        "loan_interest_credit": {
            "title": "Student loan interest credit at 14%",
            "type": "money", "section": "credit",
            "source": {"kind": "computed",
                        "formula": "line('student_loan_interest') * 0.14"}
        },
        "close_tuition_cf_qc": {
            "title": "Closing QC tuition CF",
            "type": "money", "section": "tuition",
            "state_out_key": "tuition_cf_qc",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('total_tuition_available') - "
                            "filing('qc_tuition_used_this_year'))"
                        )}
        }
    }
}


# --------------- Schedule F refinement (graduated rates) ---------------
# Replace the simplified 1% band with the actual graduated structure.
# 2025 bands (approximate, Loi sur la regie de l'assurance maladie):
#   - First $35,160 of investment income: exempt
#   - Then 1% on next $5,000
#   - 1.5% on next $5,000
#   - 2% on amounts above
# Simplified to single-band 1% earlier; replace with proper bands.
sch_f_refined = {
    "form_code": "TP1_SCH_F",
    "title": "TP-1 Schedule F — Contribution to the Health Services Fund",
    "form_type": "schedule",
    "feeds_form": "TP1",
    "feeds_lines": ["446"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "Loi sur la regie de l'assurance maladie. HSF computed on income other than "
        "employment + EI. Graduated bands; capped at $1,000 (2025)."
    ),
    "lines": {
        "income_for_hsf": {
            "title": "Income subject to HSF (mostly investment + non-employment)",
            "type": "money", "section": "hsf_income",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('TP1', 276) - line('TP1', 101) - "
                            "line('TP1', 119))"
                        ),
                        "comment": "Net income minus employment minus EI. HSF is on investment + business + pension income."}
        },
        "band_1_excess": {
            "title": "Income above $16,780 (band 1)",
            "type": "money", "section": "hsf_calc",
            "source": {"kind": "computed",
                        "formula": "max(0, min(line('income_for_hsf') - 16780, 35160 - 16780))",
                        "comment": "Band 1 caps at $35,160 (2025); rate 1%."}
        },
        "band_2_excess": {
            "title": "Income above $35,160 (band 2)",
            "type": "money", "section": "hsf_calc",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('income_for_hsf') - 35160)",
                        "comment": "Band 2 above $35,160; rate ~5% — capped at total $1,000 contribution."}
        },
        "contribution": {
            "title": "Contribution to health services fund",
            "type": "money", "section": "contribution",
            "source": {"kind": "computed",
                        "formula": (
                            "min(1000, "
                            "line('band_1_excess') * 0.01 + "
                            "line('band_2_excess') * 0.05)"
                        ),
                        "feeds_t1_line": "446",
                        "comment": "1% on band 1, 5% on band 2, capped at $1,000 (2025)."}
        }
    }
}


# --------------- TP-1029.8.36.PI — QC Pension Splitting ---------------
qc_pension_split = {
    "form_code": "TP1029_8_36_PI",
    "title": "TP-1029.8.36.PI — Quebec Pension Income Split with Spouse",
    "form_type": "election",
    "feeds_form": "TP1",
    "feeds_lines": ["111", "123"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "QC equivalent of federal T1032. Allows transfer of up to 50% of "
        "eligible pension income to spouse, reducing primary filer's tax."
    ),
    "lines": {
        "eligible_pension_income": {
            "title": "Eligible pension income (line 110 of TP-1)",
            "type": "money", "section": "election",
            "eligibility": {"age_at_least": 65, "marital_status_in": ["married", "common_law"]},
            "source": {"kind": "computed",
                        "formula": "line('TP1', 110)",
                        "comment": "Includes RPP, RRIF, LIF, annuity income for age 65+."}
        },
        "elected_split_pct": {
            "title": "Elected percentage (0-50%)",
            "type": "pct", "section": "election",
            "source": {"kind": "computed",
                        "formula": "min(0.5, max(0, filing('qc_pension_split_pct')))",
                        "comment": "Filer chooses 0-50%. Same election must apply on federal T1032."}
        },
        "amount_split": {
            "title": "Amount transferred to spouse (line 123 deduction; line 111 spouse income)",
            "type": "money", "section": "election",
            "source": {"kind": "computed",
                        "formula": "line('eligible_pension_income') * line('elected_split_pct')",
                        "feeds_t1_line": "123",
                        "comment": "Reduces primary filer's TP-1 line 110; reported as line 111 on spouse's TP-1."}
        }
    }
}


SCHEDULES = {
    "tp1_sch_e": sch_e,
    "tp1_sch_m": sch_m,
    "tp1_sch_f": sch_f_refined,
    "tp1029_8_36_pi": qc_pension_split,
}


def patch_tp1_main():
    """Wire TP-1 line 401 to take max of regular and AMT, line 472 FTC."""
    p = OUT_DIR / "tp1.declarative.json"
    d = json.loads(p.read_text(encoding="utf-8"))

    # Line 401 — take max of regular bracket tax and AMT
    d["lines"]["401"]["source"] = {
        "kind": "computed",
        "formula": (
            "max(apply_brackets(line(299), rates.provinces.QC.tax_brackets), "
            "line('TP1_SCH_E', 'amt_calculated'))"
        ),
        "comment": (
            "QC 4-bracket schedule (14% / 19% / 24% / 25.75%). Per Loi sur les impots "
            "art. 776.46.5, filer pays GREATER of regular tax or AMT (Schedule E)."
        )
    }

    # Add line 472 — Foreign tax credit
    d["lines"]["472"] = {
        "title": "Foreign tax credit",
        "type": "money",
        "section": "non_refundable_credits",
        "source": {
            "kind": "computed",
            "formula": (
                "min(filing('qc_foreign_tax_paid'), "
                "line('TP1', 401) * (filing('qc_foreign_income') / "
                "max(1, line('TP1', 276))))"
            ),
            "comment": (
                "Per Loi sur les impots art. 772.5. Lesser of foreign tax paid OR "
                "QC tax × (foreign income / total net income). Filer enters foreign "
                "income & tax via filing flags."
            )
        }
    }

    # Update line 450 to subtract line 472
    d["lines"]["450"]["source"]["formula"] = (
        "non_neg(line(401) - line(399) - line(472)) + line(446) + line(447)"
    )

    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Patched TP1 line 401 (AMT max), added line 472 (FTC), updated line 450")


if __name__ == "__main__":
    for code, payload in SCHEDULES.items():
        p = OUT_DIR / f"{code}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
    patch_tp1_main()
