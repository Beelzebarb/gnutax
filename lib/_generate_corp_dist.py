"""Generate corporate dist files from lib/forms_corp/ to dist_corp/.

Strict isolation from personal: this script ONLY touches lib/forms_corp/ +
dist_corp/. Personal lib/forms/ is never read or written.

Same shape as _generate_dist.py but corp-only. No slips_lib (corporations
don't get slips). Optional legal_basis_corp.json (separate from personal).

Usage:
    python lib/_generate_corp_dist.py                  # all years
    python lib/_generate_corp_dist.py --year 2025
    python lib/_generate_corp_dist.py --year 2025 --form T2
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "lib"
SRC = LIB / "forms_corp"
DIST = ROOT / "data" / "corp"


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def resolve_source(source: dict, rates: dict) -> dict:
    """Inline rate references; passthrough source as-is otherwise.

    Corp formulas should already use the canonical DSL syntax; we don't
    rewrite them here. Just attach a snapshot of the relevant rates.
    """
    return dict(source)


def generate_form(form_code: str, year: int, declarative: dict, rates: dict) -> dict:
    out = {
        "form_code": form_code,
        "title": declarative.get("title"),
        "form_type": declarative.get("form_type"),
        "tax_year": year,
        "rates_snapshot": {
            "t2_corporate": rates.get("t2_corporate"),
            "federal_brackets": rates.get("federal", {}).get("tax_brackets"),
            "provinces_t2": (rates.get("t2_corporate", {}) or {}).get("provinces", {}),
        },
        "structure": declarative.get("structure"),
        "lines": {},
    }
    for line_num, line_info in (declarative.get("lines") or {}).items():
        line = dict(line_info)
        if "source" in line:
            line["source"] = resolve_source(line["source"], rates)
        out["lines"][line_num] = line
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=None)
    ap.add_argument("--form", default=None)
    args = ap.parse_args()

    if not SRC.exists():
        print(f"No source dir: {SRC}")
        return 1

    forms = list(SRC.glob("*.declarative.json"))
    rates_files = sorted((ROOT / "data" / "rates").glob("*.json"))
    years_to_build = [args.year] if args.year else [int(p.stem) for p in rates_files]

    forms_to_build = []
    for f in forms:
        try:
            decl_quick = json.loads(f.read_text(encoding="utf-8"))
            code = decl_quick.get("form_code") or f.stem.replace(".declarative", "")
        except Exception:
            code = f.stem.replace(".declarative", "")
        if args.form and code.lower() != args.form.lower():
            continue
        forms_to_build.append((code, f))

    written = 0
    for year in years_to_build:
        rates_path = ROOT / "data" / "rates" / f"{year}.json"
        if not rates_path.exists():
            continue
        rates = load(rates_path)
        for code, decl_path in forms_to_build:
            decl = load(decl_path)
            if year not in decl.get("applicable_years", []):
                continue
            out = generate_form(code, year, decl, rates)
            target = DIST / str(year) / f"{code}.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
            written += 1

    print(f"Generated {written} corp dist files in {DIST}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
