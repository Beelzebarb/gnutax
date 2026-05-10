"""See what the engine actually computes for the full federal + provincial pipeline
on the simple ON $50k scenario, so we can write accurate assertions in scenario 9."""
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

# Report key federal AND provincial values
key = [
    ("T1", "26000", "Taxable income"),
    ("T1", "33500", "Total non-ref credits"),
    ("T1", "33800", "Federal non-ref credit value"),
    ("T1", "40400", "Federal tax"),
    ("T1", "41700", "Net federal tax"),
    ("T1", "42000", "Net fed tax (after surtax)"),
    ("T1", "42100", "CPP self-emp payable"),
    ("T1", "42200", "Social benefits repayment"),
    ("T1", "42800", "Provincial tax"),
    ("T1", "43500", "Total payable"),
    ("T1", "43700", "Income tax deducted"),
    ("T1", "48200", "Total credits"),
    ("T1", "48400", "Refund"),
    ("T1", "48500", "Balance owing"),
    ("Form_428_ON", "50990", "ON tax on taxable income"),
    ("Form_428_ON", "58040", "ON BPA"),
    ("Form_428_ON", "58280", "ON CPP credit"),
    ("Form_428_ON", "58305", "ON EI credit"),
    ("Form_428_ON", "58800", "ON credit subtotal"),
    ("Form_428_ON", "58969", "ON credit value"),
    ("Form_428_ON", "52000", "ON tax after credits"),
    ("Form_428_ON", "42800", "ON tax (feeds T1.42800)"),
]
for f, ln, desc in key:
    v = result._compute_line(f, ln)
    print(f"  {f:<14}.{ln:<6}  {desc:<32}  {v}")

print()
print("Warnings:")
for w in result.warnings[:20]:
    print(f"  ! {w}")
