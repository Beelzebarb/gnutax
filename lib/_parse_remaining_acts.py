"""Parse the four newly-added provincial tax law PDFs (ON, SK, PE, NU) into
lib/law/{prov}_act.json — same JSON shape as ita.json / ab_act.json.

Reuses the section-detection regex strategy from _fetch_provincial_acts.py
but operates on local PDFs the user provided manually.

Run: python lib/_parse_remaining_acts.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pypdf

ROOT = Path(__file__).resolve().parents[1]
LIB_LAW = ROOT / "lib" / "law"


SOURCES = [
    {
        "prov": "ON",
        "name": "Ontario",
        "act_title": "Taxation Act, 2007",
        "files": [
            {"file": "docs/law/on/taxation_act_2007.pdf",
             "title": "Taxation Act, 2007",
             "kind": "act",
             "key_prefix": "ON"},
        ],
    },
    {
        "prov": "SK",
        "name": "Saskatchewan",
        "act_title": "Income Tax Act, 2000",
        "files": [
            {"file": "docs/law/sk/income_tax_act_2000.pdf",
             "title": "Income Tax Act, 2000",
             "kind": "act",
             "key_prefix": "SK"},
        ],
    },
    {
        "prov": "PE",
        "name": "Prince Edward Island",
        "act_title": "Income Tax Act",
        "files": [
            {"file": "docs/law/pe/income_tax_act.pdf",
             "title": "Income Tax Act",
             "kind": "act",
             "key_prefix": "PE"},
            {"file": "docs/law/pe/income_tax_regulations.pdf",
             "title": "Income Tax Regulations",
             "kind": "regulation",
             "key_prefix": "PE Reg"},
        ],
    },
    {
        "prov": "NU",
        "name": "Nunavut",
        "act_title": "Income Tax Act",
        "files": [
            {"file": "docs/law/nu/income_tax_act.pdf",
             "title": "Income Tax Act",
             "kind": "act",
             "key_prefix": "NU"},
            {"file": "docs/law/nu/income_tax_regulations.pdf",
             "title": "Income Tax Regulations",
             "kind": "regulation",
             "key_prefix": "NU Reg"},
        ],
    },
]


# --- text extraction ---

def extract_text(pdf_path: Path) -> str:
    r = pypdf.PdfReader(str(pdf_path))
    chunks: list[str] = []
    # Skip cover pages — most consolidated provincial PDFs have 1-2 pages of cover/copyright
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


# Multi-pattern section finder — same approach as _fetch_provincial_acts.py
PATTERNS = [
    r"(?:^|\.\s|\n)\s*(\d{1,4}(?:\.\d{1,4}){0,3})\s*[\.)\s]\s+([A-Z][^\d]{3,})",
    r"(?:^|[\s\.])\s*(\d{1,3}(?:\.\d{1,3})?)\s+([A-Z][a-zA-Z][^\.]{15,})",
    r"(?:^|\W)Section\s+(\d{1,3}(?:\.\d{1,3})?)\s+([A-Z][^\.]{10,})",
    r"\b(\d{1,3}(?:\.\d{1,3})?)\s*\.\s+([A-Z][a-z]{2,}[^\.]{15,})",
]

# Ontario-specific: sections in ON Taxation Act follow the pattern:
#   "<marginal note> <section_number> (1) <Capital letter><text>"
# e.g. "Foreign tax credit 21 (1) An individual..."
# We anchor on `<num> (1) <Capital>` (with optional decimal in section number)
# and capture the marginal note (preceding lowercase/title-case words).
ON_SECTION_RE = re.compile(
    r"([A-Za-z][\w\-, ’']{4,80})\s+(\d{1,3}(?:\.\d{1,3}){0,2})\s+\(1\)\s+([A-Z])"
)

# NU bilingual regs format: "1. (1) In these regulations..." then French
# version "1. (1) Les définitions..." for the same section. Each section
# is delimited by a digit-period-paren-1-paren start, and we want to
# capture only the English version (skip French duplicates).
NU_SECTION_RE = re.compile(
    r"(?:^|\n|\s)(\d{1,3})\.\s*\((\d+)\)\s+([A-Z][a-z][^\d]{10,400})"
)


def parse_sections(text: str, key_prefix: str) -> list[dict]:
    # For NU regulations specifically, use the bilingual "N. (1) <text>" pattern.
    # Format: "1. (1) In these regulations, ..." (English), then French dup.
    # The NU Act itself uses a different format — let it fall through to generic.
    if key_prefix == "NU Reg":
        nu_matches = list(NU_SECTION_RE.finditer(text))
        if nu_matches:
            sections = []
            seen = set()
            for i, m in enumerate(nu_matches):
                sec_num = m.group(1)
                excerpt_starter = m.group(3)
                # Skip French dups (same section number reappearing later)
                # AND skip if this looks like a sub-paragraph cross-ref
                if sec_num in seen:
                    continue
                # Reject obvious French starts ("Les", "Compte", "Aucun" etc.) —
                # these are duplicate sections in the bilingual format
                if excerpt_starter[:5].lower() in ("les ", "comp", "aucu", "à l'", "compt"):
                    continue
                seen.add(sec_num)
                start = m.start(1)
                end = nu_matches[i + 1].start(1) if i + 1 < len(nu_matches) else min(start + 2000, len(text))
                section_text = text[start:end].strip()
                # Marginal note = first phrase up to a period or comma
                first_break = re.search(r"[\.,]", excerpt_starter)
                marginal = excerpt_starter[:first_break.start()] if first_break else excerpt_starter[:120]
                marginal = marginal.strip()[:200]
                excerpt = section_text[:600].strip()
                subsections = []
                for sub_m in re.finditer(r"\((\d+|[a-z])\)\s+([A-Z][^.()]{5,80})", section_text):
                    subsections.append({
                        "kind": "Subsection",
                        "label": f"({sub_m.group(1)})",
                        "marginal_note": None,
                        "text_excerpt": sub_m.group(2)[:200].strip(),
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
            if sections:
                return sections

    # For ON, try the marginal-note-anchored pattern first (much higher hit rate
    # on the Taxation Act, 2007's PDF format)
    if key_prefix == "ON":
        on_matches = list(ON_SECTION_RE.finditer(text))
        if len(on_matches) > 100:   # confidence threshold
            sections = []
            seen = set()
            for i, m in enumerate(on_matches):
                marginal = m.group(1).strip()
                sec_num = m.group(2).rstrip(".")
                if sec_num in seen:
                    continue
                seen.add(sec_num)
                start = m.start(2)
                end = on_matches[i + 1].start(2) if i + 1 < len(on_matches) else min(start + 2000, len(text))
                section_text = text[start:end].strip()
                excerpt = section_text[:600].strip()
                if len(marginal) > 200:
                    marginal = marginal[:200]
                subsections = []
                for sub_m in re.finditer(r"\((\d+|[a-z])\)\s+([A-Z][^.()]{5,80})", section_text):
                    subsections.append({
                        "kind": "Subsection",
                        "label": f"({sub_m.group(1)})",
                        "marginal_note": None,
                        "text_excerpt": sub_m.group(2)[:200].strip(),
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

    best_matches = []
    for pat in PATTERNS:
        try:
            ms = list(re.finditer(pat, text))
        except re.error:
            continue
        if len(ms) > len(best_matches):
            best_matches = ms

    sections: list[dict] = []
    seen: set[str] = set()
    for i, m in enumerate(best_matches):
        sec_num = m.group(1).rstrip(".")
        if len(sec_num) > 8:
            continue
        # Skip implausible numbers (years, etc.)
        try:
            n = int(sec_num.split(".")[0])
        except ValueError:
            continue
        if n < 1 or n > 999:
            continue
        if "." not in sec_num and 1900 <= n <= 2099:
            continue
        if sec_num in seen:
            continue
        seen.add(sec_num)

        start = m.start()
        end = best_matches[i + 1].start() if i + 1 < len(best_matches) else min(start + 2000, len(text))
        section_text = text[start:end].strip()

        first_break = re.search(r"[\.\!\?]\s|\n|  ", section_text)
        marginal_note = section_text[:first_break.start()] if first_break else section_text[:120]
        marginal_note = marginal_note.strip()
        if len(marginal_note) > 200:
            marginal_note = marginal_note[:200]
        excerpt = section_text[:600].strip()

        subsections = []
        for sub_m in re.finditer(r"\((\d+|[a-z])\)\s+([A-Z][^.()]{5,80})", section_text):
            subsections.append({
                "kind": "Subsection",
                "label": f"({sub_m.group(1)})",
                "marginal_note": None,
                "text_excerpt": sub_m.group(2)[:200].strip(),
            })
            if len(subsections) >= 30:
                break

        sections.append({
            "kind": "Section",
            "section_number": sec_num,
            "heading": None,
            "marginal_note": marginal_note,
            "subsections": subsections,
            "text_excerpt": excerpt,
            "part_path": [],
            "key": f"{key_prefix} s.{sec_num}",
        })
    return sections


def main() -> None:
    overall_added = 0

    # Load existing index
    idx_path = LIB_LAW / "_section_index.json"
    flat = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {}

    for prov_spec in SOURCES:
        prov = prov_spec["prov"]
        print(f"\n=== {prov} ({prov_spec['name']}) ===")
        all_acts = []
        for f in prov_spec["files"]:
            pdf_path = ROOT / f["file"]
            if not pdf_path.exists():
                print(f"  MISSING: {pdf_path}")
                continue
            text = extract_text(pdf_path)
            sections = parse_sections(text, f["key_prefix"])
            print(f"  {pdf_path.name}: {len(sections)} sections")
            all_acts.append({
                "title": f["title"],
                "kind": f["kind"],
                "key_prefix": f["key_prefix"],
                "source_file": f["file"],
                "sections": sections,
            })

        # Write merged {prov}_act.json
        out_path = LIB_LAW / f"{prov.lower()}_act.json"
        payload = {
            "province": prov,
            "name": prov_spec["name"],
            "act_title": prov_spec["act_title"],
            "source_url": "user-supplied PDF (official provincial legislative source)",
            "acts": all_acts,
            "section_count_by_act": {a["title"]: len(a["sections"]) for a in all_acts},
        }
        out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        total = sum(len(a["sections"]) for a in all_acts)
        print(f"  wrote {out_path.name}: {total} sections across {len(all_acts)} sources")

        # Merge into _section_index.json
        added = 0
        for a in all_acts:
            for s in a["sections"]:
                key = s["key"]
                if key in flat:
                    continue
                flat[key] = {
                    "heading": s.get("marginal_note"),
                    "part_path": s.get("part_path", []),
                    "subsection_count": len(s.get("subsections", [])),
                    "subsection_labels": [ss.get("label") for ss in s.get("subsections", [])],
                    "text_excerpt": s.get("text_excerpt"),
                    "kind": a["kind"],
                }
                added += 1
        overall_added += added
        print(f"  +{added} index entries")

    idx_path.write_text(json.dumps(flat, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n_section_index: +{overall_added} new entries (total {len(flat)})")


if __name__ == "__main__":
    main()
