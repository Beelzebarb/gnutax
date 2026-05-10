"""List every line still tagged source.kind=='scaffold' in T1 + Form 428 ON declaratives."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "lib" / "forms"
for path in [LIB / "t1.declarative.json", LIB / "form_428_on.declarative.json"]:
    d = json.loads(path.read_text(encoding="utf-8"))
    print(f"\n=== {path.name} ===")
    scaffolds = []
    for ln, info in d["lines"].items():
        kind = (info.get("source") or {}).get("kind")
        if kind == "scaffold":
            scaffolds.append((ln, info.get("title", "")))
    print(f"{len(scaffolds)} scaffold lines:")
    for ln, title in scaffolds:
        print(f"  {ln:<8} {title[:80]}")
