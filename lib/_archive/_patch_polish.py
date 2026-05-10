"""Phase 12 polish patches:

1. T1.44800 CPP overpayment ceiling enforcement
2. T1.45000 EI overpayment ceiling enforcement
3. Schedule_9 charitable 75%-of-NI cap enforcement
4. T1.30300/30400 mutual exclusion (filer chooses one or the other)
5. Auto-proration cascade (extend personal_credit_proration to 30100/30300/30400/31600)
"""
import json
from pathlib import Path

LIB = Path(__file__).resolve().parents[2] / "lib" / "forms"


def patch_t1():
    p = LIB / "t1.declarative.json"
    d = json.loads(p.read_text(encoding="utf-8"))

    # ----- 44800 CPP overpayment -----
    d["lines"]["44800"]["source"] = {
        "kind": "computed",
        "formula": (
            "non_neg(slip_sum('T4', 16) + slip_sum('T4', 17) - "
            "rates.cpp.max_contribution_employee)"
        ),
        "comment": (
            "ITA s.118.7. Refund of CPP/QPP contributions in excess of max for the year. "
            "T4 box 16/17 is total contribution (5.95% / 6.40%); refund excess over "
            "max_contribution_employee ($4,034.10 for 2025)."
        )
    }

    # ----- 45000 EI overpayment -----
    d["lines"]["45000"]["source"] = {
        "kind": "computed",
        "formula": (
            "non_neg(slip_sum('T4', 18) - "
            "if_else(filing('province') == 'QC', "
            "rates.ei.quebec.max_premium_employee, "
            "rates.ei.federal.max_premium_employee))"
        ),
        "comment": (
            "ITA s.118.7. Refund of EI premiums in excess of max for the year. "
            "Federal max $1,077.48 (2025), QC max $860.67 (2025)."
        )
    }

    # ----- 30300 / 30400 mutual exclusion -----
    # Per ITA s.118(1)(a) (spouse) and s.118(1)(b) (eligible dependant), a filer
    # can claim ONE OR THE OTHER, not both. Single-with-eligible-dependant takes
    # eligible dependant. Married/common-law takes spouse. The eligibility predicates
    # already encode this (30300: married/common_law; 30400: has_eligible_dependant)
    # but the engine doesn't enforce mutual exclusion explicitly — both compute if
    # both predicates true. Add a tighter eligibility on 30400 and a wrapper on 30300.

    # Wrap 30300 source so it returns 0 when has_eligible_dependant is true (filer chose 30400).
    # Keep eligibility as-is.
    cur_30300 = d["lines"]["30300"]
    cur_30300["source"] = {
        "kind": "computed",
        "formula": (
            "if_else(filing('claim_eligible_dependant_instead'), 0, "
            "line('Schedule_5', 30300))"
        ),
        "comment": (
            "ITA s.118(1)(a). Spouse credit. Mutually exclusive with eligible dependant credit "
            "(s.118(1)(b)) — filer with `claim_eligible_dependant_instead: true` defers to 30400."
        )
    }

    # Wrap 30400 — only available if NOT married, OR married filer chose to claim it instead.
    cur_30400 = d["lines"]["30400"]
    cur_30400["source"] = {
        "kind": "computed",
        "formula": (
            "if_else(filing('marital_status') == 'married' or "
            "filing('marital_status') == 'common_law', "
            "if_else(filing('claim_eligible_dependant_instead'), "
            "line('Schedule_5', 30400), 0), "
            "line('Schedule_5', 30400))"
        ),
        "comment": (
            "ITA s.118(1)(b). Eligible dependant credit. Married/common-law filers must "
            "elect via filing flag `claim_eligible_dependant_instead: true` to claim this "
            "instead of the spouse credit."
        )
    }

    # ----- Auto-proration cascade -----
    # Extend personal_credit_proration to 30100, 30300, 30400, 31600
    # by wrapping each formula in × proration_factor.
    proration_mult = (
        "if_else(filing('personal_credit_proration') > 0, "
        "filing('personal_credit_proration'), 1.0)"
    )

    # 30100 — wrap existing phase_out
    d["lines"]["30100"]["source"] = {
        "kind": "computed",
        "formula": (
            f"phase_out(indexed('age_amount'), line(23600), 45522, 0.15) * {proration_mult}"
        ),
        "comment": (
            "ITA s.118(2). Age 65+. Phase-out 15% above $45,522 net income. "
            "Multiplied by personal_credit_proration (default 1.0) for newcomers/bankruptcy."
        )
    }

    # 30300 — already wrapped for mutual exclusion; add proration around the result
    d["lines"]["30300"]["source"]["formula"] = (
        f"({d['lines']['30300']['source']['formula']}) * {proration_mult}"
    )

    # 30400 — same
    d["lines"]["30400"]["source"]["formula"] = (
        f"({d['lines']['30400']['source']['formula']}) * {proration_mult}"
    )

    # 31600 — wrap rate_lookup result
    d["lines"]["31600"]["source"] = {
        "kind": "computed",
        "formula": f"indexed('disability_amount') * {proration_mult}",
        "comment": (
            "ITA s.118.3. Disability amount (self), prorated for newcomers/bankruptcy "
            "via personal_credit_proration."
        )
    }

    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Patched T1: 44800, 45000, 30300, 30400, 30100, 31600")


def patch_schedule_9():
    p = LIB / "schedule_9.declarative.json"
    d = json.loads(p.read_text(encoding="utf-8"))

    # ----- Charitable 75% NI cap -----
    # Find line 34000 and cap it at min(donations, 0.75 * line('T1', 23600))
    if "34000" in d["lines"]:
        cur = d["lines"]["34000"]
        old_formula = cur.get("source", {}).get("formula", "filing('donations_total_current_year')")
        cur["source"] = {
            "kind": "computed",
            "formula": (
                f"min({old_formula}, line('T1', 23600) * 0.75)"
            ),
            "comment": (
                "ITA s.118.1(1) total charitable gifts cap: 75% of net income. "
                "Excess can be carried forward 5 years."
            )
        }
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
        print("Patched Schedule_9 line 34000: 75%-of-NI cap enforced")
    else:
        # Schedule 9 may use a different anchor; show what we have
        print(f"Schedule_9 lines: {list(d['lines'].keys())}")


if __name__ == "__main__":
    patch_t1()
    patch_schedule_9()
