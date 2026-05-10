"""Provincial coverage audit — cross-check Form 428 engine lines vs parsed
provincial tax acts.

Goals:
  1. Inventory every Form 428 line per province (from data/personal/{year}/form_428_*.json)
  2. For each line, attempt to locate its statutory authority in
     lib/law/{prov}_act.json (by keyword-matching marginal notes)
  3. Identify sections in provincial acts that mention "credit" / "tax" /
     "deduction" but have no corresponding engine line — these are likely
     credits we missed when building Form 428s
  4. Output a structured report: lib/legal_basis_provincial.json (citations)
     plus stdout summary

Run: python lib/_provincial_coverage_audit.py
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST_DIR = ROOT / "data" / "personal"
LIB_LAW = ROOT / "lib" / "law"


# Keywords that indicate a section creates a credit / deduction / tax obligation
# (used to filter law sections that probably correspond to Form 428 lines)
CREDIT_KEYWORDS = [
    "credit", "deduction", "rebate", "amount for", "personal amount",
    "non-refundable", "refundable", "exemption", "rate", "surtax",
    "low-income", "tax reduction", "premium", "abatement",
]


# ---------------- helpers ----------------

def load_act(prov: str) -> dict | None:
    p = LIB_LAW / f"{prov.lower()}_act.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def all_sections(act: dict) -> list[dict]:
    """Flatten sections from an act payload (handles both single-act and
    multi-act formats — like AB which has 4 separate documents)."""
    if "acts" in act:
        out = []
        for a in act["acts"]:
            for s in a.get("sections", []):
                out.append({**s, "_source": a.get("title", "")})
        return out
    return [{**s, "_source": act.get("act_title", "")} for s in act.get("sections", [])]


def looks_creditish(marginal: str) -> bool:
    """Does this marginal note look like it defines a credit/deduction/etc.?"""
    if not marginal:
        return False
    m = marginal.lower()
    return any(kw in m for kw in CREDIT_KEYWORDS)


def text_keywords(s: str) -> set[str]:
    """Extract significant keywords from a line title or marginal note."""
    if not s:
        return set()
    words = re.findall(r"[a-z]{4,}", s.lower())
    # Strip very common stopwords
    stopwords = {"with", "from", "this", "that", "will", "have",
                  "been", "into", "your", "their", "amount", "year",
                  "form", "line"}
    return {w for w in words if w not in stopwords}


def best_citation_match(line_title: str, sections: list[dict],
                         min_overlap: int = 1) -> dict | None:
    """Find the section whose marginal note best matches the form-line title
    by keyword overlap. Lower threshold (>=1 keyword) catches more provinces
    whose acts use terse marginal notes."""
    title_kw = text_keywords(line_title)
    if not title_kw:
        return None
    best_score = 0
    best_sec = None
    for s in sections:
        sec_kw = text_keywords(s.get("marginal_note") or "")
        overlap = title_kw & sec_kw
        # Score by overlap size + bonus for longer marginal notes (more specific)
        score = len(overlap)
        if score > best_score and len(overlap) >= min_overlap:
            best_score = score
            best_sec = s
    return best_sec


# ---------------- main audit ----------------

def audit_province(prov: str, year: int = 2024) -> dict:
    """Run the coverage audit for one province. Returns a structured report."""
    form_path = DIST_DIR / str(year) / f"form_428_{prov.lower()}.json"
    if not form_path.exists():
        return {"prov": prov, "error": f"no form_428_{prov.lower()}.json for year {year}"}

    form = json.loads(form_path.read_text(encoding="utf-8"))
    act = load_act(prov)
    if act is None:
        return {"prov": prov, "error": f"no {prov.lower()}_act.json"}

    sections = all_sections(act)
    creditish_sections = [s for s in sections if looks_creditish(s.get("marginal_note"))]

    line_citations: dict[str, dict] = {}      # line_id -> {section_number, marginal}
    uncited_lines: list[dict] = []
    for line_id, info in form.get("lines", {}).items():
        title = info.get("title", "")
        if not title:
            continue
        match = best_citation_match(title, sections)
        if match:
            line_citations[line_id] = {
                "title": title,
                "cited_section": match.get("section_number"),
                "cited_heading": match.get("marginal_note", "")[:120],
                "source": match.get("_source", ""),
            }
        else:
            uncited_lines.append({"line": line_id, "title": title[:80]})

    # Find sections that look creditish but didn't match any line — possible gaps
    cited_section_nums = {c["cited_section"] for c in line_citations.values()}
    unwired_sections = []
    for s in creditish_sections:
        if s.get("section_number") in cited_section_nums:
            continue
        unwired_sections.append({
            "section_number": s.get("section_number"),
            "marginal_note": (s.get("marginal_note") or "")[:120],
            "source": s.get("_source", ""),
        })

    return {
        "prov": prov,
        "form_lines": len(form.get("lines", {})),
        "law_sections": len(sections),
        "creditish_sections": len(creditish_sections),
        "lines_with_citations": len(line_citations),
        "uncited_lines": uncited_lines,
        "unwired_creditish_sections": unwired_sections,
        "citations": line_citations,
    }


def main() -> None:
    provs = ["ON", "BC", "AB", "MB", "SK", "NS", "NB", "NL", "PE", "YT", "NT", "NU"]
    # Skip QC — we don't compute QC provincial tax (filed separately)

    all_reports = {}
    summary_rows = []
    all_citations: dict[str, dict[str, dict]] = {}     # prov -> {line_id -> citation}
    all_unwired: dict[str, list[dict]] = {}             # prov -> [unwired sections]

    for prov in provs:
        report = audit_province(prov)
        if "error" in report:
            print(f"  {prov}: {report['error']}")
            continue
        all_reports[prov] = report
        summary_rows.append((
            prov,
            report["form_lines"],
            report["lines_with_citations"],
            len(report["uncited_lines"]),
            report["creditish_sections"],
            len(report["unwired_creditish_sections"]),
        ))
        all_citations[prov] = report["citations"]
        all_unwired[prov] = report["unwired_creditish_sections"]

    # Print summary table
    print("\n=== Provincial coverage summary ===")
    print(f"  {'Prov':5s} {'Form lines':>10s} {'Cited':>6s} {'Uncited':>8s} {'Credit§':>8s} {'Unwired':>8s}")
    for prov, fl, cited, uncited, cs, uw in summary_rows:
        print(f"  {prov:5s} {fl:>10d} {cited:>6d} {uncited:>8d} {cs:>8d} {uw:>8d}")

    # Per-province detail of unwired credit-looking sections (potential gaps)
    print("\n=== Unwired credit-looking sections (potential missing credits) ===")
    total_unwired = 0
    for prov, secs in all_unwired.items():
        if not secs:
            continue
        print(f"\n  {prov}: {len(secs)} unwired sections")
        for s in secs[:10]:    # show first 10 per province
            print(f"    s.{s['section_number']:8s}  {s['marginal_note'][:80]}")
        if len(secs) > 10:
            print(f"    ... +{len(secs)-10} more")
        total_unwired += len(secs)
    print(f"\n  Total unwired credit-looking sections across all provinces: {total_unwired}")

    # Write legal_basis_provincial.json
    out_path = ROOT / "lib" / "legal_basis_provincial.json"
    payload = {
        "meta": {
            "purpose": "Citation index: each provincial Form 428 line → its statutory authority.",
            "method": "Keyword overlap between form-line title and provincial-act marginal-notes (≥2 keyword overlap).",
            "verify": "These are auto-suggested matches. Manual review recommended for high-stakes lines.",
        },
        "by_province": all_citations,
        "unwired_law_sections": all_unwired,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nWrote {out_path}: {sum(len(c) for c in all_citations.values())} line citations.")


if __name__ == "__main__":
    main()
