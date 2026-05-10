"""Debug the simple scenario by printing each computed line."""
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

# Compute key lines and trace what depends on what
key_lines = ["10100", "15000", "20600", "20700", "20800", "21200", "22100", "23300",
              "23400", "23500", "23600", "25700", "26000", "30000", "30800", "31200",
              "31260", "33500", "33800", "40400", "41700", "42000", "43500", "43700",
              "48200", "48400"]
for ln in key_lines:
    v = result._compute_line("T1", ln)
    info = eng.forms["T1"]["lines"].get(ln, {})
    src_kind = (info.get("source") or {}).get("kind", "?")
    section = info.get("section") or "(none)"
    print(f"  T1 line {ln:<7} section={section:<28} kind={src_kind:<14} value={v}")

print("\nWarnings:")
for w in result.warnings[:30]:
    print(f"  ! {w}")
