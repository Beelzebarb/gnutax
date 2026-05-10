"""Parse the four Alberta tax law PDFs (Alberta King's Printer consolidations)
into lib/law/ab_act.json — same JSON shape as ita.json / other provincial acts.

Inputs (local PDFs in docs/law/ab/):
  - Alberta_Personal_Income_Tax_Act.pdf (the principal act, 92 pages)
  - Alberta_Personal_Income_Tax_Withholding_Regulation.pdf
  - Alberta_Affordability_Program_Regulation.pdf
  - Alberta_Bonus_Program_Regulation.pdf  (Attraction Bonus Program)

Output:
  - lib/law/ab_act.json     (full sections with text excerpts, regulation indicator)
  - update lib/law/_section_index.json with "AB s.X" / "AB Reg s.X" entries

Run: python lib/_parse_ab_act.py
"""
from __future__ import annotations

import json
import re
from io import BytesIO
from pathlib import Path

import pypdf

ROOT = Path(__file__).resolve().parents[1]
AB_DIR = ROOT / "docs" / "law" / "ab"
LIB_LAW = ROOT / "lib" / "law"


SOURCES = [
    {"file": "Alberta_Personal_Income_Tax_Act.pdf",
     "title": "Alberta Personal Income Tax Act",
     "kind": "act",
     "key_prefix": "AB",                  # Citation: "AB s.4" etc.
     "extract_year": "2000 (R.S.A. ch. A-30)"},
    {"file": "Alberta_Personal_Income_Tax_Withholding_Regulation.pdf",
     "title": "Personal Income Tax Withholding Regulation",
     "kind": "regulation",
     "key_prefix": "AB Reg 34/2001",
     "extract_year": "Alberta Regulation 34/2001"},
    {"file": "Alberta_Affordability_Program_Regulation.pdf",
     "title": "Alberta Affordability Program Regulation",
     "kind": "regulation",
     "key_prefix": "AB Reg 268/2022",
     "extract_year": "Alberta Regulation 268/2022"},
    {"file": "Alberta_Bonus_Program_Regulation.pdf",
     "title": "Attraction Bonus Program Regulation",
     "kind": "regulation",
     "key_prefix": "AB Reg 95/2024",
     "extract_year": "Alberta Regulation 95/2024"},
]


# --- text extraction helpers ---

def extract_text(pdf_path: Path) -> str:
    r = pypdf.PdfReader(str(pdf_path))
    chunks: list[str] = []
    # Skip cover (page 1) and copyright (page 2). Real content starts at page 3.
    for i, page in enumerate(r.pages):
        if i < 2:
            continue
        try:
            t = page.extract_text() or ""
        except Exception:
            t = ""
        chunks.append(t)
    text = "\n".join(chunks)
    text = re.sub(r"\s+", " ", text)
    return text


# Match Alberta sections. Format observed:
#   "1 Definitions"  "2 Application"  "3 Liability for tax"  "3.1 Liability for income tax re qualifying environmental trust"
# These appear both in the Table of Contents AND as actual section headings.
# Section numbers go up to ~95 (Bonus Program Reg references s.35.091).
SECTION_RE = re.compile(
    r"\s(\d{1,3}(?:\.\d{1,3}){0,2})\s+([A-Z][A-Za-z][^\d]{8,150})"
)


def parse_sections(text: str, key_prefix: str) -> list[dict]:
    sections: list[dict] = []
    seen: set[str] = set()
    matches = list(SECTION_RE.finditer(text))
    for i, m in enumerate(matches):
        sec_num = m.group(1).rstrip(".")
        # Skip implausible section numbers
        if len(sec_num) > 8:
            continue
        try:
            n = int(sec_num.split(".")[0])
        except ValueError:
            continue
        if n < 1 or n > 200:
            continue
        # Dedupe — first occurrence (in TOC) usually has the heading; keep that
        if sec_num in seen:
            continue
        seen.add(sec_num)

        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else min(start + 2000, len(text))
        section_text = text[start:end].strip()

        # Marginal note = first 80-200 chars after the section number
        first_break = re.search(r"\.\s|\(\d+\)", section_text[len(sec_num):])
        if first_break:
            marginal = section_text[len(sec_num):len(sec_num) + first_break.start()].strip()
        else:
            marginal = section_text[len(sec_num):len(sec_num) + 120].strip()
        if len(marginal) > 200:
            marginal = marginal[:200]

        excerpt = section_text[:600].strip()

        # Detect subsections like "(1)", "(2)", etc.
        subsections = []
        for sm in re.finditer(r"\((\d+|[a-z])\)\s+([A-Z][^()]{5,80})", section_text):
            subsections.append({
                "kind": "Subsection",
                "label": f"({sm.group(1)})",
                "marginal_note": None,
                "text_excerpt": sm.group(2)[:200].strip(),
            })
            if len(subsections) >= 30:
                break

        sections.append({
            "kind": "Section",
            "section_number": sec_num,
            "heading": None,
            "marginal_note": marginal,
            "subsections": subsections,
            "text_excerpt": excerpt,
            "part_path": [],
            "key": f"{key_prefix} s.{sec_num}",
        })
    return sections


def main() -> None:
    all_acts = []
    all_index_entries: dict[str, dict] = {}

    for spec in SOURCES:
        pdf_path = AB_DIR / spec["file"]
        if not pdf_path.exists():
            print(f"  MISSING: {pdf_path}")
            continue
        print(f"\n=== {spec['title']} ===")
        text = extract_text(pdf_path)
        sections = parse_sections(text, spec["key_prefix"])
        print(f"  {pdf_path.name}: {len(sections)} sections parsed")
        all_acts.append({
            "title": spec["title"],
            "kind": spec["kind"],
            "key_prefix": spec["key_prefix"],
            "source_file": spec["file"],
            "version": spec["extract_year"],
            "sections": sections,
        })
        for s in sections:
            key = s["key"]
            if key in all_index_entries:
                continue
            all_index_entries[key] = {
                "heading": s["marginal_note"],
                "part_path": s.get("part_path", []),
                "subsection_count": len(s.get("subsections", [])),
                "subsection_labels": [ss.get("label") for ss in s.get("subsections", [])],
                "text_excerpt": s["text_excerpt"],
                "kind": spec["kind"],
            }

    # Write merged ab_act.json
    out_path = LIB_LAW / "ab_act.json"
    payload = {
        "province": "AB",
        "name": "Alberta",
        "act_title": "Alberta Personal Income Tax Act + Regulations",
        "source_url": "Alberta King's Printer (kings-printer.alberta.ca)",
        "acts": all_acts,
        "section_count_by_act": {a["title"]: len(a["sections"]) for a in all_acts},
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nWrote {out_path.name}: {sum(len(a['sections']) for a in all_acts)} sections across {len(all_acts)} sources")

    # Merge into _section_index.json
    idx_path = LIB_LAW / "_section_index.json"
    if idx_path.exists():
        flat = json.loads(idx_path.read_text(encoding="utf-8"))
    else:
        flat = {}
    added = 0
    for k, v in all_index_entries.items():
        if k not in flat:
            flat[k] = v
            added += 1
    idx_path.write_text(json.dumps(flat, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"_section_index: +{added} entries (total {len(flat)})")


if __name__ == "__main__":
    main()
