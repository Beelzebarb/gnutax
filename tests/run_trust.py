"""Run trust (T3) regression scenarios from tests/scenarios_trust/.

Engine loads dist_trust/. Strict isolation.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import Engine  # noqa: E402

SCENARIOS_DIR = ROOT / "tests" / "scenarios_trust"
DIST_TRUST = ROOT / "data" / "trust"


def run_one(path: Path):
    sc = json.loads(path.read_text(encoding="utf-8"))
    name = sc.get("name", path.stem)
    year = sc.get("year", 2025)
    expected = sc.get("expected", {})
    tol_cents = sc.get("tolerance_cents", 1)

    eng = Engine(year=year, dist_dir=DIST_TRUST)
    result = eng.compute(sc)

    failures = []
    checked = 0
    for form_code, line_dict in expected.items():
        for line_num, exp in line_dict.items():
            actual = result._compute_line(form_code, str(line_num))
            checked += 1
            diff = abs(float(actual) - float(exp))
            if diff > tol_cents / 100:
                failures.append((form_code, line_num, exp, actual, round(diff, 2)))
    return (not failures, name, checked, failures, list(result.warnings))


def main():
    scenarios = sorted(SCENARIOS_DIR.glob("*.json"))
    if not scenarios:
        print(f"No trust scenarios under {SCENARIOS_DIR}")
        return 1
    total_pass, total_fail = 0, 0
    for s in scenarios:
        ok, name, n, fails, warns = run_one(s)
        marker = "PASS" if ok else "FAIL"
        print(f"[{marker}] {name}  ({n} assertions)")
        for form, ln, exp, actual, d in fails[:10]:
            print(f"    {form}.{ln}: expected {exp}, got {actual:.2f}, diff ${d}")
        if ok:
            total_pass += 1
        else:
            total_fail += 1
    print()
    print(f"=== Trust: {total_pass} passed, {total_fail} failed ===")
    return 0 if total_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
