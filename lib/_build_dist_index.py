"""Build dist/_index.json — top-level pointer to every form-x-year file we've generated."""
import json
from pathlib import Path

DIST = Path(__file__).resolve().parents[1] / "dist"

index = {
    "meta": {
        "what_this_is": "Master pointer index for every (year, form) artifact in data/personal/. Grab one of these to use that form for that tax year — fully self-contained.",
    },
    "by_year": {},
}

for year_folder in sorted(DIST.iterdir()):
    if not year_folder.is_dir():
        continue
    year_entry = {
        "year": year_folder.name,
        "forms": [],
        "slips": [],
    }
    for f in sorted(year_folder.glob("*.json")):
        if f.is_file():
            year_entry["forms"].append({
                "code": f.stem.upper(),
                "path": f"data/personal/{year_folder.name}/{f.name}",
                "size_kb": round(f.stat().st_size / 1024, 1),
            })
    slips_dir = year_folder / "slips"
    if slips_dir.exists():
        for f in sorted(slips_dir.glob("*.json")):
            year_entry["slips"].append({
                "code": f.stem.upper().replace(".JSON", ""),
                "path": f"data/personal/{year_folder.name}/slips/{f.name}",
                "size_kb": round(f.stat().st_size / 1024, 1),
            })
    index["by_year"][year_folder.name] = year_entry

(DIST / "_index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")

# print summary
total_forms = sum(len(y["forms"]) for y in index["by_year"].values())
total_slips = sum(len(y["slips"]) for y in index["by_year"].values())
print(f"Years covered:  {len(index['by_year'])}")
print(f"Form files:     {total_forms}")
print(f"Slip files:     {total_slips}")
print(f"Total dist files: {total_forms + total_slips}")
print()
print("=== Per year ===")
for year, info in index["by_year"].items():
    forms = ", ".join(f["code"] for f in info["forms"])
    print(f"  {year}: forms=[{forms}]  slips={len(info['slips'])}")
