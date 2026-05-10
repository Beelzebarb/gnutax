"""Convert remaining T1 scaffold lines to sensible defaults so the engine
treats them as 0 unless explicitly populated.

Strategy:
  - 1-25 + 125, 132, 136, 138, 205: noise from extraction (Schedule sub-lines / legacy 3-digit refs).
    Tag as info_only since they're not real T1 lines.
  - Specific manual-entry lines: clear case-by-case.
  - from_form lines: known feeders.
"""
import json
from pathlib import Path

T1_PATH = Path(__file__).resolve().parents[2] / "lib" / "forms" / "t1.declarative.json"
d = json.loads(T1_PATH.read_text(encoding="utf-8"))

# Lines that are extraction noise — not real T1 lines, mark info_only
NOISE_LINES = ["1", "5", "8", "9", "17", "18", "19", "20", "21", "22", "23", "24", "25",
                "125", "129", "132", "136", "138", "144", "145", "205"]

# Specific source upgrades for the remaining real scaffolds
UPGRADES = {
    "11701": {"source": {"kind": "manual_entry"}, "title": "UCCB amount designated to a dependant"},
    "20810": {"source": {"kind": "manual_entry"}, "title": "Pooled registered pension plan (PRPP) employer contributions"},
    "21700": {"source": {"kind": "manual_entry"}, "title": "Allowable business investment loss"},
    "24901": {"source": {"kind": "manual_entry"}, "title": "Additional security options deduction"},
    "25395": {"source": {"kind": "from_form", "form": "T657"}, "title": "Capital gains deduction for qualifying business transfer"},
    "30499": {"source": {"kind": "from_form", "form": "Schedule_5"}, "title": "Canada caregiver amount for infirm children under 18 (subtotal box)"},
    "31215": {"source": {"kind": "computed",
                          "formula": "non_neg(slip_sum('T4', 56) * rates.qpip.rate_self_employed)",
                          "comment": "PPIP self-employment portion — applies if QC."},
              "title": "PPIP premiums payable on self-employment income",
              "eligibility": {"province": "QC"}},
    "40424": {"source": {"kind": "from_form", "form": "T1206"}, "title": "Federal tax on split income (TOSI)"},
    "40427": {"source": {"kind": "manual_entry"}, "title": "Minimum tax carryover"},
    "40500": {"source": {"kind": "manual_entry"}, "title": "Federal foreign tax credit"},
    "41400": {"source": {"kind": "manual_entry"}, "title": "Labour-sponsored funds tax credit"},
    "41500": {"source": {"kind": "slip_sum", "slip": "RC210", "box": "10"}, "title": "Advance Canada workers benefit (CWB)"},
    "41800": {"source": {"kind": "manual_entry"}, "title": "Special taxes (Part X.X / X.X1 / X.X2 / X.X3 / X.X4)"},
    "42120": {"source": {"kind": "from_form", "form": "Schedule_13"}, "title": "EI premiums payable on self-employment"},
    "43800": {"source": {"kind": "manual_entry", "comment": "QC residents only"}, "title": "Tax transfer for residents of Quebec"},
    "46900": {"source": {"kind": "manual_entry"}, "title": "Eligible educator school supply tax credit"},
}

# Apply
upgraded = 0
removed = 0
for ln in NOISE_LINES:
    if ln in d["lines"]:
        d["lines"][ln]["source"] = {"kind": "info_only", "reason": "extracted from sub-page; not a real T1 line"}
        removed += 1

for ln, patch in UPGRADES.items():
    if ln in d["lines"]:
        line_info = d["lines"][ln]
        line_info.update(patch)
        upgraded += 1

# Recount
src_kinds = {}
for info in d["lines"].values():
    kind = (info.get("source") or {}).get("kind", "unknown")
    src_kinds[kind] = src_kinds.get(kind, 0) + 1

T1_PATH.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Marked {removed} noise lines as info_only")
print(f"Upgraded {upgraded} scaffolds with concrete sources")
print(f"Final source kinds: {src_kinds}")
