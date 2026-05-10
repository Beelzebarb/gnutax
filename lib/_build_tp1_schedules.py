"""Build the essential TP-1 schedules: A, C, D, F, G, K, P.

A — Amount for dependants and amounts transferred from one spouse to the other
C — Tax credit for childcare expenses (refundable)
D — Solidarity tax credit (refundable)
F — Contribution to the health services fund
G — Capital gains and losses
K — Premium payable under the prescription drug insurance plan
P — Tax credit for the work premium (refundable)
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "lib" / "forms"


# --------------- Schedule A — Dependants and spouse transfers ---------------
sch_a = {
    "form_code": "TP1_SCH_A",
    "title": "TP-1 Schedule A — Amount for Dependants and Amounts Transferred",
    "form_type": "schedule",
    "feeds_form": "TP1",
    "feeds_lines": ["367"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "spouse_amount": {
            "title": "Amount transferred from spouse",
            "type": "money", "section": "spouse",
            "eligibility": {"marital_status_in": ["married", "common_law"]},
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(rates.provinces.QC.indexed_amounts.spouse_amount - "
                            "filing('spouse_net_income'))"
                        ),
                        "comment": "QC spouse amount = BPA, reduced by spouse's net income."}
        },
        "dependant_18plus_amount": {
            "title": "Amount for an eligible dependant 18+",
            "type": "money", "section": "dependants",
            "source": {"kind": "computed",
                        "formula": "filing('qc_dependant_18plus_amount')"}
        },
        "dependant_under18_studying": {
            "title": "Amount for child under 18 enrolled post-secondary",
            "type": "money", "section": "dependants",
            "source": {"kind": "computed",
                        "formula": "filing('qc_dependant_under18_studying') * 2 * 3322",
                        "comment": "$3,322 per term (2 max), 2025."}
        },
        "367": {
            "title": "Total amounts for dependants & spouse transfers",
            "type": "money", "section": "total",
            "source": {"kind": "computed",
                        "formula": (
                            "line('spouse_amount') + "
                            "line('dependant_18plus_amount') + "
                            "line('dependant_under18_studying')"
                        ),
                        "feeds_t1_line": "367",
                        "comment": "Feeds TP1 line 367."}
        }
    }
}


# --------------- Schedule C — Childcare expenses (refundable) ---------------
sch_c = {
    "form_code": "TP1_SCH_C",
    "title": "TP-1 Schedule C — Tax Credit for Childcare Expenses",
    "form_type": "schedule",
    "feeds_form": "TP1",
    "feeds_lines": ["452"],
    "applicable_years": list(range(2018, 2027)),
    "notes": "Refundable. Rate is family-income-graduated from 78% (low) down to 26% (high).",
    "lines": {
        "childcare_expenses": {
            "title": "Total eligible childcare expenses",
            "type": "money", "section": "childcare",
            "source": {"kind": "computed",
                        "formula": "filing('childcare_expenses_total')"}
        },
        "family_income": {
            "title": "Family income (filer + spouse)",
            "type": "money", "section": "childcare",
            "source": {"kind": "computed",
                        "formula": "line('TP1', 276) + filing('spouse_net_income')"}
        },
        "credit_rate": {
            "title": "Credit rate (family-income graduated)",
            "type": "pct", "section": "childcare",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(line('family_income') < 41090, 0.78, "
                            "if_else(line('family_income') < 100000, 0.55, "
                            "if_else(line('family_income') < 120000, 0.45, "
                            "if_else(line('family_income') < 160000, 0.35, 0.26))))"
                        ),
                        "comment": "Per Loi sur les impôts s.1029.8.79. Bands updated for 2025."}
        },
        "credit": {
            "title": "Refundable childcare credit",
            "type": "money", "section": "credit",
            "source": {"kind": "computed",
                        "formula": "line('childcare_expenses') * line('credit_rate')",
                        "feeds_t1_line": "452"}
        }
    }
}


# --------------- Schedule D — Solidarity tax credit (refundable) ---------------
sch_d = {
    "form_code": "TP1_SCH_D",
    "title": "TP-1 Schedule D — Solidarity Tax Credit",
    "form_type": "schedule",
    "feeds_form": "TP1",
    "feeds_lines": ["454"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "Refundable. 3 components: QST ($333 base/$105 spouse), Housing "
        "($698 owner / $689 tenant / $193 northern), Living-on-reserve."
    ),
    "lines": {
        "qst_component": {
            "title": "QST component",
            "type": "money", "section": "components",
            "source": {"kind": "computed",
                        "formula": (
                            "333 + if_else(filing('marital_status') == 'married' or "
                            "filing('marital_status') == 'common_law', 105, 0)"
                        ),
                        "comment": "$333 base + $105 if married/common-law (2025)."}
        },
        "housing_component": {
            "title": "Housing component",
            "type": "money", "section": "components",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(filing('housing_status') == 'owner', 698, "
                            "if_else(filing('housing_status') == 'tenant', 689, "
                            "if_else(filing('housing_status') == 'northern_village', 193, 0)))"
                        ),
                        "comment": "Owner $698 / Tenant $689 / Northern-village resident $193 (2025). Plus per-roommate adjustment."}
        },
        "northern_village_component": {
            "title": "Northern village component",
            "type": "money", "section": "components",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(filing('lives_northern_village'), 1976, 0)"
                        ),
                        "comment": "$1,976 (filer) + $1,976 (spouse if applicable) for Northern Village residents."}
        },
        "before_phaseout": {
            "title": "Sum before income phase-out",
            "type": "money", "section": "components",
            "source": {"kind": "computed",
                        "formula": (
                            "line('qst_component') + line('housing_component') + "
                            "line('northern_village_component')"
                        )}
        },
        "phaseout_reduction": {
            "title": "Income phase-out reduction (6% over $42,460)",
            "type": "money", "section": "components",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('TP1', 276) + filing('spouse_net_income') - 42460) * 0.06"
                        ),
                        "comment": "Threshold $42,460 (single) / $42,460 (couple) for 2025; 6% phase-out."}
        },
        "credit": {
            "title": "Solidarity credit (refundable)",
            "type": "money", "section": "credit",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('before_phaseout') - line('phaseout_reduction'))",
                        "feeds_t1_line": "454"}
        }
    }
}


# --------------- Schedule F — Health services fund ---------------
sch_f = {
    "form_code": "TP1_SCH_F",
    "title": "TP-1 Schedule F — Contribution to the Health Services Fund",
    "form_type": "schedule",
    "feeds_form": "TP1",
    "feeds_lines": ["446"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "Loi sur l'administration fiscale et la Loi sur la Régie de l'assurance maladie. "
        "Computed on income above ~$16,780 threshold (2025), capped at $1,000 (2025)."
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
        "hsf_threshold": {
            "title": "HSF threshold (2025: $16,780)",
            "type": "money", "section": "hsf_calc",
            "source": {"kind": "computed",
                        "formula": "16780",
                        "comment": "Indexed; placeholder."}
        },
        "contribution": {
            "title": "Contribution to health services fund",
            "type": "money", "section": "contribution",
            "source": {"kind": "computed",
                        "formula": (
                            "min(1000, non_neg(line('income_for_hsf') - line('hsf_threshold')) * 0.01)"
                        ),
                        "feeds_t1_line": "446",
                        "comment": "Capped at $1,000 (2025); rate 1% of excess over threshold (simplified — actual graduated)."}
        }
    }
}


# --------------- Schedule G — Capital gains ---------------
sch_g = {
    "form_code": "TP1_SCH_G",
    "title": "TP-1 Schedule G — Capital Gains and Losses",
    "form_type": "schedule",
    "feeds_form": "TP1",
    "feeds_lines": ["128"],
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "capital_gains_proceeds": {
            "title": "Total proceeds of disposition",
            "type": "money", "section": "gains",
            "source": {"kind": "computed",
                        "formula": "line('Schedule_3', 13200)",
                        "comment": "QC accepts the same net capital gains as federal Schedule 3."}
        },
        "capital_gains_dividends": {
            "title": "Capital gain dividends from RL-3 box G",
            "type": "money", "section": "gains",
            "source": {"kind": "computed",
                        "formula": "slip_sum('RL-3', 'G')"}
        },
        "net_capital_gains": {
            "title": "Net capital gains (line 19700 of federal Sch 3)",
            "type": "money", "section": "gains",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('Schedule_3', 19700))"}
        },
        "taxable_capital_gains": {
            "title": "Taxable capital gains (50% inclusion rate)",
            "type": "money", "section": "gains",
            "source": {"kind": "computed",
                        "formula": "line('net_capital_gains') * 0.5",
                        "feeds_t1_line": "128",
                        "comment": "50% inclusion for 2025 (federal change to 67% above $250K under bill C-69 was deferred)."}
        }
    }
}


# --------------- Schedule K — Drug insurance premium ---------------
sch_k = {
    "form_code": "TP1_SCH_K",
    "title": "TP-1 Schedule K — Premium for Prescription Drug Insurance Plan",
    "form_type": "schedule",
    "feeds_form": "TP1",
    "feeds_lines": ["447"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "Loi sur l'assurance médicaments. Required for all QC residents not "
        "covered by private/exempt plan. Maximum $744 per filer (2025). "
        "Computed from net income above thresholds."
    ),
    "lines": {
        "exempt": {
            "title": "Exempt from drug insurance premium?",
            "type": "boolean", "section": "exemption",
            "source": {"kind": "computed",
                        "formula": "filing('drug_insurance_exempt')",
                        "comment": "True if covered by private plan or RAMQ public exemption (low income, age 65+ on guaranteed income supplement, etc.)."}
        },
        "family_income": {
            "title": "Family income (filer + spouse)",
            "type": "money", "section": "income",
            "source": {"kind": "computed",
                        "formula": "line('TP1', 276) + filing('spouse_net_income')"}
        },
        "premium": {
            "title": "Drug insurance premium",
            "type": "money", "section": "premium",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(line('exempt'), 0, "
                            "if_else(line('family_income') < 18910, 0, "
                            "min(744, "
                            "(line('family_income') - 18910) * 0.07262)))"
                        ),
                        "feeds_t1_line": "447",
                        "comment": "2025: threshold $18,910 single, max $744. Rate ~7.26% above threshold (simplified single-band; actual is graduated)."}
        }
    }
}


# --------------- Schedule P — Work premium (refundable) ---------------
sch_p = {
    "form_code": "TP1_SCH_P",
    "title": "TP-1 Schedule P — Work Premium",
    "form_type": "schedule",
    "feeds_form": "TP1",
    "feeds_lines": ["456"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "Refundable. QC equivalent of federal CWB. Max $3,827 (couple with kids, 2025), "
        "$1,176 (single, 2025). Rate of 9-25% on earned income above $2,400 floor."
    ),
    "lines": {
        "earned_income": {
            "title": "Earned income (line 101 + line 122)",
            "type": "money", "section": "earned",
            "source": {"kind": "computed",
                        "formula": "line('TP1', 101) + line('TP1', 122)"}
        },
        "earned_income_above_floor": {
            "title": "Earned income above $2,400 floor",
            "type": "money", "section": "earned",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('earned_income') - 2400)"}
        },
        "max_credit": {
            "title": "Maximum work premium based on family type",
            "type": "money", "section": "credit",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(filing('marital_status') == 'married' or "
                            "filing('marital_status') == 'common_law', "
                            "if_else(filing('has_eligible_dependant'), 3827, 1735), "
                            "if_else(filing('has_eligible_dependant'), 2965, 1176))"
                        ),
                        "comment": "Max: couple+kids $3,827 / couple $1,735 / single+kids $2,965 / single $1,176 (2025)."}
        },
        "credit_rate": {
            "title": "Credit rate based on family type",
            "type": "pct", "section": "credit",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(filing('marital_status') == 'married' or "
                            "filing('marital_status') == 'common_law', "
                            "if_else(filing('has_eligible_dependant'), 0.25, 0.09), "
                            "if_else(filing('has_eligible_dependant'), 0.25, 0.11))"
                        )}
        },
        "computed_credit": {
            "title": "Credit before phase-out",
            "type": "money", "section": "credit",
            "source": {"kind": "computed",
                        "formula": (
                            "min(line('max_credit'), "
                            "line('earned_income_above_floor') * line('credit_rate'))"
                        )}
        },
        "phaseout_reduction": {
            "title": "Phase-out reduction (10% above family income threshold)",
            "type": "money", "section": "credit",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('TP1', 276) + filing('spouse_net_income') - "
                            "if_else(filing('marital_status') == 'married' or "
                            "filing('marital_status') == 'common_law', 22315, 13690)) * 0.10"
                        ),
                        "comment": "Phase-out 10% on family income above $13,690 (single) / $22,315 (couple). 2025 thresholds."}
        },
        "work_premium": {
            "title": "Work premium (refundable)",
            "type": "money", "section": "credit",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('computed_credit') - line('phaseout_reduction'))",
                        "feeds_t1_line": "456"}
        }
    }
}


SCHEDULES = {
    "tp1_sch_a": sch_a,
    "tp1_sch_c": sch_c,
    "tp1_sch_d": sch_d,
    "tp1_sch_f": sch_f,
    "tp1_sch_g": sch_g,
    "tp1_sch_k": sch_k,
    "tp1_sch_p": sch_p,
}


if __name__ == "__main__":
    for code, payload in SCHEDULES.items():
        p = OUT_DIR / f"{code}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
