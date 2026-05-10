"""For each scenario with suspect overrides, strip the override and compare
engine's auto-computed value against what the override said.

Outcomes:
  MATCH:  engine produces same value — override was redundant.
  DIFFER: engine differs from override — REAL BUG (one of them is wrong).

DIFFER cases must be hand-investigated.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import Engine  # noqa: E402

SCENARIOS = ROOT / "tests" / "scenarios"
LIB_FORMS = ROOT / "lib" / "forms"


# Same legitimate set as audit_no_overrides
LEGITIMATE = {
    ("T1", "20800"), ("T1", "34900"),
    ("Schedule_9", "donations_total_current_year"),
    ("Schedule_3", "19700"), ("Schedule_3", "13200"), ("Schedule_3", "15500"),
    ("T1", "41800"), ("T2125", "9946"), ("T1", "40424"), ("T1", "24900"),
    ("T1", "25400"),
}
# T2 corporate inputs (legitimate manual entry — no slips for corps)
LEGITIMATE.update({(f, l) for f in {
    "T2", "Schedule_8_T2", "Schedule_7_T2", "Schedule_53_T2", "Schedule_54_T2",
    "Schedule_89_T2", "T2054"} for l in [
    "300", "320", "331", "332", "335", "340", "350", "352", "311", "313", "325",
    "400", "405", "410", "415", "440", "299", "360",
    "uccc_class_8", "additions_class_8", "uccc_class_53", "cca_claimed_class_8",
    "investment_income_canadian", "investment_income_foreign",
    "taxable_capital_gains", "less_business_income",
    "grip_opening", "eligible_dividends_paid",
    "lrip_opening", "lrip_additions", "non_eligible_dividends_paid",
    "erdtoh_opening", "nerdtoh_opening", "part_iv_eligible",
    "dividends_paid_eligible", "dividends_paid_other",
    "cda_opening", "cda_additions_capital_gains", "cda_additions_life_insurance",
    "capital_dividends_paid",
]})
LEGITIMATE.update({("T3", f) for f in ["trust_type", "06", "23"]})
# NR4 non-resident s.217 — income categorization requires expert handling
LEGITIMATE.update({("T1", l) for l in ["11400", "11500"]})


def load_form_kind(form_name: str, line_num: str) -> str:
    for cand in LIB_FORMS.glob("*.declarative.json"):
        d = json.loads(cand.read_text(encoding="utf-8"))
        if d.get("form_code", "").upper() == form_name.upper():
            info = d.get("lines", {}).get(str(line_num), {})
            return info.get("source", {}).get("kind", "unknown")
    return "unknown"


def main():
    print("=" * 78)
    print("Strip-and-compare audit — DIFFER cases are real bugs")
    print("=" * 78)

    matches = []
    differs = []

    for s in sorted(SCENARIOS.glob("*.json")):
        sc = json.loads(s.read_text(encoding="utf-8"))
        manual = sc.get("manual") or {}
        if not manual:
            continue

        # Find suspect overrides
        suspects = []
        for form, lines in manual.items():
            for ln, val in (lines or {}).items():
                if (form, ln) in LEGITIMATE:
                    continue
                kind = load_form_kind(form, ln)
                if kind in {"computed", "from_form", "slip_sum"}:
                    suspects.append((form, ln, val, kind))

        if not suspects:
            continue

        # Strip suspects from a copy of the scenario, recompute
        sc_stripped = json.loads(s.read_text(encoding="utf-8"))
        for form, ln, val, kind in suspects:
            sc_stripped["manual"][form].pop(ln, None)

        try:
            year = sc_stripped.get("year", 2025)
            eng = Engine(year=year)
            r = eng.compute(sc_stripped)
            for form, ln, val, kind in suspects:
                actual = r._compute_line(form, str(ln))
                expected = float(val)
                diff = abs(actual - expected)
                if diff < 0.50:
                    matches.append((s.name, form, ln, expected, actual))
                else:
                    differs.append((s.name, form, ln, expected, actual, diff, kind))
        except Exception as e:
            differs.append((s.name, "ERROR", "", 0, 0, 0, str(e)))

    print()
    print(f"--- MATCH ({len(matches)}) — overrides were redundant ---")
    for n, f, l, e, a in matches:
        print(f"  {n}: {f}.{l} expected {e}, engine got {a:.2f}")

    print()
    print(f"--- DIFFER ({len(differs)}) — REAL BUGS or wrong overrides ---")
    for n, f, l, e, a, d, k in differs:
        print(f"  {n}: {f}.{l} ({k!r}) override={e}, engine={a:.2f}, diff=${d:.2f}")

    print()
    print(f"Summary: {len(matches)} redundant, {len(differs)} mismatches.")
    return 0 if not differs else 1


if __name__ == "__main__":
    sys.exit(main())
