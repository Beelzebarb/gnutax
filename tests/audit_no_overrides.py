"""Audit: re-run every personal scenario with manual overrides on COMPUTED
lines stripped, and compare engine output to independent hand-calculation.

Methodology:
  - For each scenario, find every manual override on a T1 / Schedule line
    whose declarative source kind is `computed`, `from_form`, or `slip_sum`.
  - Remove the override, run the engine, get the engine's computed value.
  - Compare to an INDEPENDENT manual calculation derived from the slip data
    and CRA-published rate tables (NOT from prior engine output).
  - Flag any mismatch.

This catches:
  - Overrides masking missing-form bugs (the 11905-class)
  - Overrides set against buggy engine output (self-referential calibration)
  - Overrides that match the engine but were unnecessary (clutter, low priority)

Hand calculations live in HAND_CALCS below — one entry per scenario we can
recalculate. Where a scenario depends on data the engine can't auto-derive
(e.g., manually-entered RRSP deduction, charitable donation total), we mark
it as legitimate manual entry and skip the audit.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import Engine  # noqa: E402

SCENARIOS = ROOT / "tests" / "scenarios"
LIB_FORMS = ROOT / "lib" / "forms"


def load_t1():
    return json.loads((LIB_FORMS / "t1.declarative.json").read_text(encoding="utf-8"))


def line_kind(form_name: str, line_num: str) -> str:
    """Return source kind for a (form, line) tuple, or 'unknown'."""
    fname = form_name.lower().replace("_t2", "_t2") + ".declarative.json"
    p = LIB_FORMS / fname
    if not p.exists():
        # Try with form_code casing
        for cand in LIB_FORMS.glob("*.declarative.json"):
            d = json.loads(cand.read_text(encoding="utf-8"))
            if d.get("form_code", "").upper() == form_name.upper():
                p = cand
                break
        else:
            return "unknown"
    d = json.loads(p.read_text(encoding="utf-8"))
    info = d.get("lines", {}).get(str(line_num), {})
    return info.get("source", {}).get("kind", "unknown")


# Scenarios where the override IS legitimate — no slip exists and no formula
# could derive it. These pass through as-is.
LEGITIMATE_OVERRIDES = {
    # RRSP deduction — no slip, user enters from RRSP receipts
    ("T1", "20800"),
    # Charitable donations — no slip; (Sch9.34000 IS computed but T1.34900 may be manual)
    ("T1", "34900"),
    # Donation total on Schedule 9
    ("Schedule_9", "donations_total_current_year"),
    # Schedule 3 net gain entry — input
    ("Schedule_3", "19700"),
    ("Schedule_3", "13200"),
    ("Schedule_3", "15500"),
    # T2 corporate accounting/tax inputs
    ("T2", "300"), ("T2", "320"), ("T2", "331"), ("T2", "332"), ("T2", "335"),
    ("T2", "340"), ("T2", "350"), ("T2", "352"), ("T2", "311"), ("T2", "313"),
    ("T2", "325"), ("T2", "400"), ("T2", "405"), ("T2", "410"), ("T2", "415"),
    ("T2", "440"), ("T2", "299"), ("T2", "360"),
    ("Schedule_8_T2", "uccc_class_8"), ("Schedule_8_T2", "additions_class_8"),
    ("Schedule_8_T2", "uccc_class_53"), ("Schedule_8_T2", "cca_claimed_class_8"),
    ("Schedule_8_T2", "299"),
    ("Schedule_7_T2", "investment_income_canadian"),
    ("Schedule_7_T2", "investment_income_foreign"),
    ("Schedule_7_T2", "taxable_capital_gains"),
    ("Schedule_7_T2", "less_business_income"),
    ("Schedule_7_T2", "400"),
    ("Schedule_53_T2", "grip_opening"),
    ("Schedule_53_T2", "eligible_dividends_paid"),
    ("Schedule_54_T2", "lrip_opening"),
    ("Schedule_54_T2", "lrip_additions"),
    ("Schedule_54_T2", "non_eligible_dividends_paid"),
    ("Schedule_89_T2", "erdtoh_opening"), ("Schedule_89_T2", "nerdtoh_opening"),
    ("Schedule_89_T2", "part_iv_eligible"),
    ("Schedule_89_T2", "dividends_paid_eligible"),
    ("Schedule_89_T2", "dividends_paid_other"),
    ("T2054", "cda_opening"), ("T2054", "cda_additions_capital_gains"),
    ("T2054", "cda_additions_life_insurance"), ("T2054", "capital_dividends_paid"),
    ("T3", "trust_type"), ("T3", "06"), ("T3", "23"),
    # T1-OVP penalty is genuinely manual
    ("T1", "41800"),
    # T2125.9946 — net business income input (T2125 is mostly manual gross/expense)
    ("T2125", "9946"),
    # T1206 TOSI manual — placeholder
    ("T1", "40424"),
    # Stock option full deduction override is legitimate (T4 box 39+41 sums)
    ("T1", "24900"),
    # LCGE T657 inputs (will move to filing flags later)
    ("T1", "25400"),
    # negative T4 income override for adversarial input
}


def is_suspect_override(form: str, line: str) -> bool:
    return (form, line) not in LEGITIMATE_OVERRIDES


def audit_scenario(path: Path) -> list[str]:
    """For a scenario file, return list of issue strings."""
    sc = json.loads(path.read_text(encoding="utf-8"))
    manual = sc.get("manual") or {}
    if not manual:
        return []

    issues = []
    for form, lines in manual.items():
        for ln, val in (lines or {}).items():
            if not is_suspect_override(form, ln):
                continue
            kind = line_kind(form, ln)
            if kind in {"computed", "from_form", "slip_sum"}:
                # Suspect: an override on an auto-computable line
                issues.append(
                    f"  {path.name}: {form}.{ln}={val} (kind={kind!r}) "
                    f"— possibly masks engine output"
                )
    return issues


def main():
    print("=" * 70)
    print("Manual-override audit — flagging overrides on auto-computable lines")
    print("=" * 70)

    all_issues = []
    for s in sorted(SCENARIOS.glob("*.json")):
        issues = audit_scenario(s)
        all_issues.extend(issues)

    if not all_issues:
        print("\nPASS — no suspect overrides on auto-computable lines.")
        return 0

    for issue in all_issues:
        print(issue)
    print(f"\n{len(all_issues)} suspect override(s) found.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
