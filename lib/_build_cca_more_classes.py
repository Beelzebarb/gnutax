"""Add CCA classes 39, 52, 54, 55 to T2_SCHEDULE_8.

Classes:
  39 — Broadcasting/tooling — 25% (no longer growing, pre-2007 transition)
  52 — Computer software intangibles — 100% (specifically 2009-Jan2014 acquisitions)
  54 — Zero-emission passenger vehicles — 30%, with 100% bonus on first $61,000 (declining post-2024)
  55 — Zero-emission cars — 40%

This rebuilds T2_SCHEDULE_8 with all 11 classes (1, 8, 10, 12, 14_1, 39, 50, 52, 53, 54, 55).
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


def build_class(class_name: str, rate: float, accii_eligible: bool = True) -> dict:
    """Build the standard CCA continuity for one class."""
    state_key = f"corp_class_{class_name}_ucc"
    accii_factor = 1.5 if accii_eligible else 1.0

    return {
        f"uccc_class_{class_name}_open": {
            "title": f"Class {class_name} UCC opening",
            "type": "money", "section": f"class_{class_name}",
            "source": {"kind": "computed", "formula": f"state('{state_key}')"}
        },
        f"additions_class_{class_name}": {
            "title": f"Class {class_name} additions",
            "type": "money", "section": f"class_{class_name}",
            "source": {"kind": "manual_entry"}
        },
        f"dispositions_class_{class_name}_proceeds": {
            "title": f"Class {class_name} disposition proceeds",
            "type": "money", "section": f"class_{class_name}",
            "source": {"kind": "manual_entry"}
        },
        f"class_{class_name}_is_closed": {
            "title": f"Class {class_name} closed?",
            "type": "boolean", "section": f"class_{class_name}",
            "source": {"kind": "computed",
                       "formula": f"filing('class_{class_name}_closed')"}
        },
        f"uccc_class_{class_name}_pre_cca": {
            "title": f"Class {class_name} UCC after add/dispose (pre-CCA)",
            "type": "money", "section": f"class_{class_name}",
            "source": {"kind": "computed",
                       "formula": (
                           f"line('uccc_class_{class_name}_open') + line('additions_class_{class_name}') - "
                           f"line('dispositions_class_{class_name}_proceeds')"
                       )}
        },
        f"recapture_class_{class_name}": {
            "title": f"Class {class_name} recapture",
            "type": "money", "section": f"class_{class_name}",
            "source": {"kind": "computed",
                       "formula": f"non_neg(-line('uccc_class_{class_name}_pre_cca'))"}
        },
        f"terminal_loss_class_{class_name}": {
            "title": f"Class {class_name} terminal loss",
            "type": "money", "section": f"class_{class_name}",
            "source": {"kind": "computed",
                       "formula": (
                           f"if_else(line('class_{class_name}_is_closed') and "
                           f"line('uccc_class_{class_name}_pre_cca') > 0, "
                           f"line('uccc_class_{class_name}_pre_cca'), 0)"
                       )}
        },
        f"uccc_class_{class_name}_for_cca": {
            "title": f"Class {class_name} UCC base for CCA",
            "type": "money", "section": f"class_{class_name}",
            "source": {"kind": "computed",
                       "formula": (
                           f"non_neg(line('uccc_class_{class_name}_open') + "
                           f"line('additions_class_{class_name}') * {accii_factor} - "
                           f"line('dispositions_class_{class_name}_proceeds'))"
                       )}
        },
        f"cca_class_{class_name}": {
            "title": f"Class {class_name} CCA ({rate*100:.0f}%)",
            "type": "money", "section": f"class_{class_name}",
            "source": {"kind": "computed",
                       "formula": (
                           f"if_else(line('class_{class_name}_is_closed'), 0, "
                           f"line('uccc_class_{class_name}_for_cca') * {rate})"
                       )}
        },
        f"uccc_class_{class_name}_close": {
            "title": f"Class {class_name} UCC closing",
            "type": "money", "section": f"class_{class_name}",
            "state_out_key": state_key,
            "source": {"kind": "computed",
                       "formula": (
                           f"if_else(line('class_{class_name}_is_closed'), 0, "
                           f"non_neg(line('uccc_class_{class_name}_pre_cca') - line('cca_class_{class_name}')))"
                       )}
        },
    }


# Special: Class 54 (zero-emission passenger) has a $61,000 first-year ceiling
# and 100% bonus first year on first $61K of cost (vs 30% rate for excess).
# We model the 100% bonus as a separate addition rule.
def build_class_54() -> dict:
    """Class 54: zero-emission passenger, 30% with $61K cap and 100% on first $61K."""
    return {
        "uccc_class_54_open": {
            "title": "Class 54 UCC opening",
            "type": "money", "section": "class_54",
            "source": {"kind": "computed", "formula": "state('corp_class_54_ucc')"}
        },
        "additions_class_54": {
            "title": "Class 54 additions (zero-emission passenger vehicles)",
            "type": "money", "section": "class_54",
            "source": {"kind": "manual_entry"}
        },
        "additions_class_54_bonus_eligible": {
            "title": "Class 54 — first-year 100% bonus (capped per-vehicle at $61K)",
            "type": "money", "section": "class_54",
            "source": {"kind": "computed",
                       "formula": "min(line('additions_class_54'), filing('class_54_eligible_bonus'))",
                       "comment": "100% first-year writeoff of the first $61K per qualifying vehicle (declining post-2024)."}
        },
        "dispositions_class_54_proceeds": {
            "title": "Class 54 disposition proceeds",
            "type": "money", "section": "class_54",
            "source": {"kind": "manual_entry"}
        },
        "class_54_is_closed": {
            "title": "Class 54 closed?",
            "type": "boolean", "section": "class_54",
            "source": {"kind": "computed",
                       "formula": "filing('class_54_closed')"}
        },
        "cca_class_54": {
            "title": "Class 54 CCA (100% bonus + 30% on residual)",
            "type": "money", "section": "class_54",
            "source": {"kind": "computed",
                       "formula": (
                           "if_else(line('class_54_is_closed'), 0, "
                           "line('additions_class_54_bonus_eligible') + "
                           "non_neg(line('uccc_class_54_open') + "
                           "(line('additions_class_54') - line('additions_class_54_bonus_eligible')) * 1.5 - "
                           "line('dispositions_class_54_proceeds')) * 0.30)"
                       )}
        },
        "uccc_class_54_close": {
            "title": "Class 54 UCC closing",
            "type": "money", "section": "class_54",
            "state_out_key": "corp_class_54_ucc",
            "source": {"kind": "computed",
                       "formula": (
                           "if_else(line('class_54_is_closed'), 0, "
                           "non_neg(line('uccc_class_54_open') + line('additions_class_54') - "
                           "line('dispositions_class_54_proceeds') - line('cca_class_54')))"
                       )}
        },
    }


CLASSES_STD = {
    "1": (0.04, True),
    "8": (0.20, True),
    "10": (0.30, True),
    "12": (1.00, False),
    "14_1": (0.05, True),
    "39": (0.25, True),
    "50": (0.55, True),
    "52": (1.00, False),
    "53": (0.50, True),
    "55": (0.40, True),
}


def build_full_sch8():
    sch_8 = {
        "form_code": "T2_SCHEDULE_8",
        "title": "Schedule 8 — Capital Cost Allowance (11 classes + recapture/terminal loss)",
        "form_type": "corp_schedule",
        "feeds_form": "T2",
        "feeds_lines": ["8050"],
        "applicable_years": list(range(2018, 2027)),
        "lines": {}
    }

    for cls, (rate, accii) in CLASSES_STD.items():
        sch_8["lines"].update(build_class(cls, rate, accii))

    # Class 54 special handling
    sch_8["lines"].update(build_class_54())

    all_classes = list(CLASSES_STD.keys()) + ["54"]
    cca_terms = " + ".join([f"line('cca_class_{c}')" for c in all_classes])
    recap_terms = " + ".join([f"line('recapture_class_{c}')" for c in CLASSES_STD.keys()])
    terml_terms = " + ".join([f"line('terminal_loss_class_{c}')" for c in CLASSES_STD.keys()])

    sch_8["lines"]["total_cca_claimed"] = {
        "title": "Total CCA claimed (T2 line 8050)",
        "type": "money", "section": "totals",
        "source": {"kind": "computed", "formula": cca_terms, "feeds_t2_line": "8050"}
    }
    sch_8["lines"]["total_recapture"] = {
        "title": "Total CCA recapture",
        "type": "money", "section": "totals",
        "source": {"kind": "computed", "formula": recap_terms}
    }
    sch_8["lines"]["total_terminal_loss"] = {
        "title": "Total CCA terminal loss",
        "type": "money", "section": "totals",
        "source": {"kind": "computed", "formula": terml_terms}
    }

    p = OUT / "t2_schedule_8.declarative.json"
    p.write_text(json.dumps(sch_8, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {p.name}: {len(sch_8['lines'])} lines, 11 classes")


if __name__ == "__main__":
    build_full_sch8()
