"""Build T1_CARRYOVER — multi-year state tracking for personal returns.

Holds opening balances (read via state('key')), applied amounts, and closing
balances (emitted via state_out_key on each line). The GUI threads
state_out -> state_in across years.

Tracked balances:
  - RRSP deduction limit (NOA line A): opening + 18% earned income + PA + RRIF
                                       contribution room added back, minus current
                                       contributions, minus HBP/LLP repayments
                                       not made.
  - Net capital loss carryforward (s.111(1)(b))
  - Non-capital loss carryforward (s.111(1)(a)) — 20-year forward, year-tagged
  - Tuition unused — federal (Schedule 11) and provincial (separate buckets)
  - Donations carryforward (s.118.1) — 5-year forward
  - HBP balance + 15-year repayment schedule (s.146.01)
  - LLP balance + 10-year repayment schedule (s.146.02)
  - AMT carryover (T691) — 7-year recovery against future regular tax
  - Investment Tax Credit (ITC) carryforward — 10-year (s.127(5))
  - TFSA contribution room (info-only on T1; tracked for GUI)
  - FHSA carryforward (unused $8K annual room, max $40K lifetime)

Conventions:
  - Opening balance lines start with "open_" and are pure state() reads.
  - Used / applied lines reduce the opening balance against current year.
  - Closing balance lines (close_*) carry state_out_key for next-year input.
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "lib" / "forms"


carryover = {
    "form_code": "T1_CARRYOVER",
    "title": "T1 Multi-Year Carryover State",
    "form_type": "carryover",
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "Opening balances are read from scenario.state_in via state('key'). "
        "Closing balances are emitted via ComputedReturn.state_out() and used "
        "as next year's state_in. The GUI is responsible for chaining years."
    ),
    "lines": {
        # ---------------- RRSP deduction limit ----------------
        "open_rrsp_room": {
            "title": "Opening RRSP deduction limit (from prior NOA line A)",
            "type": "money", "section": "rrsp",
            "source": {"kind": "computed",
                        "formula": "state('rrsp_deduction_limit')",
                        "comment": "From prior year's NOA. ITA s.146(1) 'unused RRSP deduction room'."}
        },
        "rrsp_earned_income_addition": {
            "title": "RRSP room earned this year (18% of prior-year earned income)",
            "type": "money", "section": "rrsp",
            "source": {"kind": "computed",
                        "formula": "min(state('prior_year_earned_income') * 0.18, indexed('rrsp_dollar_limit'))",
                        "comment": "ITA s.146(1) 'RRSP dollar limit'. 18% of prior earned income capped at the year's RRSP dollar limit ($32,490 for 2024 contribs in 2025)."}
        },
        "rrsp_pa_subtraction": {
            "title": "Pension adjustment (T4 box 52) — reduces room",
            "type": "money", "section": "rrsp",
            "source": {"kind": "computed",
                        "formula": "slip_sum('T4', 52)",
                        "comment": "PA from prior year's T4 box 52. Reduces RRSP room."}
        },
        "rrsp_par_addition": {
            "title": "Pension adjustment reversal (T10) — adds room back",
            "type": "money", "section": "rrsp",
            "source": {"kind": "computed",
                        "formula": "filing('rrsp_par_amount')",
                        "comment": "From T10 slip when leaving an RPP early. Restores deemed-PA that didn't materialize."}
        },
        "rrsp_contributions_used": {
            "title": "RRSP contributions deducted this year (T1 line 20800)",
            "type": "money", "section": "rrsp",
            "source": {"kind": "computed",
                        "formula": "line('T1', 20800)",
                        "comment": "Deducted contribs reduce next year's room."}
        },
        "close_rrsp_room": {
            "title": "Closing RRSP deduction limit (carries to next year)",
            "type": "money", "section": "rrsp",
            "state_out_key": "rrsp_deduction_limit",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('open_rrsp_room') + "
                            "line('rrsp_earned_income_addition') - "
                            "line('rrsp_pa_subtraction') + "
                            "line('rrsp_par_addition') - "
                            "line('rrsp_contributions_used'))"
                        ),
                        "comment": "Closing room = opening + 18% earned - PA + PAR - deducted contribs. Floored at 0."}
        },
        # ---------------- Net capital loss carryforward ----------------
        "open_capital_loss_cf": {
            "title": "Opening net capital loss carryforward (s.111(1)(b))",
            "type": "money", "section": "capital_loss",
            "source": {"kind": "computed",
                        "formula": "state('capital_loss_cf')",
                        "comment": "Net capital losses from prior years. No expiry."}
        },
        "capital_loss_applied_current_year": {
            "title": "Net capital loss applied against current year gains (T1 line 25300)",
            "type": "money", "section": "capital_loss",
            "source": {"kind": "computed",
                        "formula": "min(line('open_capital_loss_cf'), line('T1', 12700))",
                        "feeds_t1_line": "25300",
                        "comment": "Applied against TAXABLE capital gains (T1.12700 = 1/2 of net cap gains). Floored at remaining CF balance."}
        },
        "capital_loss_added_this_year": {
            "title": "Net capital loss CREATED this year (excess allowable losses over gains)",
            "type": "money", "section": "capital_loss",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('Schedule_3', 19700) * -0.5)",
                        "comment": "If Schedule 3 line 19700 (net gain/loss × 1) is negative, half becomes a NET CAPITAL LOSS. Goes to CF, NOT current year deduction."}
        },
        "close_capital_loss_cf": {
            "title": "Closing net capital loss CF (carries to next year)",
            "type": "money", "section": "capital_loss",
            "state_out_key": "capital_loss_cf",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('open_capital_loss_cf') - "
                            "line('capital_loss_applied_current_year') + "
                            "line('capital_loss_added_this_year'))"
                        )}
        },
        # ---------------- Non-capital loss carryforward ----------------
        "open_noncap_loss_cf": {
            "title": "Opening non-capital loss CF (s.111(1)(a), 20-year)",
            "type": "money", "section": "noncap_loss",
            "source": {"kind": "computed",
                        "formula": "state('noncap_loss_cf')",
                        "comment": "Aggregate non-capital losses from prior 20 years. Year-tagged buckets handled by GUI; engine just sees total."}
        },
        "noncap_loss_applied_current_year": {
            "title": "Non-capital loss applied (T1 line 25200)",
            "type": "money", "section": "noncap_loss",
            "source": {"kind": "computed",
                        "formula": "min(line('open_noncap_loss_cf'), line('T1', 23400))",
                        "feeds_t1_line": "25200",
                        "comment": "Applied against net income before taxable income (T1.23400). Caps at amount available."}
        },
        "close_noncap_loss_cf": {
            "title": "Closing non-capital loss CF",
            "type": "money", "section": "noncap_loss",
            "state_out_key": "noncap_loss_cf",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('open_noncap_loss_cf') - line('noncap_loss_applied_current_year'))"}
        },
        # ---------------- Tuition carryforward — Federal ----------------
        "open_tuition_cf_federal": {
            "title": "Opening federal tuition CF (Schedule 11)",
            "type": "money", "section": "tuition_federal",
            "source": {"kind": "computed",
                        "formula": "state('tuition_cf_federal')",
                        "comment": "ITA s.118.61. Indefinite carryforward of unused federal tuition."}
        },
        "tuition_used_current_year": {
            "title": "Tuition used to reduce tax this year (Schedule 11 line 32300)",
            "type": "money", "section": "tuition_federal",
            "source": {"kind": "computed",
                        "formula": "line('Schedule_11', 32300)",
                        "comment": "How much tuition the filer claimed this year (caps at tax payable before credit)."}
        },
        "tuition_transferred_to_spouse": {
            "title": "Tuition transferred to spouse (Schedule 2 line 36000)",
            "type": "money", "section": "tuition_federal",
            "source": {"kind": "computed",
                        "formula": "filing('tuition_transferred_to_spouse')",
                        "comment": "Designated transfer to spouse, max $5K. Reduces filer's CF."}
        },
        "tuition_added_this_year": {
            "title": "New tuition this year (T2202 box A)",
            "type": "money", "section": "tuition_federal",
            "source": {"kind": "computed",
                        "formula": "slip_sum('T2202', 'A')",
                        "comment": "Eligible tuition fees from T2202 slips."}
        },
        "close_tuition_cf_federal": {
            "title": "Closing federal tuition CF",
            "type": "money", "section": "tuition_federal",
            "state_out_key": "tuition_cf_federal",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('open_tuition_cf_federal') + "
                            "line('tuition_added_this_year') - "
                            "line('tuition_used_current_year') - "
                            "line('tuition_transferred_to_spouse'))"
                        )}
        },
        # ---------------- Donations carryforward ----------------
        "open_donations_cf": {
            "title": "Opening donations CF (5-year)",
            "type": "money", "section": "donations",
            "source": {"kind": "computed",
                        "formula": "state('donations_cf')",
                        "comment": "ITA s.118.1(1) total charitable gifts. Carry forward 5 years (any unused amount expires Y+6)."}
        },
        "donations_added_this_year": {
            "title": "Donations made this year",
            "type": "money", "section": "donations",
            "source": {"kind": "computed",
                        "formula": "filing('donations_total_current_year')",
                        "comment": "Total receipted donations made this year (entered by filer)."}
        },
        "donations_claimed_this_year": {
            "title": "Donations claimed on Schedule 9 this year",
            "type": "money", "section": "donations",
            "source": {"kind": "computed",
                        "formula": "line('Schedule_9', 34000)",
                        "comment": "Schedule 9 line 34000 — total donations claimed."}
        },
        "close_donations_cf": {
            "title": "Closing donations CF (carries 5 years)",
            "type": "money", "section": "donations",
            "state_out_key": "donations_cf",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('open_donations_cf') + "
                            "line('donations_added_this_year') - "
                            "line('donations_claimed_this_year'))"
                        ),
                        "comment": "Year-tagging for 5-year expiry handled by GUI."}
        },
        # ---------------- HBP repayment schedule ----------------
        "open_hbp_balance": {
            "title": "Opening HBP balance (s.146.01)",
            "type": "money", "section": "hbp",
            "source": {"kind": "computed",
                        "formula": "state('hbp_balance')",
                        "comment": "Outstanding HBP withdrawal not yet repaid. 15-year amortization."}
        },
        "hbp_required_repayment": {
            "title": "HBP required repayment this year (CRA-calculated, on NOA)",
            "type": "money", "section": "hbp",
            "source": {"kind": "computed",
                        "formula": "filing('hbp_required_repayment')",
                        "comment": "Annual minimum from CRA's HBP statement of account. From prior NOA."}
        },
        "hbp_actual_repayment": {
            "title": "HBP repayment designated this year (Schedule 7)",
            "type": "money", "section": "hbp",
            "source": {"kind": "computed",
                        "formula": "filing('hbp_designated_this_year')",
                        "comment": "Filer's designated portion of RRSP contribs as HBP repayment (Sch 7 line 24600)."}
        },
        "hbp_shortfall_to_income": {
            "title": "HBP repayment shortfall — added to T1 line 12900",
            "type": "money", "section": "hbp",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('hbp_required_repayment') - line('hbp_actual_repayment'))",
                        "feeds_t1_line": "12900",
                        "comment": "Per s.146.01(4): missed repayment is included in income."}
        },
        "close_hbp_balance": {
            "title": "Closing HBP balance",
            "type": "money", "section": "hbp",
            "state_out_key": "hbp_balance",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('open_hbp_balance') - "
                            "line('hbp_actual_repayment') - "
                            "line('hbp_shortfall_to_income'))"
                        ),
                        "comment": "Repayments + income inclusion both reduce outstanding balance."}
        },
        # ---------------- LLP repayment schedule ----------------
        "open_llp_balance": {
            "title": "Opening LLP balance (s.146.02)",
            "type": "money", "section": "llp",
            "source": {"kind": "computed",
                        "formula": "state('llp_balance')",
                        "comment": "Outstanding Lifelong Learning Plan withdrawal. 10-year amortization."}
        },
        "llp_required_repayment": {
            "title": "LLP required repayment this year",
            "type": "money", "section": "llp",
            "source": {"kind": "computed",
                        "formula": "filing('llp_required_repayment')"}
        },
        "llp_actual_repayment": {
            "title": "LLP repayment designated this year",
            "type": "money", "section": "llp",
            "source": {"kind": "computed",
                        "formula": "filing('llp_designated_this_year')"}
        },
        "llp_shortfall_to_income": {
            "title": "LLP repayment shortfall — added to T1 line 12900",
            "type": "money", "section": "llp",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('llp_required_repayment') - line('llp_actual_repayment'))",
                        "feeds_t1_line": "12900",
                        "comment": "Per s.146.02(4): missed repayment included in income."}
        },
        "close_llp_balance": {
            "title": "Closing LLP balance",
            "type": "money", "section": "llp",
            "state_out_key": "llp_balance",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('open_llp_balance') - "
                            "line('llp_actual_repayment') - "
                            "line('llp_shortfall_to_income'))"
                        )}
        },
        # ---------------- AMT carryover ----------------
        "open_amt_cf": {
            "title": "Opening AMT carryover (T691, 7-year)",
            "type": "money", "section": "amt",
            "source": {"kind": "computed",
                        "formula": "state('amt_cf')",
                        "comment": "ITA s.120.2(1). Excess AMT paid in prior years recoverable when regular tax > AMT in next 7 years."}
        },
        "amt_recovery_used": {
            "title": "AMT recovery applied this year (T1 line 40427)",
            "type": "money", "section": "amt",
            "source": {"kind": "computed",
                        "formula": (
                            "min(line('open_amt_cf'), "
                            "non_neg(line('T1', 40400) - line('T691', 'amt_calculated')))"
                        ),
                        "feeds_t1_line": "40427",
                        "comment": "Lesser of AMT CF and (regular - AMT). Reduces this year's tax."}
        },
        "amt_added_this_year": {
            "title": "AMT excess added to CF this year",
            "type": "money", "section": "amt",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('T691', 'amt_calculated') - line('T1', 40400))"
                        ),
                        "comment": "When AMT > regular, excess is added to recovery pool."}
        },
        "close_amt_cf": {
            "title": "Closing AMT carryover",
            "type": "money", "section": "amt",
            "state_out_key": "amt_cf",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('open_amt_cf') - "
                            "line('amt_recovery_used') + "
                            "line('amt_added_this_year'))"
                        )}
        },
        # ---------------- Investment Tax Credit (ITC) ----------------
        "open_itc_cf": {
            "title": "Opening ITC carryforward (s.127(5), 10-year)",
            "type": "money", "section": "itc",
            "source": {"kind": "computed",
                        "formula": "state('itc_cf')"}
        },
        "itc_used_current_year": {
            "title": "ITC claimed this year (T1 line 41200)",
            "type": "money", "section": "itc",
            "source": {"kind": "computed",
                        "formula": "min(line('open_itc_cf'), line('T1', 42000))",
                        "comment": "Capped at federal tax payable. Reduces line 41200."}
        },
        "close_itc_cf": {
            "title": "Closing ITC CF",
            "type": "money", "section": "itc",
            "state_out_key": "itc_cf",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('open_itc_cf') - line('itc_used_current_year'))"}
        },
        # ---------------- TFSA tracking (info-only) ----------------
        "open_tfsa_room": {
            "title": "Opening TFSA contribution room",
            "type": "money", "section": "tfsa",
            "source": {"kind": "computed",
                        "formula": "state('tfsa_room')",
                        "comment": "TFSA contribution room is purely info-only on T1 — never appears on the form. Tracked for the GUI to warn on over-contribution."}
        },
        "tfsa_annual_addition": {
            "title": "Annual TFSA dollar limit (added each year)",
            "type": "money", "section": "tfsa",
            "source": {"kind": "computed",
                        "formula": "indexed('tfsa_annual_limit')",
                        "comment": "ITA s.207.01 'TFSA dollar limit'. $7,000 for 2024, $7,000 for 2025."}
        },
        "tfsa_contributions_this_year": {
            "title": "TFSA contributions made this year",
            "type": "money", "section": "tfsa",
            "source": {"kind": "computed",
                        "formula": "filing('tfsa_contributions_this_year')"}
        },
        "tfsa_withdrawals_prior_year": {
            "title": "TFSA withdrawals made in PRIOR year (added back to room)",
            "type": "money", "section": "tfsa",
            "source": {"kind": "computed",
                        "formula": "state('tfsa_withdrawals_prior_year')",
                        "comment": "Withdrawals are added back to room ON JAN 1 of the FOLLOWING year. Track separately."}
        },
        "close_tfsa_room": {
            "title": "Closing TFSA room",
            "type": "money", "section": "tfsa",
            "state_out_key": "tfsa_room",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg(line('open_tfsa_room') + "
                            "line('tfsa_annual_addition') + "
                            "line('tfsa_withdrawals_prior_year') - "
                            "line('tfsa_contributions_this_year'))"
                        )}
        },
        # ---------------- FHSA tracking ----------------
        "open_fhsa_carryforward": {
            "title": "Opening FHSA unused contribution room CF",
            "type": "money", "section": "fhsa",
            "source": {"kind": "computed",
                        "formula": "state('fhsa_carryforward')",
                        "comment": "ITA s.146.6. Each year's $8,000 is added; max $40,000 lifetime. Up to $8,000 unused can be carried forward 1 year."}
        },
        "fhsa_annual_addition": {
            "title": "FHSA annual room addition ($8,000)",
            "type": "money", "section": "fhsa",
            "source": {"kind": "computed",
                        "formula": "if_else(filing('fhsa_account_open'), 8000, 0)",
                        "comment": "Only filers with an open FHSA accrue room."}
        },
        "fhsa_contributions_this_year": {
            "title": "FHSA contributions this year (T4FHSA)",
            "type": "money", "section": "fhsa",
            "source": {"kind": "computed",
                        "formula": "slip_sum('T4FHSA', 18)",
                        "comment": "T4FHSA box 18 = contributions."}
        },
        "close_fhsa_carryforward": {
            "title": "Closing FHSA CF (capped at $8K, lifetime max $40K)",
            "type": "money", "section": "fhsa",
            "state_out_key": "fhsa_carryforward",
            "source": {"kind": "computed",
                        "formula": (
                            "min(8000, non_neg("
                            "line('open_fhsa_carryforward') + "
                            "line('fhsa_annual_addition') - "
                            "line('fhsa_contributions_this_year')))"
                        ),
                        "comment": "FHSA carryforward capped at one year's room ($8K). Lifetime cap of $40K is enforced separately."}
        },
    }
}


if __name__ == "__main__":
    p = OUT_DIR / "t1_carryover.declarative.json"
    p.write_text(json.dumps(carryover, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {p.name}: {len(carryover['lines'])} lines")
