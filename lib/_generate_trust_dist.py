"""Generate trust dist files from lib/forms_trust/ to dist_trust/.

Strict isolation. Personal/corp untouched.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "lib"
SRC = LIB / "forms_trust"
DIST = ROOT / "data" / "trust"


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def generate_form(form_code: str, year: int, declarative: dict, rates: dict) -> dict:
    out = {
        "form_code": form_code,
        "title": declarative.get("title"),
        "form_type": declarative.get("form_type"),
        "tax_year": year,
        "rates_snapshot": {
            "federal_brackets": rates.get("federal", {}).get("tax_brackets"),
            "federal_credit_rate": rates.get("federal", {}).get("non_refundable_credit_rate"),
            "trust_flat_rate": 0.33,
        },
        "structure": declarative.get("structure"),
        "lines": {},
    }
    for line_num, line_info in (declarative.get("lines") or {}).items():
        out["lines"][line_num] = dict(line_info)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=None)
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

    print(f"Generated {written} trust dist files in {DIST}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
