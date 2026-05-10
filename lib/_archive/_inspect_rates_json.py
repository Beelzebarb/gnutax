"""Inspect the rates JSON to understand the per-entity-per-year content format."""
import json
from pathlib import Path

data = json.loads(Path(__file__).resolve().parents[2] / "lib" / "_raw_income_tax_rates.json".read_text(encoding="utf-8"))
elements = data["properties"]["elements"]

print("=== All elements ===")
for k, v in elements.items():
    title = v.get("title", "")
    years = sorted([int(y) for y in v.get("variations", {}).keys() if y.isdigit()])
    print(f"  {k:<30} title={title:<25} years={years[:3]}..{years[-3:] if len(years)>=3 else years}  count={len(years)}")

print()
print("=== Sample: federalRates 2025 ===")
fr = elements["federalRates"]
print(f"  type: {fr.get(':type')}")
v = fr["variations"].get("2025")
if v:
    print(f"  variations[2025] keys: {list(v.keys())}")
    print(f"  value[:1500]:")
    val = v.get("value", "")
    print(val[:1500])

print()
print("=== Sample: ontario 2025 ===")
on = elements.get("ontario", {})
v = on.get("variations", {}).get("2025")
if v:
    print(f"  type: {on.get(':type')}")
    print(f"  value[:1500]:")
    print(v.get("value", "")[:1500])
