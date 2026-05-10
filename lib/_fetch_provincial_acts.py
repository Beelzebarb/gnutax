"""Download + parse all 13 provincial/territorial income tax acts into JSON.

Mirrors the federal ITA format from lib/_parse_ita.py:
  lib/law/{prov}_act.json  - sections list + heading_tree
  lib/law/_section_index.json - flat lookup with keys "PROV s.X"
  docs/law/{prov}/  - raw downloaded source archives

Sources: each province's official legislative website.

Run: python lib/_fetch_provincial_acts.py
"""
from __future__ import annotations

import json
import re
import sys
from io import BytesIO
from pathlib import Path

from curl_cffi import requests

import pypdf

ROOT = Path(__file__).resolve().parents[1]
DOCS_LAW = ROOT / "docs" / "law"
LIB_LAW = ROOT / "lib" / "law"
LIB_LAW.mkdir(parents=True, exist_ok=True)


# Source configuration per province. `kind` = html | pdf | spa | none
# `parse_func` = name of the parser to use (each has its own regex / strategy).
SOURCES = {
    "NL": {
        "name": "Newfoundland and Labrador",
        "act_title": "Income Tax Act, 2000",
        "url": "https://assembly.nl.ca/Legislation/sr/statutes/i01-1.htm",
        "kind": "html",
        "parser": "html_simple",
        "raw_filename": "income_tax_act_2000.html",
    },
    "NS": {
        "name": "Nova Scotia",
        "act_title": "Income Tax Act",
        "url": "https://nslegislature.ca/sites/default/files/legc/statutes/income%20tax.pdf",
        "kind": "pdf",
        "parser": "pdf_generic",
        "raw_filename": "income_tax_act.pdf",
    },
    "NB": {
        "name": "New Brunswick",
        "act_title": "New Brunswick Income Tax Act",
        "url": "http://laws.gnb.ca/en/showdoc/cs/N-6.001",
        "kind": "html",
        "parser": "html_simple",
        "raw_filename": "income_tax_act.html",
    },
    "QC": {
        "name": "Quebec",
        "act_title": "Loi sur les impôts (Taxation Act)",
        "url": "https://www.legisquebec.gouv.qc.ca/en/document/cs/I-3",
        "kind": "html",
        "parser": "html_simple",
        "raw_filename": "taxation_act.html",
    },
    "MB": {
        "name": "Manitoba",
        "act_title": "Income Tax Act",
        # PDF is more parser-friendly than the JS-rendered HTML index page.
        "url": "https://web2.gov.mb.ca/laws/statutes/ccsm/_pdf.php?cap=i10",
        "kind": "pdf",
        "parser": "pdf_generic",
        "raw_filename": "income_tax_act.pdf",
    },
    "AB": {
        "name": "Alberta",
        "act_title": "Alberta Personal Income Tax Act",
        "url": "https://kings-printer.alberta.ca/1266.cfm?page=A30P5.cfm&leg_type=Acts&isbncln=9780779850624",
        "kind": "html",
        "parser": "html_simple",
        "raw_filename": "personal_income_tax_act.html",
    },
    "BC": {
        "name": "British Columbia",
        "act_title": "Income Tax Act",
        "url": "https://www.bclaws.gov.bc.ca/civix/document/id/complete/statreg/96215_01",
        "kind": "html",
        "parser": "html_simple",
        "raw_filename": "income_tax_act.html",
    },
    "YT": {
        "name": "Yukon",
        "act_title": "Income Tax Act",
        "url": "https://laws.yukon.ca/cms/images/LEGISLATION/PRINCIPAL/2002/2002-0118/2002-0118.pdf",
        "kind": "pdf",
        "parser": "pdf_generic",
        "raw_filename": "income_tax_act.pdf",
    },
    "NT": {
        "name": "Northwest Territories",
        "act_title": "Income Tax Act",
        "url": "https://www.justice.gov.nt.ca/en/files/legislation/income-tax/income-tax.a.pdf",
        "kind": "pdf",
        "parser": "pdf_generic",
        "raw_filename": "income_tax_act.pdf",
    },
    # The four below need URL discovery — leave for follow-up
    "ON": {
        "name": "Ontario",
        "act_title": "Taxation Act, 2007",
        "url": None,
        "kind": "spa",
        "parser": "skip",
        "raw_filename": "taxation_act_2007.html",
        "skip_reason": "ontario.ca eLaws is a SPA — needs JS-rendered content. Follow-up.",
    },
    "SK": {
        "name": "Saskatchewan",
        "act_title": "Income Tax Act, 2000",
        "url": None,
        "kind": "none",
        "parser": "skip",
        "raw_filename": "income_tax_act_2000.pdf",
        "skip_reason": "publications.saskatchewan.ca URL pattern shifted; needs site search.",
    },
    "PE": {
        "name": "Prince Edward Island",
        "act_title": "Income Tax Act",
        "url": None,
        "kind": "none",
        "parser": "skip",
        "raw_filename": "income_tax_act.pdf",
        "skip_reason": "PEI legislation URL pattern unknown; needs discovery.",
    },
    "NU": {
        "name": "Nunavut",
        "act_title": "Income Tax Act",
        "url": None,
        "kind": "none",
        "parser": "skip",
        "raw_filename": "income_tax_act.html",
        "skip_reason": "nunavutlegislation.ca URL pattern unknown; needs discovery.",
    },
}


# ============== Download ==============

def download(url: str, target: Path) -> bytes:
    """Download a URL to the target path with curl_cffi (Chrome impersonation)."""
    print(f"  fetching {url}")
    r = requests.get(url, impersonate="chrome", timeout=120, allow_redirects=True)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(r.content)
    print(f"    saved {len(r.content):,} bytes -> {target.name}")
    return r.content


# ============== Parsers ==============

# Strip HTML tags helper
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")
ENTITY_RE = re.compile(r"&(?:amp|lt|gt|quot|nbsp|#\d+);")
ENTITY_MAP = {"&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&nbsp;": " "}


def html_strip(text: str) -> str:
    """Aggressive plaintext extraction from HTML."""
    text = TAG_RE.sub(" ", text)
    text = ENTITY_RE.sub(lambda m: ENTITY_MAP.get(m.group(0), " "), text)
    text = WS_RE.sub(" ", text)
    return text.strip()


# Match section starts. Provincial acts use varied formats:
#   "1." at line start, "Section 1.", "1 (1) ...", "1.1", "1.1.1" (Quebec uses many decimals)
SECTION_LINE_RE = re.compile(
    r"^\s*(\d+(?:\.\d+)*(?:\.[0-9]+)*)\s*[\.)]?\s+(.{10,})",
    re.MULTILINE,
)


def parse_html_simple(html: str, prov: str) -> tuple[list[dict], list[dict]]:
    """Generic HTML parser — strips tags, then identifies sections by leading number patterns.

    Each provincial site has its own formatting, but most follow the pattern:
      <... heading or bold ...>1.</... > <text of section 1>
      <... >2.</...> <text of section 2>

    We aggressively flatten and let the section-number regex find boundaries.
    """
    # Try to detect heading hierarchy from <h1>/<h2>/<h3>
    headings = []
    for m in re.finditer(r"<h([1-6])[^>]*>(.*?)</h\1>", html, re.IGNORECASE | re.DOTALL):
        level = int(m.group(1))
        title = html_strip(m.group(2))
        if title and len(title) < 250:
            headings.append({"level": level, "title": title})

    # Strip everything to text
    text = html_strip(html)
    sections = _split_sections_by_regex(text, prov)
    return sections, headings


def parse_pdf_generic(data: bytes, prov: str) -> tuple[list[dict], list[dict]]:
    """Extract text from a PDF and split on section numbers."""
    reader = pypdf.PdfReader(BytesIO(data))
    chunks = []
    for page in reader.pages:
        try:
            chunks.append(page.extract_text() or "")
        except Exception:
            continue
    text = "\n".join(chunks)
    text = WS_RE.sub(" ", text)

    # PDF-derived text is messy — normalize and look for "1.", "2.", etc.
    sections = _split_sections_by_regex(text, prov)
    headings = []  # PDF heading inference is unreliable, leave empty
    return sections, headings


# ============== Section boundary detection ==============

def _split_sections_by_regex(text: str, prov: str) -> list[dict]:
    """Find section boundaries via regex, build records.

    Provincial acts are inconsistent — sections may be "1.", "1(1)", "1.1", etc.
    Multiple regex patterns are tried; the one that finds the most matches wins.
    """
    patterns = [
        # Strict pattern (works for NS/NT/QC where sections are clearly delimited)
        r"(?:^|\.\s|\n)\s*(\d{1,4}(?:\.\d{1,4}){0,3})\s*[\.)\s]\s+([A-Z][^\d]{3,})",
        # Looser: any "<num> <Cap-letter><20+ chars>"; captures BC-style mid-text sections
        r"(?:^|[\s\.])\s*(\d{1,3}(?:\.\d{1,3})?)\s+([A-Z][a-zA-Z][^\.]{15,})",
        # Bilingual / French-interleaved (YT): "Section N" or "Article N" markers
        r"(?:^|\W)Section\s+(\d{1,3}(?:\.\d{1,3})?)\s+([A-Z][^\.]{10,})",
        # Office MHT / NL-style: tighter — sections marked with bold or numbered list
        r"\b(\d{1,3}(?:\.\d{1,3})?)\s*\.\s+([A-Z][a-z]{2,}[^\.]{15,})",
    ]
    best_matches = []
    for pat in patterns:
        try:
            ms = list(re.finditer(pat, text))
        except re.error:
            continue
        if len(ms) > len(best_matches):
            best_matches = ms
    matches = best_matches

    sections: list[dict] = []
    for i, m in enumerate(matches):
        sec_num = m.group(1).rstrip(".")
        # Skip likely-not-section matches (small numbers in middle of sentences)
        if len(sec_num) > 6 or _looks_like_year(sec_num):
            continue
        start = m.start(1)
        end = matches[i + 1].start(1) if i + 1 < len(matches) else min(start + 2000, len(text))
        section_text = text[start:end].strip()
        # Marginal note = first sentence-like fragment
        first_break = re.search(r"[\.\!\?]\s|\n|  ", section_text)
        marginal_note = section_text[:first_break.start()] if first_break else section_text[:120]
        marginal_note = marginal_note.strip()
        if len(marginal_note) > 200:
            marginal_note = marginal_note[:200]
        excerpt = section_text[:600].strip()

        # Detect simple subsections: "(1) ...", "(2) ..." at word boundary
        subsections = []
        for sub_m in re.finditer(r"\((\d+|\w)\)\s+([A-Z][^.()]{5,80})", section_text):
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
        })

    # Deduplicate: when multiple matches yield the same section_number, keep the first
    seen = set()
    deduped = []
    for s in sections:
        key = s["section_number"]
        if key in seen:
            continue
        seen.add(key)
        deduped.append(s)
    return deduped


def _looks_like_year(s: str) -> bool:
    """Reject 4-digit numbers that look like years (1900-2099)."""
    if "." in s:
        return False
    try:
        n = int(s)
        return 1900 <= n <= 2099
    except ValueError:
        return False


# ============== Index ==============

def write_act(prov: str, sections: list[dict], headings: list[dict], spec: dict) -> None:
    out_path = LIB_LAW / f"{prov.lower()}_act.json"
    payload = {
        "province": prov,
        "name": spec["name"],
        "act_title": spec["act_title"],
        "source_url": spec["url"],
        "sections": sections,
        "heading_tree": headings,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"    wrote {out_path.name}: {len(sections)} sections, {len(headings)} headings")


def update_section_index(prov: str, sections: list[dict]) -> None:
    """Merge province sections into _section_index.json with prefix '{PROV} s.X'."""
    idx_path = LIB_LAW / "_section_index.json"
    if idx_path.exists():
        flat = json.loads(idx_path.read_text(encoding="utf-8"))
    else:
        flat = {}
    added = 0
    for s in sections:
        sec_num = s.get("section_number")
        if not sec_num:
            continue
        key = f"{prov} s.{sec_num}"
        if key in flat:
            continue   # don't overwrite anything (including federal entries)
        flat[key] = {
            "heading": s.get("marginal_note"),
            "part_path": s.get("part_path", []),
            "subsection_count": len(s.get("subsections", [])),
            "subsection_labels": [ss.get("label") for ss in s.get("subsections", [])],
            "text_excerpt": s.get("text_excerpt"),
        }
        added += 1
    idx_path.write_text(json.dumps(flat, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"    section_index: +{added} entries (total {len(flat)})")


# ============== Driver ==============

def main(only: list[str] | None = None) -> None:
    skipped: list[tuple[str, str]] = []
    succeeded: list[tuple[str, int]] = []
    failed: list[tuple[str, str]] = []

    for prov, spec in SOURCES.items():
        if only and prov not in only:
            continue
        print(f"\n=== {prov} ({spec['name']}) ===")

        if spec["parser"] == "skip":
            print(f"  SKIP: {spec.get('skip_reason', 'no source URL')}")
            skipped.append((prov, spec.get("skip_reason", "no source")))
            continue

        raw_dir = DOCS_LAW / prov.lower()
        raw_path = raw_dir / spec["raw_filename"]
        try:
            if not raw_path.exists():
                content = download(spec["url"], raw_path)
            else:
                print(f"  using cached {raw_path}")
                content = raw_path.read_bytes()

            if spec["parser"] == "html_simple":
                sections, headings = parse_html_simple(content.decode("utf-8", errors="replace"), prov)
            elif spec["parser"] == "pdf_generic":
                sections, headings = parse_pdf_generic(content, prov)
            else:
                raise RuntimeError(f"unknown parser {spec['parser']!r}")

            write_act(prov, sections, headings, spec)
            update_section_index(prov, sections)
            succeeded.append((prov, len(sections)))
        except Exception as e:
            print(f"  FAIL: {type(e).__name__}: {e}")
            failed.append((prov, f"{type(e).__name__}: {e}"))

    print("\n" + "=" * 50)
    print(f"  Succeeded: {len(succeeded)}")
    for p, n in succeeded:
        print(f"    {p}: {n} sections")
    if failed:
        print(f"  Failed:    {len(failed)}")
        for p, err in failed:
            print(f"    {p}: {err}")
    if skipped:
        print(f"  Skipped:   {len(skipped)}")
        for p, reason in skipped:
            print(f"    {p}: {reason}")
    print("=" * 50)


if __name__ == "__main__":
    only = sys.argv[1:] or None
    main(only=only)
