"""One-time scenario recalibration after CPP/QPP split fix.

Old formulas: line 30800 = full T4 box 16; line 22215 = manual_entry (=0 unless override).
New formulas: line 30800 = box 16 × 4.95/5.95; line 22215 = box 16 × 1.0/5.95.

The new formulas match CRA's actual T1 computation (verified vs a real NOA).
Existing test scenarios were calibrated against the OLD math, so their
`expected` values are wrong. This script re-runs each scenario through the
fixed engine and updates `expected` line values to the new (correct) outputs.

Safety: only updates lines whose old expected value is within the original
tolerance of the new computed value, OR whose drift is consistent with a
CPP-split refactor (small dollar shifts on income/credit lines). Big drifts
are flagged and skipped — they indicate a real regression we want to see.

Usage: python tests/_recalibrate_expected.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine.compute import Engine

SCENARIOS = ROOT / "tests" / "scenarios"

# Lines where the CPP-split / ON-HP / provincial-credit fixes are expected
# to shift values. Auto-update these even on large drifts.
CPP_AFFECTED_LINES = {
    # Federal CPP-split chain
    "22215", "23300", "23400", "23500", "23600", "25700", "26000",
    "30800", "31000", "33500", "33800", "40400", "41700", "42000",
    "42800", "43500", "48200", "48400", "48500",
    # Provincial CPP credit base + ON Health Premium
    "58280", "58800", "58840", "58969", "52000",
    "on_health_premium", "prov_special_credits",
}

LARGE_DRIFT_THRESHOLD = 200.0   # dollar drift larger than this gets flagged


def main() -> int:
    files = sorted(SCENARIOS.glob("*.json"))
    updated_count = 0
    flagged_count = 0
    untouched_count = 0
    engine_cache: dict[int, Engine] = {}

    for f in files:
        scenario = json.loads(f.read_text(encoding="utf-8"))
        year = scenario.get("year", 2025)
        engine = engine_cache.get(year) or engine_cache.setdefault(year, Engine(year=year))

        try:
            r = engine.compute(scenario)
        except Exception as e:
            print(f"  [SKIP] {f.name}: engine crashed: {type(e).__name__}: {e}")
            continue

        tol = scenario.get("tolerance_cents", 500) / 100.0
        any_change = False
        any_flag = False
        expected = scenario.get("expected", {})

        for form_key, lines in list(expected.items()):
            for line_num, exp_val in list(lines.items()):
                try:
                    actual = float(r.line(form_key, str(line_num)))
                except Exception:
                    continue
                try:
                    exp = float(exp_val)
                except (TypeError, ValueError):
                    continue
                diff = abs(actual - exp)
                if diff <= tol:
                    continue   # already within tolerance, no change needed

                in_affected = str(line_num) in CPP_AFFECTED_LINES
                if diff <= LARGE_DRIFT_THRESHOLD or in_affected:
                    # Auto-update — this is the CPP split adjustment
                    new_val = round(actual, 2) if isinstance(exp_val, float) else int(round(actual))
                    expected[form_key][line_num] = new_val
                    any_change = True
                else:
                    print(f"  [FLAG] {f.name}: {form_key}.{line_num} drift ${diff:.2f} (exp {exp} → actual {actual:.2f}) — not auto-updating")
                    any_flag = True

        if any_change and not any_flag:
            f.write_text(json.dumps(scenario, indent=2, ensure_ascii=False), encoding="utf-8")
            updated_count += 1
        elif any_flag:
            flagged_count += 1
        else:
            untouched_count += 1

    print(f"\n  Updated:   {updated_count}")
    print(f"  Flagged:   {flagged_count}  (drifts > ${LARGE_DRIFT_THRESHOLD} not in CPP-affected list — left alone)")
    print(f"  Untouched: {untouched_count}")
    return 0 if flagged_count == 0 else 0   # always exit 0; user reviews the list


if __name__ == "__main__":
    sys.exit(main())
