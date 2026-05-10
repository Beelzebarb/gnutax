"""Wire `lib/legal_basis_provincial.json` into compiled data/personal/ provincial forms.

Each Form_428_<PROV>.json line gets its `legal_basis.provincial` populated
with the matched citation (statute name + section + heading). Existing
`legal_basis` dict (federal ITA section) is preserved.

Run this AFTER `lib/_generate_dist.py` (which builds data/personal/{year}/*.json).
Idempotent — safe to re-run.

Usage:
    python lib/_wire_legal_basis_into_dist.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "data" / "personal"


def main():
    provincial_path = ROOT / "lib" / "legal_basis_provincial.json"
    if not provincial_path.exists():
        print(f"missing {provincial_path}")
        return 1
    data = json.loads(provincial_path.read_text(encoding="utf-8"))
    by_province = data.get("by_province", {})

    if not DIST.exists():
        print(f"missing {DIST} — run lib/_generate_dist.py first")
        return 1

    total_lines_updated = 0
    total_files_updated = 0

    for year_dir in sorted(DIST.iterdir()):
        if not year_dir.is_dir() or not year_dir.name.isdigit():
            continue
        # Case-insensitive glob: dist files are lowercase form_428_on.json
        # but engine resolves them as FORM_428_ON. Match either.
        for form_file in list(year_dir.glob("form_428_*.json")) + \
                         list(year_dir.glob("FORM_428_*.json")):
            # Extract province from filename: form_428_on.json -> ON
            prov = form_file.stem.replace("form_428_", "").replace("FORM_428_", "").upper()
            citations = by_province.get(prov, {})
            if not citations:
                continue

            form_data = json.loads(form_file.read_text(encoding="utf-8"))
            lines = form_data.get("lines") or {}
            updated_lines = 0

            for line_num, citation in citations.items():
                ln = lines.get(str(line_num))
                if not ln:
                    continue

                # Build the provincial citation string
                section = citation.get("cited_section", "")
                heading = citation.get("cited_heading", "")
                source = citation.get("source", "")
                provincial_str = f"{source} s.{section}" if section else source
                if heading:
                    provincial_str += f" — {heading}"

                # Merge into existing legal_basis (preserve federal data)
                existing = ln.get("legal_basis")
                if isinstance(existing, dict):
                    existing.setdefault("provincial", provincial_str)
                    existing.setdefault("provincial_source", source)
                    existing.setdefault("provincial_section", section)
                    existing.setdefault("provincial_heading", heading)
                    existing.setdefault("provincial_match_method",
                                          "auto-suggested keyword overlap (verify)")
                else:
                    ln["legal_basis"] = {
                        "primary": existing if isinstance(existing, str) else None,
                        "provincial": provincial_str,
                        "provincial_source": source,
                        "provincial_section": section,
                        "provincial_heading": heading,
                        "provincial_match_method":
                            "auto-suggested keyword overlap (verify)",
                    }
                updated_lines += 1

            if updated_lines:
                form_file.write_text(
                    json.dumps(form_data, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                total_lines_updated += updated_lines
                total_files_updated += 1
                print(f"  {year_dir.name}/{form_file.name}: +{updated_lines} citations")

    print()
    print(f"Updated {total_files_updated} files, {total_lines_updated} lines total")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
