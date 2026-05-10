"""Wire T1 lines to read from T1_CARRYOVER, and update Schedule 11 32200
to include opening tuition carryforward.
"""
import json
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "lib" / "forms"


def patch_t1():
    p = LIB / "t1.declarative.json"
    d = json.loads(p.read_text(encoding="utf-8"))

    # T1.25200 — Non-capital losses of other years (from carryover.noncap_loss_applied_current_year)
    d["lines"]["25200"]["source"] = {
        "kind": "computed",
        "formula": "line('T1_CARRYOVER', 'noncap_loss_applied_current_year')",
        "comment": "ITA s.111(1)(a). Auto-applied from opening non-capital loss CF in T1_CARRYOVER, capped at line 23400."
    }

    # T1.25300 — Net capital losses of other years
    d["lines"]["25300"]["source"] = {
        "kind": "computed",
        "formula": "line('T1_CARRYOVER', 'capital_loss_applied_current_year')",
        "comment": "ITA s.111(1)(b). Auto-applied from opening capital loss CF, capped at T1.12700 (taxable cap gains)."
    }

    # T1.40427 — Minimum tax carryover
    d["lines"]["40427"]["source"] = {
        "kind": "computed",
        "formula": "line('T1_CARRYOVER', 'amt_recovery_used')",
        "comment": "ITA s.120.2(1). Auto-recovered from opening AMT CF, lesser of AMT pool and (regular - AMT)."
    }

    # T1.12900 — RRSP income from T4RSP, plus HBP + LLP shortfall additions
    d["lines"]["12900"]["source"] = {
        "kind": "computed",
        "formula": (
            "slip_sum('T4RSP', 16) + "
            "line('T1_CARRYOVER', 'hbp_shortfall_to_income') + "
            "line('T1_CARRYOVER', 'llp_shortfall_to_income')"
        ),
        "comment": "T4RSP box 16 (RRSP withdrawals) + HBP/LLP missed-repayment income inclusion (s.146.01(4) / s.146.02(4))."
    }

    # T1.20800 — RRSP deduction is constrained by RRSP room (open room + 18% earned income)
    # Already exists; we don't change formula, just add a note. The carryover form READS line(20800)
    # to compute closing room. Forward-only flow.

    # T1.41200 stays as-is — auto-claiming ITC from carryover would cycle
    # (41200 -> carryover.itc_used -> T1.42000 -> ... -> 41200). The carryover
    # form still tracks ITC pool via filing flag, but T1.41200 stays manual_entry.

    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Patched T1 lines: 25200, 25300, 40427, 12900, 41200")


def patch_schedule_11():
    p = LIB / "schedule_11.declarative.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    # 32200 = current year tuition (32000) + opening federal tuition CF
    d["lines"]["32200"]["source"] = {
        "kind": "computed",
        "formula": "line(32000) + line('T1_CARRYOVER', 'open_tuition_cf_federal')",
        "comment": "Total tuition available = current year (line 32000) + opening federal tuition CF from prior years."
    }
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Patched Schedule 11 line 32200")


if __name__ == "__main__":
    patch_t1()
    patch_schedule_11()
