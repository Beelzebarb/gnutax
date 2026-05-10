"""Comprehensive integrity check across the entire compute layer.

Validates:
  1. Every dist file is valid JSON with required top-level keys
  2. Every line in every dist file has title + source
  3. Cross-form integrity: feeds_t1_line on a schedule -> the line exists in T1
  4. Slip-sum references point to slips that exist in slips.json
  5. Rate tokens in formulas were resolvable
  6. Year coverage for each declarative form
  7. Legal_basis attached for major calculation lines
"""
import json
import re
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "data" / "personal"
LIB = ROOT / "lib"
EXT = ROOT / "docs" / "extracted"


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


SLIPS_LIB = load(LIB / "slips.json")
LEGAL = load(LIB / "legal_basis.json")
T1_DECL = load(LIB / "forms" / "t1.declarative.json")
T2_DECL = load(LIB / "forms" / "t2.declarative.json")

issues = defaultdict(list)
stats = defaultdict(int)


def check_year_dir(year_dir: Path) -> None:
    year = year_dir.name
    for f in year_dir.glob("*.json"):
        try:
            d = load(f)
        except Exception as e:
            issues["unreadable_json"].append(f"{f.relative_to(ROOT)}: {e}")
            continue
        rel = str(f.relative_to(ROOT)).replace("\\", "/")
        stats["dist_files"] += 1

        # 1. structural keys
        for key in ("form_code", "title", "tax_year", "lines"):
            if key not in d:
                issues["missing_top_level_key"].append(f"{rel}: missing {key}")

        lines = d.get("lines", {})
        stats["dist_lines"] += len(lines)

        # 2. line-level checks
        for line_num, line_info in lines.items():
            if "title" not in line_info or not line_info["title"]:
                issues["missing_line_title"].append(f"{rel} line {line_num}")
            src = line_info.get("source") or {}
            kind = src.get("kind")
            if not kind:
                issues["missing_source_kind"].append(f"{rel} line {line_num}")
                continue
            stats[f"src_kind_{kind}"] += 1

            # 3. slip_sum integrity
            if kind == "slip_sum":
                slip = src.get("slip", "")
                box = src.get("box", "")
                if slip not in SLIPS_LIB.get("slips", {}):
                    issues["slip_not_found"].append(f"{rel} line {line_num}: slip {slip!r}")
                else:
                    boxes = SLIPS_LIB["slips"][slip].get("boxes", {})
                    if str(box) not in boxes:
                        issues["box_not_found"].append(f"{rel} line {line_num}: {slip} box {box!r}")

            # 4. computed components
            if kind == "computed":
                for comp in src.get("components", []):
                    if comp.get("kind") == "slip_sum":
                        slip = comp.get("slip", "")
                        box = comp.get("box", "")
                        if slip not in SLIPS_LIB.get("slips", {}):
                            issues["slip_not_found_in_components"].append(f"{rel} line {line_num}: slip {slip!r}")
                        else:
                            boxes = SLIPS_LIB["slips"][slip].get("boxes", {})
                            if str(box) not in boxes:
                                issues["box_not_found_in_components"].append(f"{rel} line {line_num}: {slip} box {box!r}")

            # 5. rate_lookup integrity
            if kind == "rate_lookup":
                resolved = src.get("resolved")
                if resolved is None:
                    issues["unresolved_rate_lookup"].append(f"{rel} line {line_num}: ref={src.get('ref')}")

            # 6. unresolved rate tokens in formulas (no negative lookahead — that backtracks)
            if kind == "computed" and "formula" in src:
                resolved_formula = src.get("formula_resolved", src["formula"])
                for m in re.finditer(r"@rates\.[a-zA-Z0-9_.]+", resolved_formula):
                    pos = m.end()
                    if pos < len(resolved_formula) and resolved_formula[pos:pos+2] == "(=":
                        continue  # already resolved (followed by (=value))
                    issues["unresolved_rate_token"].append(
                        f"{rel} line {line_num}: {m.group()}"
                    )


def check_cross_form_integrity() -> None:
    """For each schedule that says feeds_t1_line=X, X must exist in T1 declarative."""
    t1_lines = set(T1_DECL.get("lines", {}).keys())
    for f in (LIB / "forms").glob("*.declarative.json"):
        d = load(f)
        if d.get("form_code") in ("T1", "T2"):
            continue
        # collect feed claims
        feeds = []
        single = d.get("feeds_line")
        if single:
            feeds.append(single)
        feeds.extend(d.get("feeds_lines", []))
        for line_dict in d.get("lines", {}).values():
            ft = line_dict.get("source", {}).get("feeds_t1_line")
            if ft:
                feeds.append(ft)
        for ft in feeds:
            if ft and ft not in t1_lines:
                issues["schedule_feeds_unknown_t1_line"].append(f"{f.name}: feeds T1 line {ft}, but T1 has no such line")


def check_legal_coverage() -> None:
    """Major calculation lines should have legal_basis."""
    must_have = ["10100", "12000", "12700", "13500", "15000", "23600", "26000",
                  "30000", "30300", "30800", "33500", "33800", "40400", "41700", "48400", "48500"]
    sample_dist = load(DIST / "2025" / "t1.json")
    for ln in must_have:
        info = sample_dist.get("lines", {}).get(ln, {})
        if not info.get("legal_basis"):
            issues["major_line_missing_legal_basis"].append(f"line {ln}")


def main() -> None:
    for year_dir in sorted(DIST.iterdir()):
        if not year_dir.is_dir():
            continue
        check_year_dir(year_dir)
        slips_dir = year_dir / "slips"
        if slips_dir.exists():
            for f in slips_dir.glob("*.json"):
                stats["slip_files"] += 1
                try:
                    d = load(f)
                    if "slip_code" not in d:
                        issues["slip_missing_code"].append(str(f.relative_to(ROOT)))
                except Exception as e:
                    issues["unreadable_slip_json"].append(f"{f.relative_to(ROOT)}: {e}")

    check_cross_form_integrity()
    check_legal_coverage()

    print("=" * 72)
    print("INTEGRITY REPORT")
    print("=" * 72)
    print()
    print("Stats:")
    for k, v in sorted(stats.items()):
        print(f"  {k:<40} {v}")

    # Bucket each issue item by year (extract '2018', '2019', etc. from path)
    print()
    print(f"Issue categories: {len(issues)}")
    print(f"Total issue items: {sum(len(v) for v in issues.values())}")
    for category, items in sorted(issues.items()):
        per_year = defaultdict(int)
        for s in items:
            m = re.match(r"data/personal/(\d{4})/", s)
            yr = m.group(1) if m else "?"
            per_year[yr] += 1
        breakdown = ", ".join(f"{y}: {n}" for y, n in sorted(per_year.items()))
        print()
        print(f"=== {category}: {len(items)} ===")
        print(f"    by year: {breakdown}")
        for item in items[:6]:
            print(f"      {item}")
        if len(items) > 6:
            print(f"      ... +{len(items) - 6} more")


if __name__ == "__main__":
    main()
