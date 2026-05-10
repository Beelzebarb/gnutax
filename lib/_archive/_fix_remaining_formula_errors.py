"""Patch the remaining formula errors found by debug_full_pipeline.py.

Replace pseudo-code formulas with either valid DSL or scaffold.
"""
import json
from pathlib import Path

LIB = Path(__file__).resolve().parents[2] / "lib" / "forms"


def patch(form_filename: str, fixes: dict) -> None:
    p = LIB / form_filename
    if not p.exists():
        return
    d = json.loads(p.read_text(encoding="utf-8"))
    changed = 0
    for ln, new_source in fixes.items():
        info = d["lines"].get(ln)
        if not info:
            continue
        info["source"] = new_source
        changed += 1
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  {form_filename}: patched {changed} lines")


def patch_meta(form_filename: str, line_meta: dict) -> None:
    """Patch top-level line attributes (eligibility, comment, etc.) without overwriting source."""
    p = LIB / form_filename
    if not p.exists():
        return
    d = json.loads(p.read_text(encoding="utf-8"))
    changed = 0
    for ln, attrs in line_meta.items():
        info = d["lines"].get(ln)
        if not info:
            continue
        for k, v in attrs.items():
            info[k] = v
        changed += 1
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  {form_filename}: patched meta on {changed} lines")


# T1 fixes
patch("t1.declarative.json", {
    "44000": {"kind": "computed",
                "formula": "line(42000) * 0.165",
                "comment": "QC abatement per ITA s.120(2): 16.5% of basic federal tax (line 42000). Auto-gated by eligibility {province: 'QC'} on the line definition."},
    "45200": {"kind": "manual_entry",
                "comment": "Refundable medical expense supplement — needs medical_total + family_net_income inputs"},
    "45350": {"kind": "manual_entry",
                "comment": "Canada training credit — claim from accumulated CTC balance, max 50% of eligible tuition"},
})

# Schedule 3 — formulas are correct in _build_schedules.py source; no patch needed.

# Schedule 8
patch("schedule_8.declarative.json", {
    "31000": {"kind": "manual_entry",
                "comment": "CPP self-employment contribution — calculated based on net business income"},
    "22215": {"kind": "manual_entry",
                "comment": "Enhanced CPP/QPP deduction — sum of T4 box 16 enhanced portion"},
})

# Schedule 11
patch("schedule_11.declarative.json", {
    "32200": {"kind": "computed",
                "formula": "line(32000)",
                "comment": "Total tuition + carry-forward (carry-forward not yet wired)"},
    "32300": {"kind": "manual_entry",
                "feeds_t1_line": "32300",
                "comment": "Tuition claimed — limited by taxable income; user enters amount"},
})

# Schedule 12
patch("schedule_12.declarative.json", {
    "45355": {"kind": "computed",
                "formula": "min(line('qualifying_expenses'), 50000) * 0.15",
                "feeds_t1_line": "45355"},
})

# Eligibility gates and slip auto-fills
patch_meta("t1.declarative.json", {
    "44000": {"eligibility": {"province": "QC"}},
    # Security options deduction (s.110(1)(d) / (d.1)) auto-fills from T4 box 39 + T4 box 41
    "24900": {},
})

# Auto-fill T1.24900 from T4 box 39 (s.110(1)(d) ½ deduction) + box 41 (s.110(1)(d.1) CCPC ½)
patch("t1.declarative.json", {
    "24900": {"kind": "computed",
                 "formula": "slip_sum('T4', 39) + slip_sum('T4', 41)",
                 "comment": "Security options deductions — T4 box 39 = s.110(1)(d) public co. ½ deduction; box 41 = s.110(1)(d.1) CCPC ½ deduction held 2+ yrs."},

    # T1.22215 — enhanced CPP/QPP deduction (s.20(1)(s)).
    # Three components:
    #   1. T4 box 16 enhanced portion: box_16 × (1.0/5.95) — the 1% enhanced
    #      slice of the 5.95% total CPP1 rate. Phase-in completed 2023.
    #   2. T4 box 17 enhanced portion: same ratio for QPP.
    #   3. T4 box 16A (CPP2): ENTIRE amount. CPP2 (4% on YMPE-YAMPE band) is
    #      treated as fully enhanced — no base portion, no credit on line 30800.
    #   4. T4 box 17A (QPP2): ENTIRE amount, same as 16A for QC residents.
    "22215": {"kind": "computed",
                 "formula": "(slip_sum('T4', 16) + slip_sum('T4', 17)) * (1.0 / 5.95) + slip_sum('T4', '16A') + slip_sum('T4', '17A')",
                 "comment": "Enhanced CPP/QPP deduction (ITA s.20(1)(s)). Box 16/17 × 1/5.95 (CPP1 enhanced portion) + full box 16A/17A (CPP2 — entirely enhanced)."},

    # T1.30800 — BASE CPP/QPP contributions through employment.
    # Only the BASE portion (4.95% of pensionable earnings) qualifies as a
    # nonref tax credit. The enhanced portion (1.0%) is deductible separately
    # on line 22215 above. So box 16 × (4.95/5.95) ≈ 0.831933.
    "30800": {"kind": "computed",
                 "formula": "(slip_sum('T4', 16) + slip_sum('T4', 17)) * (4.95 / 5.95)",
                 "comment": "Base CPP/QPP contribution credit base. T4 box 16/17 × (4.95/5.95). The enhanced 1.0% portion goes to line 22215 as a deduction, not a credit."},
})

print("Done.")
