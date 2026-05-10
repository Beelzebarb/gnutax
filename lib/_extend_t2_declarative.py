"""Extend lib/forms/t2.declarative.json with concrete sources for major T2 schedules.

T2 line numbers are mostly 3-digit. Each one ties to a specific calculation
in the corporate return; many sourced from supporting schedules (Sch 1-71+).
"""
import json
from pathlib import Path

T2_PATH = Path(__file__).resolve().parents[1] / "lib" / "forms" / "t2.declarative.json"

EXTRA_LINES = {
    # ===== Identification (already covered in base) =====

    # ===== Net income for tax purposes / starting point =====
    "270": {"title": "Net income (loss) per financial statements (Schedule 125)",
             "type": "money", "source": {"kind": "from_form", "form": "Schedule_125"}},
    "291": {"title": "Net loss per Schedule 125 (negative if loss)",
             "type": "money", "source": {"kind": "from_form", "form": "Schedule_125"}},

    # Schedule 1 add-backs and deductions
    "199": {"title": "Total Schedule 1 additions",
             "type": "money", "source": {"kind": "from_form", "form": "Schedule_1"}},
    "299": {"title": "Total Schedule 1 deductions",
             "type": "money", "source": {"kind": "from_form", "form": "Schedule_1"}},

    # ===== Taxable income calculations =====
    "315": {"title": "Investments / loss carryback",
             "type": "money", "source": {"kind": "manual_entry"}},
    "323": {"title": "Inter-corporate dividend deduction (s.112)",
             "type": "money", "source": {"kind": "from_form", "form": "Schedule_3"}},
    "330": {"title": "Pre-1972 capital surplus on hand", "type": "money",
             "source": {"kind": "manual_entry"}},
    "390": {"title": "Provincial / foreign business income allocation",
             "type": "money", "source": {"kind": "from_form", "form": "Schedule_5"}},

    # ===== Small business deduction lines =====
    "417": {"title": "Reduction for taxable capital >$10M (large CCPC phase-out)",
             "type": "money", "source": {"kind": "computed",
                                          "formula": "uses Schedule_23 / 24 to determine reduction"}},
    "425": {"title": "Aggregate investment income reduction (passive income test)",
             "type": "money", "source": {"kind": "computed",
                                          "formula": "uses Schedule_7 to compute"}},

    # ===== General rate reduction lines =====
    "555": {"title": "Full-rate taxable income (excludes SBD income, M&P income, etc.)",
             "type": "money", "source": {"kind": "computed",
                                          "formula": "line_360 - line_405 - other_rate_protected_income"}},
    "638": {"title": "Investment tax credit",
             "type": "money", "source": {"kind": "from_form", "form": "Schedule_31"}},
    "643": {"title": "Federal logging tax credit",
             "type": "money", "source": {"kind": "from_form", "form": "Schedule_507"}},

    # ===== Schedule 7 (passive income) =====
    "440": {"title": "Aggregate investment income",
             "type": "money", "source": {"kind": "from_form", "form": "Schedule_7"}},
    "445": {"title": "Refundable Part I tax — additional refundable",
             "type": "money", "source": {"kind": "computed",
                                          "formula": "(line_440 * 0.10666) - related"}},
    "450": {"title": "Refundable dividend tax on hand (RDTOH) calculations",
             "type": "money", "source": {"kind": "from_form", "form": "Schedule_3"}},

    # ===== Provincial portion =====
    "750": {"title": "Total federal tax payable",
             "type": "money", "source": {"kind": "computed",
                                          "formula": "line_700 + Part_IV_tax + Part_X.X_taxes"}},

    # ===== Refunds / dividends =====
    "780": {"title": "Total payments and credits",
             "type": "money", "source": {"kind": "manual_entry"}},
    "790": {"title": "Tax instalments paid",
             "type": "money", "source": {"kind": "manual_entry"}},

    # ===== Common Schedule references =====
    "100": {"title": "Total assets per balance sheet (Schedule 100)",
             "type": "money", "source": {"kind": "from_form", "form": "Schedule_100"}},
    "125": {"title": "Net income per financial statements (Schedule 125)",
             "type": "money", "source": {"kind": "from_form", "form": "Schedule_125"}},
    "141": {"title": "GIFI cost of goods sold totals", "type": "money",
             "source": {"kind": "from_form", "form": "Schedule_125"}},

    # ===== Capital cost allowance =====
    "8050": {"title": "Total CCA claimed (from all schedules)",
              "type": "money", "source": {"kind": "from_form", "form": "Schedule_8"}},

    # ===== Common identification fields =====
    "002": {"title": "Corporation name", "type": "text", "step": 1,
             "source": {"kind": "manual_entry"}},
    "002a":{"title": "Operating name", "type": "text", "step": 1,
             "source": {"kind": "manual_entry"}},
}


def main() -> None:
    decl = json.loads(T2_PATH.read_text(encoding="utf-8"))
    lines = decl["lines"]
    upgraded = 0
    added = 0
    for ln, info in EXTRA_LINES.items():
        existing = lines.get(ln)
        if existing is None:
            lines[ln] = info
            added += 1
        else:
            current_kind = existing.get("source", {}).get("kind")
            if current_kind in (None, "scaffold"):
                merged = dict(existing)
                merged.update(info)
                lines[ln] = merged
                upgraded += 1
    decl["lines"] = dict(sorted(lines.items(), key=lambda kv: (len(kv[0]), kv[0])))
    T2_PATH.write_text(json.dumps(decl, indent=2, ensure_ascii=False), encoding="utf-8")
    src_counts: dict = {}
    for info in decl["lines"].values():
        kind = info.get("source", {}).get("kind", "unknown")
        src_counts[kind] = src_counts.get(kind, 0) + 1
    print(f"T2 lines added: {added}")
    print(f"T2 scaffolds upgraded: {upgraded}")
    print(f"Total T2 lines: {len(decl['lines'])}")
    print(f"Source kinds: {src_counts}")


if __name__ == "__main__":
    main()
