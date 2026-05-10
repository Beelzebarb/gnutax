"""Advanced trust forms — 21-year deemed disposition + niche schedules.

Forms built:
  T3_SCHEDULE_2    — Reserves and trustee transactions
  T3_SCHEDULE_10   — Part XII.2 tax (designated beneficiaries)
  T3_DEEMED_DISP   — 21-year deemed disposition (s.104(4))
  T3_SCHEDULE_3    — Eligible taxable capital gains (QSBC trust)
  T3_SCHEDULE_5    — Spousal trust attribution
  T3_SCHEDULE_7    — Pension benefits to beneficiaries
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_trust"


# =======================================================================
# T3_SCHEDULE_2 — Reserves
# =======================================================================
sch_2 = {
    "form_code": "T3_SCHEDULE_2",
    "title": "T3 Schedule 2 — Reserves and Trustee Transactions",
    "form_type": "trust_schedule",
    "feeds_form": "T3",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "capital_gain_reserve_open": {"title": "Capital gain reserve opening",
                                       "type": "money", "section": "reserves",
                                       "source": {"kind": "computed",
                                                  "formula": "state('trust_capital_gain_reserve')"}},
        "capital_gain_reserve_addition": {"title": "Capital gain reserve added",
                                            "type": "money", "section": "reserves",
                                            "source": {"kind": "manual_entry"}},
        "capital_gain_reserve_used": {"title": "Reserve used (income inclusion)",
                                       "type": "money", "section": "reserves",
                                       "source": {"kind": "manual_entry"}},
        "capital_gain_reserve_close": {"title": "Reserve closing",
                                        "type": "money", "section": "reserves",
                                        "state_out_key": "trust_capital_gain_reserve",
                                        "source": {"kind": "computed",
                                                   "formula": "non_neg(line('capital_gain_reserve_open') + line('capital_gain_reserve_addition') - line('capital_gain_reserve_used'))"}},
    }
}


# =======================================================================
# T3_SCHEDULE_10 — Part XII.2 Tax (designated beneficiaries)
# ITA s.210.2. 40% tax on income paid/payable to "designated beneficiaries"
# (non-residents, certain other categories).
# =======================================================================
sch_10 = {
    "form_code": "T3_SCHEDULE_10",
    "title": "T3 Schedule 10 — Part XII.2 Tax",
    "form_type": "trust_schedule",
    "feeds_form": "T3",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "designated_income": {"title": "Designated income (paid/payable to designated beneficiary)",
                                "type": "money", "section": "input",
                                "source": {"kind": "manual_entry"}},
        "part_xii_2_tax": {"title": "Part XII.2 tax (40% × designated income)",
                            "type": "money", "section": "output",
                            "source": {"kind": "computed",
                                       "formula": "line('designated_income') * 0.40",
                                       "comment": "ITA s.210.2. 40% tax on income to non-resident or otherwise designated beneficiaries."}},
    }
}


# =======================================================================
# T3_DEEMED_DISP — 21-year deemed disposition (s.104(4))
# Trusts (other than spousal/joint-partner/alter-ego) deemed to dispose of
# all capital property at FMV every 21 years.
# =======================================================================
deemed_disp = {
    "form_code": "T3_DEEMED_DISP",
    "title": "T3 — 21-Year Deemed Disposition (s.104(4))",
    "form_type": "trust_special",
    "feeds_form": "T3",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "is_21_year_anniversary": {"title": "21st anniversary of trust creation?",
                                      "type": "boolean", "section": "input",
                                      "source": {"kind": "computed",
                                                 "formula": "filing('is_21_year_anniversary')"}},
        "fmv_capital_property": {"title": "FMV of capital property at deemed disposition",
                                   "type": "money", "section": "input",
                                   "source": {"kind": "manual_entry"}},
        "acb_capital_property_open": {"title": "ACB of capital property (opening)",
                                        "type": "money", "section": "input",
                                        "source": {"kind": "computed",
                                                   "formula": "state('trust_capital_property_acb')",
                                                   "comment": "From prior year's roll-forward (or initial)."}},
        "acb_initial_override": {"title": "ACB initial override (only used if state empty)",
                                   "type": "money", "section": "input",
                                   "source": {"kind": "manual_entry",
                                              "comment": "Only set this on first run; otherwise state carries forward."}},
        "acb_capital_property": {"title": "ACB used (state if present, else override)",
                                   "type": "money", "section": "calc",
                                   "source": {"kind": "computed",
                                              "formula": "if_else(line('acb_capital_property_open') > 0, line('acb_capital_property_open'), line('acb_initial_override'))"}},
        "deemed_capital_gain": {"title": "Deemed capital gain on 21-year anniversary",
                                  "type": "money", "section": "calc",
                                  "source": {"kind": "computed",
                                             "formula": "if_else(line('is_21_year_anniversary'), non_neg(line('fmv_capital_property') - line('acb_capital_property')), 0)"}},
        "deemed_taxable_gain": {"title": "Taxable portion (50%)",
                                  "type": "money", "section": "output",
                                  "source": {"kind": "computed",
                                             "formula": "line('deemed_capital_gain') * 0.5",
                                             "comment": "ITA s.104(4). 50% inclusion of deemed gain."}},
        # Roll the ACB forward — after deemed disposition, ACB resets to FMV
        # (since the gain has been recognized for tax purposes).
        "acb_capital_property_close": {"title": "Closing ACB (rolls FMV forward post-disposition)",
                                         "type": "money", "section": "carryover",
                                         "state_out_key": "trust_capital_property_acb",
                                         "source": {"kind": "computed",
                                                    "formula": "if_else(line('is_21_year_anniversary'), line('fmv_capital_property'), line('acb_capital_property'))",
                                                    "comment": "After deemed disposition, ACB resets to FMV. Otherwise carries opening ACB forward."}},
        "next_21_year_anniversary": {"title": "Next 21-year anniversary year",
                                       "type": "int", "section": "carryover",
                                       "state_out_key": "trust_next_21_year_anniversary",
                                       "source": {"kind": "computed",
                                                  "formula": "if_else(line('is_21_year_anniversary'), 2025 + 21, state('trust_next_21_year_anniversary'))",
                                                  "comment": "Resets clock 21 years from this disposition."}},
    }
}


# =======================================================================
# T3_SCHEDULE_3 — Eligible Taxable Capital Gains (QSBC etc.)
# =======================================================================
sch_3 = {
    "form_code": "T3_SCHEDULE_3",
    "title": "T3 Schedule 3 — Eligible Taxable Capital Gains",
    "form_type": "trust_schedule",
    "feeds_form": "T3",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "qsbc_gain": {"title": "QSBC share gain (eligible for LCGE)",
                       "type": "money", "section": "input",
                       "source": {"kind": "manual_entry"}},
        "qfp_gain": {"title": "QFP gain (qualified farm/fishing property)",
                      "type": "money", "section": "input",
                      "source": {"kind": "manual_entry"}},
        "total_eligible_gain": {"title": "Total eligible capital gain (LCGE-flowable)",
                                 "type": "money", "section": "output",
                                 "source": {"kind": "computed",
                                            "formula": "line('qsbc_gain') + line('qfp_gain')",
                                            "comment": "Trust may flow LCGE-eligible gain through to beneficiaries who use their personal LCGE."}},
    }
}


# =======================================================================
# T3_SCHEDULE_5 — Spousal Trust Attribution (s.75(2))
# When trust property income is taxable to the settlor (spousal trust)
# =======================================================================
sch_5 = {
    "form_code": "T3_SCHEDULE_5",
    "title": "T3 Schedule 5 — Spousal Trust Attribution",
    "form_type": "trust_schedule",
    "feeds_form": "T3",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "trust_type_check": {"title": "Trust type 5 (spousal/CLP) or 6 (alter ego)?",
                               "type": "boolean", "section": "input",
                               "source": {"kind": "computed",
                                          "formula": "if_else(line('T3', 'trust_type') == 5, 1, if_else(line('T3', 'trust_type') == 6, 1, 0))"}},
        "income_attributable_to_settlor": {"title": "Income attributable back to settlor under s.75(2)",
                                             "type": "money", "section": "output",
                                             "source": {"kind": "manual_entry",
                                                        "comment": "ITA s.75(2). For spousal/alter-ego trusts, certain income attributes back to settlor during settlor's life."}},
    }
}


# =======================================================================
# T3_SCHEDULE_7 — Pension benefits paid to beneficiaries
# =======================================================================
sch_7 = {
    "form_code": "T3_SCHEDULE_7",
    "title": "T3 Schedule 7 — Pension Benefits to Beneficiaries",
    "form_type": "trust_schedule",
    "feeds_form": "T3",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "pension_benefits_paid": {"title": "Pension benefits paid to beneficiaries",
                                    "type": "money", "section": "input",
                                    "source": {"kind": "manual_entry"}},
        "pension_eligible_for_credit": {"title": "Eligible for pension income amount",
                                          "type": "money", "section": "output",
                                          "source": {"kind": "computed",
                                                     "formula": "line('pension_benefits_paid')",
                                                     "comment": "Beneficiary may claim pension income amount on personal return."}},
    }
}


SCHEDULES = [
    ("t3_schedule_2", sch_2),
    ("t3_schedule_3", sch_3),
    ("t3_schedule_5", sch_5),
    ("t3_schedule_7", sch_7),
    ("t3_schedule_10", sch_10),
    ("t3_deemed_disp", deemed_disp),
]


if __name__ == "__main__":
    for filename, payload in SCHEDULES:
        p = OUT / f"{filename}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
