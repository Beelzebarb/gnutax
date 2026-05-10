"""Print every line in the 'deductions' section and what value it would contribute."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import Engine

scenario = json.loads(
    (ROOT / "tests" / "scenarios" / "01_simple_t4_ontario.json").read_text(encoding="utf-8")
)

eng = Engine(year=2025)
result = eng.compute(scenario)

t1 = eng.forms["T1"]
for section in ["non_refundable_credits", "deductions"]:
    print(f"\nAll T1 lines in section {section!r}:")
    total = 0
    for ln, info in t1["lines"].items():
        if info.get("section") != section:
            continue
        src_kind = (info.get("source") or {}).get("kind")
        elig = info.get("eligibility")
        val = result._compute_line("T1", ln)
        contrib = val if src_kind != "computed" else "(skipped, computed)"
        elig_str = f" elig={elig}" if elig else ""
        print(f"  {ln:<7} kind={src_kind:<14} val={val}  contrib={contrib}{elig_str}")
        if src_kind != "computed":
            total += val
    print(f"  Manual sum: {total}")
print()
print(f"line(15000) = {result._compute_line('T1', '15000')}")
print(f"line(23400) = {result._compute_line('T1', '23400')}")
print(f"line(23500) = {result._compute_line('T1', '23500')}")
print(f"line(23600) = {result._compute_line('T1', '23600')}")
print()
print("Warnings:")
for w in result.warnings:
    print(f"  ! {w}")
