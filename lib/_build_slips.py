"""Build lib/slips.json: per-slip box/code definitions + T1 line destinations.

Sources:
  docs/extracted/slips/*.json    - rich box descriptions per slip (T4, T5, T5013, ...)
  docs/extracted/lines/*.json    - per-T1-line content; descriptions reference source slip boxes
  docs/extracted/pdf_extract/forms/*.json - boxes mined from form PDFs (T4E, T101, T4FHSA, ...)

Method:
  1. Start with slips covered in HTML (T4, T4A, T5, etc.) — already structured.
  2. For each, scan box descriptions for "Line NNNNN" mentions to derive
     the box->line mapping (e.g. T4 box 14 description references line 10100).
  3. Augment with PDF-extracted boxes for slip-only forms (T4E, T101, T4FHSA, ...).
  4. Cross-check against T1 line descriptions which tend to say "Enter the total
     of box X from all Y slips" for additional confirmation.
"""
import json
import re
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "docs" / "extracted"
SLIPS_DIR = EXT / "slips"
LINES_DIR = EXT / "lines"
PDF_FORMS_DIR = EXT / "pdf_extract" / "forms"
OUT = ROOT / "lib" / "slips.json"

# Forms we treat as "slips" — they carry box numbers reported by issuers/employers/payers
SLIP_PDF_FORMS = {
    "T4E": "Statement of Employment Insurance and Other Benefits",
    "T4EQ": "Statement of EI Benefits (Quebec)",
    "T4FHSA": "First Home Savings Account Statement",
    "T101": "Statement of Resource Expenses",
    "T5003": "Statement of Tax Shelter Information",
    "T4A-RCA": "Statement of Distributions from a Retirement Compensation Arrangement",
    "T4A-NR": "Statement of Fees, Commissions, or Other Amounts Paid to Non-Residents",
    "T2202": "Tuition and Enrolment Certificate",
    "T5018": "Statement of Contract Payments",
    "T5008": "Statement of Securities Transactions",
}

LINE_REF_RE = re.compile(r"\bline\s+(\d{3,5})\b", re.I)


def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def derive_lines_from_description(desc: str) -> list[str]:
    """Find any 'line NNNNN' references in a description, dedup'd."""
    seen, out = set(), []
    for m in LINE_REF_RE.finditer(desc):
        ln = m.group(1)
        if ln not in seen:
            seen.add(ln)
            out.append(ln)
    return out


def main() -> None:
    # Load all extracted T1 lines (so we can build the box-from-slip reverse map too)
    t1_lines = {}
    for p in LINES_DIR.glob("*.json"):
        d = load_json(p)
        if d.get("line_number"):
            t1_lines[d["line_number"]] = d

    # Reverse map: which T1 lines mention "box X from a Y slip"?
    reverse_box_to_lines: dict = defaultdict(list)
    BOX_FROM_SLIP_RE = re.compile(
        r"box(?:es)?\s+(\d+(?:\s*(?:,|and|or)\s*\d+)*)\s+(?:of|from)\s+(?:all\s+)?(?:your\s+)?([A-Z][A-Z0-9-]*)\s*slip",
        re.I,
    )
    for ln, ldata in t1_lines.items():
        desc = ldata.get("description", "")
        for m in BOX_FROM_SLIP_RE.finditer(desc):
            nums = re.findall(r"\d+", m.group(1))
            slip_code = m.group(2).upper()
            for num in nums:
                reverse_box_to_lines[(slip_code, num)].append(ln)

    # Build the unified slips dict
    slips: dict = {}

    # 1) HTML-covered slips
    for slip_path in sorted(SLIPS_DIR.glob("*.json")):
        sd = load_json(slip_path)
        slip_code = sd.get("slip_code")
        if not slip_code:
            continue
        boxes_out: dict = {}
        for box_num, box_info in sd.get("boxes", {}).items():
            description = box_info.get("description", "")
            destinations = derive_lines_from_description(description)
            # also pull from reverse map
            for k, lns in reverse_box_to_lines.items():
                if k[0] == slip_code.upper() and k[1] == box_num:
                    for ln in lns:
                        if ln not in destinations:
                            destinations.append(ln)
            boxes_out[box_num] = {
                "title": box_info.get("title"),
                "description": description,
                "destination_t1_lines": destinations,
                "from_guide": box_info.get("from_guide"),
                "description_ref": f"docs/extracted/slips/{slip_path.name}",
            }
        codes_out: dict = {}
        for code_num, code_info in sd.get("codes", {}).items():
            description = code_info.get("description", "")
            codes_out[code_num] = {
                "title": code_info.get("title"),
                "description": description,
                "destination_t1_lines": derive_lines_from_description(description),
                "from_guide": code_info.get("from_guide"),
            }
        slips[slip_code] = {
            "title": sd.get("form_title", ""),
            "source": "html-guide",
            "guides": sd.get("guides", []),
            "boxes": boxes_out,
            "codes": codes_out,
            "summary_lines": list(sd.get("lines", {}).keys()),
        }

    # 2) PDF-only slip forms
    for slip_code, slip_title in SLIP_PDF_FORMS.items():
        pdf_path = PDF_FORMS_DIR / f"{slip_code.lower()}.json"
        if not pdf_path.exists():
            continue
        d = load_json(pdf_path)
        if slip_code in slips:
            # already have HTML data — supplement with PDF boxes if missing
            existing = slips[slip_code]
        else:
            existing = {
                "title": slip_title,
                "source": "pdf-extract",
                "guides": [],
                "boxes": {},
                "codes": {},
                "summary_lines": [],
            }
            slips[slip_code] = existing
        for box_num, box_info in (d.get("boxes") or {}).items():
            if box_num in existing["boxes"]:
                continue  # don't overwrite better HTML data
            description = box_info.get("description", "")
            existing["boxes"][box_num] = {
                "title": box_info.get("title"),
                "description": description,
                "destination_t1_lines": derive_lines_from_description(description),
                "from_form_pdf": d.get("primary_pdf"),
                "description_ref": f"docs/extracted/pdf_extract/forms/{slip_code.lower()}.json",
            }

    # 3) Build a flat reverse index: t1_line -> [{slip_code, box_num}, ...]
    t1_line_to_boxes: dict = defaultdict(list)
    for slip_code, sd in slips.items():
        for box_num, box_info in sd["boxes"].items():
            for ln in box_info.get("destination_t1_lines", []):
                t1_line_to_boxes[ln].append({"slip": slip_code, "box": box_num})

    output = {
        "meta": {
            "generated_from": [
                "docs/extracted/slips/",
                "docs/extracted/lines/",
                "docs/extracted/pdf_extract/forms/",
            ],
        },
        "slips": slips,
        "t1_line_to_boxes": dict(sorted(t1_line_to_boxes.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0)),
    }
    OUT.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {OUT}")
    print(f"\nSlips covered: {len(slips)}")
    for code in sorted(slips):
        s = slips[code]
        boxes_with_dest = sum(1 for b in s["boxes"].values() if b.get("destination_t1_lines"))
        print(f"  {code:<8} boxes={len(s['boxes']):>3} (with line dest: {boxes_with_dest:>3})  source={s['source']}")
    print(f"\nT1 line dest count: {len(t1_line_to_boxes)}")
    print("Sample reverse map (first 8):")
    for ln, items in list(sorted(t1_line_to_boxes.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0))[:8]:
        items_str = ", ".join(f"{i['slip']} box {i['box']}" for i in items[:3])
        print(f"  Line {ln}: {items_str}{' ...' if len(items) > 3 else ''}")


if __name__ == "__main__":
    main()
