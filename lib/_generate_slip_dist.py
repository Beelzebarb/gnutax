"""Generate per-slip dist files: data/personal/{year}/slips/{slip}.json

Each slip dist has:
  - code, title
  - tax_year (slips don't index by rate but year captures any year-specific changes)
  - boxes: { number: { title, description, destination_t1_lines: [...] } }
  - codes: { number: { ... } }   (T4 codes 30-49, T4A codes 016-099, etc.)
  - source_guides: list of guide codes used
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "lib"
DIST = ROOT / "data" / "personal"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=None)
    args = ap.parse_args()

    slips_lib = json.loads((LIB / "slips.json").read_text(encoding="utf-8"))
    slips = slips_lib.get("slips", {})

    rates_files = sorted((ROOT / "data" / "rates").glob("*.json"))
    years = [args.year] if args.year else [int(p.stem) for p in rates_files]

    written = 0
    for year in years:
        target_dir = DIST / str(year) / "slips"
        target_dir.mkdir(parents=True, exist_ok=True)
        for slip_code, sd in slips.items():
            out = {
                "slip_code": slip_code,
                "title": sd.get("title", ""),
                "tax_year": year,
                "source": sd.get("source"),
                "source_guides": sd.get("guides", []),
                "boxes": sd.get("boxes", {}),
                "codes": sd.get("codes", {}),
                "summary_lines": sd.get("summary_lines", []),
            }
            target = target_dir / f"{slip_code.lower().replace('(', '').replace(')', '')}.json"
            target.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
            written += 1
    print(f"Wrote {written} slip dist files (years={years}, slips/year={len(slips)})")
    return 0


if __name__ == "__main__":
    main()
