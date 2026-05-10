"""Triage the 164 unwired creditish provincial law sections — categorize as:
  - PERSONAL  : likely a personal-tax credit/deduction we should wire
  - CORPORATE : T2 corporate-only, out of scope for personal Form 428
  - HISTORICAL: repealed, expired, transitional, or pre-amendment text
  - DEFINITION: definitions / interpretations (not credits themselves)
  - OTHER     : unclassifiable

Reads lib/legal_basis_provincial.json (built by _provincial_coverage_audit.py)
and emits lib/triage_provincial.json — a structured review list per province.

Run: python lib/_triage_unwired.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB_LAW = ROOT / "lib" / "law"
LB_PROV = ROOT / "lib" / "legal_basis_provincial.json"


# Keyword classifiers ordered by specificity (first match wins)
CLASSIFIERS = [
    ("HISTORICAL", [
        "repealed", "transitional", "transition", "former",
        "amendment", "amending", "expired", "pre-",
    ]),
    ("CORPORATE", [
        "corporate", "corporation tax", "small business",
        "investment corporation", "co-operative",
        "manufacturing and processing", "manufacturing & processing",
        "scientific research and experimental development",
        "financial institution", "capital tax", "logging tax",
        "general corporate", "ontario corporate", "credit union tax",
        "co-op", "crown royalt", "resource tax", "film tax",
        "interactive digital media", "book publishing",
        "labour-sponsored", "research and development",
        "regional opportunit", "innovation tax credit",
    ]),
    ("DEFINITION", [
        "definition", "interpretat", "meaning", "purposes of this act",
        "purposes of this part",
    ]),
    ("PERSONAL_REFUNDABLE", [
        "rebate", "tax credit (refundable)", "refundable tax credit",
        "affordability", "supplement",
    ]),
    ("PERSONAL_NONREF", [
        "personal credit", "spouse credit", "spousal credit",
        "age credit", "dependant credit", "disability credit",
        "pension credit", "tuition credit", "education credit",
        "donations and gifts", "medical expense credit",
        "graduate tax credit", "naturopath",
        "first-time home buyer", "home renovation",
        "fertility", "surrogacy", "volunteer firefighter",
        "search and rescue", "caregiver",
        "low-income individuals", "lift",
        "renters", "renter's", "renter tax",
        "seniors home reno", "senior home reno", "senior care",
        "teaching expense", "school tax",
        "transit", "fitness",
    ]),
    ("PERSONAL_TAX", [
        "tax payable", "computation of tax", "specified percentage",
        "non-refundable tax credits", "rate", "surtax",
        "tax reduction", "low-income reduction",
        "minimum tax", "alternative minimum",
        "premium",   # health premium
        "foreign tax credit",
        "dividend tax credit",
        "ordering of credits", "transfer of credits",
    ]),
]


def classify(marginal: str, source: str = "") -> str:
    """Return a category for this section's marginal note."""
    if not marginal:
        return "OTHER"
    text = (marginal + " " + source).lower()
    for category, keywords in CLASSIFIERS:
        for kw in keywords:
            if kw in text:
                return category
    return "OTHER"


def main() -> None:
    if not LB_PROV.exists():
        print(f"  ERROR: {LB_PROV} not found. Run lib/_provincial_coverage_audit.py first.")
        return
    lb = json.loads(LB_PROV.read_text(encoding="utf-8"))
    unwired = lb.get("unwired_law_sections", {})

    # Triage every section
    triage_by_prov: dict[str, dict[str, list[dict]]] = {}
    overall_counts: dict[str, int] = {}
    personal_candidates: list[tuple[str, str, str]] = []   # (prov, section_num, marginal)

    for prov, sections in unwired.items():
        prov_buckets: dict[str, list[dict]] = {}
        for s in sections:
            marginal = s.get("marginal_note", "")
            source = s.get("source", "")
            cat = classify(marginal, source)
            prov_buckets.setdefault(cat, []).append({
                "section": s.get("section_number"),
                "marginal": marginal[:120],
            })
            overall_counts[cat] = overall_counts.get(cat, 0) + 1
            if cat in ("PERSONAL_REFUNDABLE", "PERSONAL_NONREF", "PERSONAL_TAX"):
                personal_candidates.append((prov, s.get("section_number"), marginal[:120]))
        triage_by_prov[prov] = prov_buckets

    # Print summary
    print("\n=== Triage of 164 unwired creditish provincial law sections ===\n")
    print(f"  Overall by category:")
    for cat, count in sorted(overall_counts.items(), key=lambda kv: -kv[1]):
        print(f"    {cat:22s} {count}")

    print(f"\n  Personal-credit candidates worth wiring ({len(personal_candidates)}):")
    for prov, sec, marginal in sorted(personal_candidates):
        print(f"    {prov} s.{sec:8s}  {marginal}")

    print(f"\n  By province (counts only):")
    for prov in sorted(triage_by_prov):
        buckets = triage_by_prov[prov]
        bits = [f"{cat}:{len(secs)}" for cat, secs in sorted(buckets.items())]
        print(f"    {prov}: {', '.join(bits)}")

    # Write structured output
    out_path = ROOT / "lib" / "triage_provincial.json"
    payload = {
        "meta": {
            "total_unwired": sum(len(v) for v in unwired.values()),
            "category_counts": overall_counts,
            "personal_candidates_count": len(personal_candidates),
        },
        "personal_candidates": [
            {"prov": p, "section": s, "marginal": m}
            for p, s, m in sorted(personal_candidates)
        ],
        "triage_by_province": triage_by_prov,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nWrote {out_path.name}")


if __name__ == "__main__":
    main()
