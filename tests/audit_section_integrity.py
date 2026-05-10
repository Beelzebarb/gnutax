"""Section integrity audit — catches the line-11905 class of bug.

The bug: a line tagged `section: income` (or any section that gets summed via
`sum_section('income')`) was a SUB-LINE of another income line — its value was
already inside the parent's amount. The engine added both, so total income
came out double.

This audit finds every line where:
  1. It's tagged section: <X>
  2. Its formula references another line ALSO tagged section: <X>
  3. AND the parent line's formula references the same source slip/box

That structural pattern means the child is a subset of the parent's amount and
shouldn't be in the same section (it should be `info_only`).

Also flags:
  - Title contains "of which", "included in", "breakdown" but section is income/deductions
  - Two lines reading the same slip+box where one is the "total" and the other a sub-categorization
  - Component lists where the same slip+box appears in two different lines'
    component arrays AND both are tagged section: income

Run via:  python tests/audit_section_integrity.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DIST = ROOT / "data" / "personal"
LIB_FORMS = ROOT / "lib" / "forms"


# Sections whose lines are SUMMED into a totaling line.
# Other sections (taxable_income, tax, non_refundable_credits) are usually
# OK because their totals are explicit subtractions / specific picks.
SUMMED_SECTIONS = {"income", "deductions", "taxable_deductions"}

# Heuristic title flags — these strongly suggest "this is a sub-disclosure"
SUBSET_TITLE_FLAGS = ["of which", "included in", "subset of", "breakdown",
                      "(part of", "portion of"]


def extract_slip_box_refs(formula: str) -> set[tuple[str, str]]:
    """Find all slip_sum('TYPE', 'BOX') references in a formula string."""
    refs = set()
    if not isinstance(formula, str):
        return refs
    for m in re.finditer(r"slip_sum\(['\"]([^'\"]+)['\"]\s*,\s*['\"]?([^'\")]+?)['\"]?\)", formula):
        refs.add((m.group(1).strip(), m.group(2).strip()))
    return refs


def extract_line_refs(formula: str) -> set[str]:
    """Find all line('NAME') or line(NAME) references in a formula string."""
    refs = set()
    if not isinstance(formula, str):
        return refs
    # line('TEXT') / line("TEXT")
    for m in re.finditer(r"line\(\s*['\"]([^'\"]+)['\"]", formula):
        refs.add(m.group(1).strip())
    # line(12345) — bare numeric
    for m in re.finditer(r"line\(\s*(\d{3,5})\s*[,)]", formula):
        refs.add(m.group(1).strip())
    return refs


def get_components_slip_refs(source: dict) -> set[tuple[str, str]]:
    """For source.components-style entries, return all slip+box pairs."""
    refs = set()
    for c in source.get("components", []) or []:
        if c.get("kind") == "slip_sum":
            slip = str(c.get("slip", ""))
            box = str(c.get("box", ""))
            if slip and box:
                refs.add((slip, box))
    return refs


def audit_form(form_path: Path) -> list[str]:
    """Return list of issue strings for a single form."""
    issues = []
    d = json.loads(form_path.read_text(encoding="utf-8"))
    form_code = d.get("form_code", form_path.stem)
    lines = d.get("lines") or {}

    # Build per-section indices
    section_lines: dict[str, list[str]] = {}
    line_slip_refs: dict[str, set[tuple[str, str]]] = {}
    for ln, info in lines.items():
        section = info.get("section")
        if not section:
            continue
        section_lines.setdefault(section, []).append(ln)
        # Collect slip refs from this line's source
        src = info.get("source") or {}
        formula = src.get("formula") or ""
        refs = extract_slip_box_refs(formula) | get_components_slip_refs(src)
        # slip_sum kind directly
        if src.get("kind") == "slip_sum":
            refs.add((str(src.get("slip", "")), str(src.get("box", ""))))
        line_slip_refs[ln] = refs

    # Check 1: subset titles in summed sections
    for ln, info in lines.items():
        section = info.get("section")
        if section not in SUMMED_SECTIONS:
            continue
        title = (info.get("title") or "").lower()
        for flag in SUBSET_TITLE_FLAGS:
            if flag in title:
                issues.append(
                    f"{form_code}.{ln}: section={section} title contains '{flag}' "
                    f"— likely info-only sub-disclosure, double-count risk. Title: {info.get('title')!r}"
                )
                break

    # Check 2: same (slip, box) referenced by 2+ lines in the same summed section
    for section, lns in section_lines.items():
        if section not in SUMMED_SECTIONS:
            continue
        # invert: slip+box -> [lines]
        slip_to_lines: dict[tuple[str, str], list[str]] = {}
        for ln in lns:
            for ref in line_slip_refs.get(ln, set()):
                if ref[0] and ref[1]:
                    slip_to_lines.setdefault(ref, []).append(ln)
        for (slip, box), referencing_lines in slip_to_lines.items():
            if len(referencing_lines) > 1:
                issues.append(
                    f"{form_code}: slip {slip} box {box} referenced by lines "
                    f"{referencing_lines} all in section={section!r} — "
                    f"will double-count when section is summed."
                )

    # Check 3: line A's formula references line B and BOTH are in same summed section
    for section, lns in section_lines.items():
        if section not in SUMMED_SECTIONS:
            continue
        section_set = set(lns)
        for ln in lns:
            info = lines.get(ln) or {}
            src = info.get("source") or {}
            formula = src.get("formula") or ""
            refs = extract_line_refs(formula)
            for ref in refs:
                if ref in section_set and ref != ln:
                    issues.append(
                        f"{form_code}.{ln}: formula references line {ref} which "
                        f"is in same section ({section!r}) — section sum would double-count."
                    )

    return issues


def main():
    print("=" * 70)
    print("Section integrity audit — checking for line-11905-class bugs")
    print("=" * 70)

    total_issues = 0
    forms = sorted(LIB_FORMS.glob("*.declarative.json"))
    for form_path in forms:
        issues = audit_form(form_path)
        if issues:
            print(f"\n[{len(issues)} issue(s)] {form_path.name}:")
            for i in issues:
                print(f"  ! {i}")
            total_issues += len(issues)

    print()
    print("=" * 70)
    if total_issues == 0:
        print("PASS — 0 section-integrity issues across all forms.")
    else:
        print(f"FAIL — {total_issues} section-integrity issue(s) found.")
    print("=" * 70)
    return 0 if total_issues == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
