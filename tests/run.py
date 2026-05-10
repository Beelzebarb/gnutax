"""Run all test scenarios under tests/scenarios/, asserting computed lines
match expected values within tolerance.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import Engine, Scenario  # noqa: E402

SCENARIOS_DIR = ROOT / "tests" / "scenarios"


def run_one(path: Path) -> tuple[bool, dict]:
    sc = json.loads(path.read_text(encoding="utf-8"))
    name = sc.get("name", path.stem)
    year = sc.get("year", 2025)
    expected = sc.get("expected", {})
    tol_cents = sc.get("tolerance_cents", 100)

    eng = Engine(year=year)
    result = eng.compute(sc)

    failures = []
    checked = 0
    for form_code, line_dict in expected.items():
        for line_num, exp in line_dict.items():
            actual = result._compute_line(form_code, str(line_num))
            checked += 1
            diff = abs(float(actual) - float(exp))
            if diff > tol_cents / 100:
                failures.append({
                    "form": form_code, "line": line_num,
                    "expected": exp, "actual": actual,
                    "diff_dollars": round(diff, 2),
                })
    # Optional: verify state_out (multi-year carryover closing balances)
    expected_state_out = sc.get("expected_state_out") or {}
    if expected_state_out:
        actual_state = result.state_out()
        for key, exp in expected_state_out.items():
            checked += 1
            actual = actual_state.get(key, 0)
            diff = abs(float(actual) - float(exp))
            if diff > tol_cents / 100:
                failures.append({
                    "form": "state_out", "line": key,
                    "expected": exp, "actual": actual,
                    "diff_dollars": round(diff, 2),
                })
    return (not failures, {
        "name": name, "path": str(path),
        "checked": checked, "failures": failures,
        "warnings": list(result.warnings),
    })


def main() -> int:
    scenarios = sorted(SCENARIOS_DIR.glob("*.json"))
    if not scenarios:
        print(f"No scenarios under {SCENARIOS_DIR}")
        return 1
    total_pass, total_fail = 0, 0
    for s in scenarios:
        ok, report = run_one(s)
        marker = "PASS" if ok else "FAIL"
        print(f"[{marker}] {report['name']}  ({report['checked']} assertions)")
        if not ok:
            total_fail += 1
            for f in report["failures"][:10]:
                print(f"    {f['form']}.{f['line']}: expected {f['expected']}, got {f['actual']}, diff ${f['diff_dollars']}")
            if len(report["failures"]) > 10:
                print(f"    ... +{len(report['failures']) - 10} more failures")
        else:
            total_pass += 1
        if report["warnings"]:
            print(f"    {len(report['warnings'])} warnings (showing 5):")
            for w in report["warnings"][:5]:
                print(f"      ! {w}")
    print()
    print(f"=== {total_pass} passed, {total_fail} failed ===")
    return 0 if total_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
