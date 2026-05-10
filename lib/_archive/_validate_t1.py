"""Validate the generated data/personal/2025/t1.json by sampling key lines."""
import json
from pathlib import Path

p = Path(__file__).resolve().parents[2] / "dist" / "2025" / "t1.json"
d = json.loads(p.read_text(encoding="utf-8"))

print("=" * 70)
print(f"Form: {d['form_code']} - {d['title']}")
print(f"Tax year: {d['tax_year']}")
print(f"Total lines: {len(d['lines'])}")
print("=" * 70)

print("\n>>> rates_snapshot (federal_brackets):")
for b in d["rates_snapshot"]["federal_brackets"]:
    print(f"     {b['rate']*100:>5.1f}%  ${b['lower']:>9,}  ->  {b['upper'] if b['upper'] else 'inf'}")

print("\n>>> CPP rates (2025):")
print("    ", d["rates_snapshot"]["cpp"])

print("\n>>> Sample line: 10100 (Employment income)")
l = d["lines"]["10100"]
print(f"    title: {l['title']}")
print(f"    source.kind: {l['source']['kind']}")
print(f"    box info: {l['source'].get('box_info')}")
print(f"    description: {l.get('description', {}).get('summary', '')[:300]}...")

print("\n>>> Sample line: 30000 (Basic personal amount) — should resolve to a $value")
l = d["lines"]["30000"]
print(f"    source: {json.dumps(l['source'], indent=4)}")

print("\n>>> Sample line: 23600 (Net income) — should have a formula")
l = d["lines"]["23600"]
print(f"    source: {json.dumps(l['source'], indent=4)}")

print("\n>>> Sample line: 40400 (Federal tax) — should reference tax brackets")
l = d["lines"]["40400"]
print(f"    source: {json.dumps(l['source'], indent=4)}")

print("\n>>> Sample line: 12000 (Dividends) — should have multi-component slip sum")
l = d["lines"]["12000"]
print(f"    source: {json.dumps(l['source'], indent=4)}")
