"""Show every integrity issue for year 2025 only, to focus on real bugs."""
import json
import re
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "data" / "personal" / "2025"
LIB = ROOT / "lib"

SLIPS = json.loads((LIB / "slips.json").read_text(encoding="utf-8"))


def load(p): return json.loads(p.read_text(encoding="utf-8"))


for f in sorted(DIST.glob("*.json")):
    d = load(f)
    rel = f.name
    issues = []
    for line_num, info in d.get("lines", {}).items():
        src = info.get("source") or {}
        kind = src.get("kind")
        if not kind:
            issues.append(f"line {line_num}: missing source kind, title='{info.get('title', '')[:60]}'")
            continue
        if kind == "rate_lookup" and src.get("resolved") is None:
            issues.append(f"line {line_num} ({info.get('title', '')[:50]}): rate_lookup unresolved ref={src.get('ref')}")
        if kind == "computed" and "formula" in src:
            for m in re.finditer(r"@rates\.[a-zA-Z0-9_.]+", src.get("formula_resolved", src["formula"])):
                pos = m.end()
                rf = src.get("formula_resolved", src["formula"])
                if pos < len(rf) and rf[pos:pos+2] == "(=":
                    continue
                issues.append(f"line {line_num} ({info.get('title', '')[:40]}): unresolved token {m.group()}")
    if issues:
        print(f"\n=== {rel} ({len(issues)} issues) ===")
        for i in issues[:8]:
            print(f"  {i}")
        if len(issues) > 8:
            print(f"  ... +{len(issues) - 8} more")
