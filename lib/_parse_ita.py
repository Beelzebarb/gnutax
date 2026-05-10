"""Parse the Income Tax Act + Regulations XML into a queryable JSON index.

Output:
  lib/law/ita.json       - full section tree of the Income Tax Act
  lib/law/itr.json       - full section tree of the Regulations
  lib/law/_section_index.json - flat lookup: section_number -> { heading, summary, location }

Each entry preserves the LIMS structure so we can deep-link or excerpt later.
"""
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
LAW_DIR = ROOT / "docs" / "law"
OUT_DIR = ROOT / "lib" / "law"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def strip_ns(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def text_of(elem: ET.Element, max_len: int = 2000) -> str:
    """Get all inner text, normalized."""
    parts = []
    if elem.text:
        parts.append(elem.text)
    for child in elem:
        parts.append(text_of(child, max_len=max_len))
        if child.tail:
            parts.append(child.tail)
    s = " ".join(p for p in parts if p)
    s = re.sub(r"\s+", " ", s).strip()
    if max_len and len(s) > max_len:
        s = s[: max_len - 3] + "..."
    return s


def parse_section(elem: ET.Element) -> dict | None:
    """Parse a Section element into a structured record."""
    out: dict = {
        "kind": "Section",
        "section_number": None,
        "heading": None,
        "marginal_note": None,
        "subsections": [],
        "text_excerpt": None,
    }
    for c in elem:
        tag = strip_ns(c.tag)
        if tag == "Label":
            out["section_number"] = (c.text or "").strip()
        elif tag == "MarginalNote":
            out["marginal_note"] = text_of(c, max_len=300)
        elif tag == "Subsection":
            sub = parse_subsection(c)
            if sub:
                out["subsections"].append(sub)
    out["text_excerpt"] = text_of(elem, max_len=600)
    return out


def parse_subsection(elem: ET.Element) -> dict | None:
    out: dict = {"kind": "Subsection", "label": None, "marginal_note": None,
                  "text_excerpt": None}
    for c in elem:
        tag = strip_ns(c.tag)
        if tag == "Label":
            out["label"] = (c.text or "").strip()
        elif tag == "MarginalNote":
            out["marginal_note"] = text_of(c, max_len=300)
    out["text_excerpt"] = text_of(elem, max_len=400)
    return out


def parse_law(xml_path: Path) -> tuple[list, dict]:
    """Stream-parse the law XML, return (section_records, heading_tree)."""
    sections: list = []
    current_part: list = []  # stack of part/division/subdivision titles
    heading_tree: list = []  # all top-level headings encountered

    print(f"Parsing {xml_path.name} ({xml_path.stat().st_size:,} bytes)...")
    # Use iterparse for memory efficiency
    for event, elem in ET.iterparse(str(xml_path), events=("start", "end")):
        tag = strip_ns(elem.tag)
        if event == "start":
            if tag == "Heading":
                level = elem.get("level", "0")
                # we'll grab text once we hit end
        elif event == "end":
            if tag == "Heading":
                level = int(elem.get("level", "0") or 0)
                title_elem = None
                for child in elem:
                    if strip_ns(child.tag) == "TitleText":
                        title_elem = child
                        break
                title = text_of(title_elem, max_len=200) if title_elem is not None else text_of(elem, max_len=200)
                if title:
                    heading_tree.append({"level": level, "title": title})
                    # maintain stack of parts
                    while current_part and current_part[-1]["level"] >= level:
                        current_part.pop()
                    current_part.append({"level": level, "title": title})
                elem.clear()
            elif tag == "Section":
                rec = parse_section(elem)
                if rec and rec.get("section_number"):
                    rec["part_path"] = [p["title"] for p in current_part]
                    sections.append(rec)
                elem.clear()
            elif tag in ("Body", "Identification", "Schedule"):
                # don't clear top-level so iteration finishes cleanly
                pass

    return sections, heading_tree


def main() -> None:
    # Income Tax Act
    ita_xml = LAW_DIR / "Income-Tax-Act-3.3.xml"
    ita_sections, ita_headings = parse_law(ita_xml)
    print(f"  ITA: {len(ita_sections)} sections, {len(ita_headings)} headings")
    (OUT_DIR / "ita.json").write_text(
        json.dumps({"sections": ita_sections, "heading_tree": ita_headings}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    # Regulations
    itr_xml = LAW_DIR / "Income-Tax-Regulations-CRC.,c.-945.xml"
    itr_sections, itr_headings = parse_law(itr_xml)
    print(f"  ITR: {len(itr_sections)} sections, {len(itr_headings)} headings")
    (OUT_DIR / "itr.json").write_text(
        json.dumps({"sections": itr_sections, "heading_tree": itr_headings}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    # Build flat lookup index. When duplicates exist (digital-platform s.3, etc.),
    # prefer the section whose part_path starts with "Income Tax".
    flat: dict = {}

    def add_section(prefix: str, s: dict) -> None:
        sec = s.get("section_number")
        if not sec:
            return
        key = f"{prefix} s.{sec}"
        new_entry = {
            "heading": s.get("marginal_note"),
            "part_path": s.get("part_path", []),
            "subsection_count": len(s.get("subsections", [])),
            "subsection_labels": [ss.get("label") for ss in s.get("subsections", [])],
            "text_excerpt": s.get("text_excerpt"),
        }
        existing = flat.get(key)
        if existing is None:
            flat[key] = new_entry
            return
        # already have one — pick the one with "Income Tax" at top of part_path
        new_top = (new_entry["part_path"] or [None])[0]
        old_top = (existing["part_path"] or [None])[0]
        if new_top == "Income Tax" and old_top != "Income Tax":
            flat[key] = new_entry
        elif old_top == "Income Tax" and new_top != "Income Tax":
            pass
        else:
            # both Income Tax or neither — keep existing (first wins)
            pass

    for s in ita_sections:
        add_section("ITA", s)
    for s in itr_sections:
        add_section("ITR", s)
    (OUT_DIR / "_section_index.json").write_text(
        json.dumps(flat, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"\nSection index: {len(flat)} sections total")

    # Sample entries
    print("\nSample entries:")
    for k in ("ITA s.117", "ITA s.118", "ITA s.118.1", "ITA s.118.3", "ITA s.118.5",
              "ITA s.38", "ITA s.5", "ITA s.6", "ITA s.8", "ITA s.127.5"):
        if k in flat:
            v = flat[k]
            print(f"  {k}: {v.get('heading', '(no heading)')[:80]}")
            print(f"    part: {' / '.join(v.get('part_path', [])[:3])}")
            print(f"    subsections: {v.get('subsection_count')}")


if __name__ == "__main__":
    main()
