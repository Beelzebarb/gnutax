"""Build T2 declaratives for GRIP/LRIP balance tracking and eligible/non-eligible dividend designation.

GRIP (General Rate Income Pool) — for CCPCs.
  - Accumulates active business income taxed at GENERAL rate (not SBD-eligible).
  - Determines max eligible dividends a CCPC can pay.
  - Computed annually: GRIP_open + (general-rate ABI × adjustment factor) - eligible dividends paid.

LRIP (Low Rate Income Pool) — for non-CCPC corps (public, foreign-controlled).
  - Tracks income that wasn't taxed at general rate (SBD-eligible from foreign affiliate, etc.).
  - Must be paid out as NON-eligible dividends first, before eligible.

GRIP/LRIP rules (ITA s.89):
  - Eligible dividends: from public corp + GRIP balance of CCPC; gross-up 38%, DTC 15.0198% federal.
  - Non-eligible dividends (other-than-eligible): SBD-eligible income, etc.; gross-up 15%, DTC 9.0301% federal.
  - Designation made via T5 box 24/25/26 (eligible) vs box 10/11/12 (non-eligible).
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "lib" / "forms"


def w(code: str, d: dict) -> None:
    p = OUT_DIR / f"{code.lower()}.declarative.json"
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  wrote {p.name}  ({len(d.get('lines', {}))} lines)")


# ===== Schedule 53 — GRIP balance =====
sch53 = {
    "form_code": "Schedule_53_T2",
    "title": "General Rate Income Pool (GRIP) Calculation",
    "form_type": "schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "notes": "ITA s.89(1) GRIP definition. Balance carried forward; determines eligible dividend room.",
    "lines": {
        "grip_opening": {"title": "GRIP balance — opening",
                            "type": "money", "source": {"kind": "manual_entry"}},
        "general_rate_abi": {"title": "Active business income taxed at general rate (not SBD)",
                                "type": "money",
                                "source": {"kind": "computed",
                                            "formula": "non_neg(line('Schedule_7_T2', 400) - line('Schedule_7_T2', 405))",
                                            "comment": "ABI minus SBD-eligible portion = general-rate ABI."}},
        "grip_addition": {"title": "GRIP addition this year",
                            "type": "money",
                            "source": {"kind": "computed",
                                        "formula": "line('general_rate_abi') * 0.72",
                                        "comment": "ITA s.89(1): general-rate ABI × (1 - effective tax rate ≈ 28%) = 72%. Approximate."}},
        "eligible_dividends_paid":
            {"title": "Eligible dividends paid this year (designated under s.89(14))",
              "type": "money", "source": {"kind": "manual_entry"}},
        "grip_closing": {"title": "GRIP closing balance (carryforward to next year)",
                            "type": "money",
                            "source": {"kind": "computed",
                                        "formula": "non_neg(line('grip_opening') + line('grip_addition') - line('eligible_dividends_paid'))"}},
        "max_eligible_dividend_payable":
            {"title": "Max eligible dividends a CCPC can designate this year",
              "type": "money",
              "source": {"kind": "computed",
                          "formula": "line('grip_opening') + line('grip_addition')",
                          "comment": "Cap on eligible-dividend designation; excess = excess eligible dividend → 20% Part III.1 penalty (s.185.2)."}},
    },
}
w("schedule_53_t2", sch53)


# ===== Schedule 54 — LRIP balance (for non-CCPCs) =====
sch54 = {
    "form_code": "Schedule_54_T2",
    "title": "Low Rate Income Pool (LRIP) Calculation",
    "form_type": "schedule",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "notes": "ITA s.89(1) LRIP definition for non-CCPCs. Must pay LRIP out as non-eligible before any eligible dividend.",
    "lines": {
        "lrip_opening":  {"title": "LRIP balance — opening", "type": "money", "source": {"kind": "manual_entry"}},
        "lrip_additions": {"title": "Additions during year (low-rate income, certain dividends from foreign affiliates)",
                              "type": "money", "source": {"kind": "manual_entry"}},
        "non_eligible_dividends_paid":
            {"title": "Non-eligible dividends paid this year",
              "type": "money", "source": {"kind": "manual_entry"}},
        "lrip_closing":  {"title": "LRIP closing balance",
                              "type": "money",
                              "source": {"kind": "computed",
                                          "formula": "non_neg(line('lrip_opening') + line('lrip_additions') - line('non_eligible_dividends_paid'))"}},
    },
}
w("schedule_54_t2", sch54)


# ===== Capital Dividend Account (CDA) tracking =====
cda = {
    "form_code": "T2054",
    "title": "Election for Capital Dividend (Form T2054 + CDA worksheet)",
    "form_type": "election",
    "feeds_form": "T2",
    "applicable_years": list(range(2018, 2027)),
    "notes": "ITA s.83(2) — CCPC can elect that a dividend it pays is a 'capital dividend' (tax-free to shareholder). Source: tax-free portion of capital gains, life insurance proceeds, capital dividends received, etc.",
    "lines": {
        "cda_opening":   {"title": "CDA balance — opening", "type": "money", "source": {"kind": "manual_entry"}},
        "cda_additions_capital_gains": {"title": "Tax-free portion of net capital gains (50% of net realized capital gains)",
                                         "type": "money", "source": {"kind": "manual_entry"}},
        "cda_additions_life_insurance": {"title": "Tax-free portion of life insurance proceeds (death benefit minus ACB)",
                                          "type": "money", "source": {"kind": "manual_entry"}},
        "capital_dividends_paid":
            {"title": "Capital dividends paid this year (s.83(2) election)",
              "type": "money", "source": {"kind": "manual_entry"}},
        "cda_closing":   {"title": "CDA closing balance",
                              "type": "money",
                              "source": {"kind": "computed",
                                          "formula": "non_neg(line('cda_opening') + line('cda_additions_capital_gains') + line('cda_additions_life_insurance') - line('capital_dividends_paid'))"}},
    },
}
w("t2054", cda)


print("\nT2 dividend pool schedules written.")
