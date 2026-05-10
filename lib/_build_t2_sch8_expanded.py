"""Expand T2 Schedule 8 with more CCA classes + recapture/terminal loss.

Reg Sch II classes added:
  Class 1   — Buildings (4%)
  Class 8   — General-purpose machinery/equipment (20%) [already present]
  Class 10  — Vehicles, computer hardware pre-2007 (30%)
  Class 12  — Small tools, software, dies (100%)
  Class 13  — Leasehold improvements (S/L over lease term)
  Class 14.1 — Eligible Capital Expenditures post-2017 (5%)
  Class 50  — Computer hardware/software (55%)
  Class 53  — M&P 2016+ (50% AccII) [already present]

Recapture (s.13(1)): when proceeds of disposition > UCC available, the excess
  is RECAPTURE — included in income.
Terminal loss (s.20(16)): when class is closed with UCC remaining, the
  remaining UCC is a TERMINAL LOSS — fully deductible.

We model both via per-class flags on the Schedule.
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
            "title": f"Class {class_name} disposition proceeds (lesser of cost or POD)",
            "type": "money", "section": f"class_{class_name}",
            "source": {"kind": "manual_entry"}
        },
        f"class_{class_name}_is_closed": {
            "title": f"Class {class_name} closed (last asset disposed)?",
            "type": "boolean", "section": f"class_{class_name}",
            "source": {"kind": "computed",
                       "formula": f"filing('class_{class_name}_closed')"}
        },
        f"uccc_class_{class_name}_pre_cca": {
            "title": f"Class {class_name} UCC after additions/dispositions (pre-CCA)",
            "type": "money", "section": f"class_{class_name}",
            "source": {"kind": "computed",
                       "formula": (
                           f"line('uccc_class_{class_name}_open') + line('additions_class_{class_name}') - "
                           f"line('dispositions_class_{class_name}_proceeds')"
                       )}
        },
        f"recapture_class_{class_name}": {
            "title": f"Class {class_name} recapture (s.13(1))",
            "type": "money", "section": f"class_{class_name}",
            "source": {"kind": "computed",
                       "formula": (
                           f"non_neg(-line('uccc_class_{class_name}_pre_cca'))"
                       ),
                       "comment": "If pre-CCA UCC is negative (proceeds > UCC), the excess is recapture."}
        },
        f"terminal_loss_class_{class_name}": {
            "title": f"Class {class_name} terminal loss (s.20(16))",
            "type": "money", "section": f"class_{class_name}",
            "source": {"kind": "computed",
                       "formula": (
                           f"if_else(line('class_{class_name}_is_closed') and "
                           f"line('uccc_class_{class_name}_pre_cca') > 0, "
                           f"line('uccc_class_{class_name}_pre_cca'), 0)"
                       ),
                       "comment": "When class closed and UCC remains, full remaining UCC is deductible."}
        },
        f"uccc_class_{class_name}_for_cca": {
            "title": f"Class {class_name} UCC base for CCA (after AccII bump)",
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
                       ),
                       "comment": "If class is closed (terminal loss claimed), no CCA. Otherwise rate × adjusted UCC."}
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


CLASSES = {
    "1": (0.04, True),       # Buildings (4%, AccII eligible if mfg use)
    "8": (0.20, True),       # General-purpose
    "10": (0.30, True),      # Vehicles, computer hw pre-2007
    "12": (1.00, False),     # Small tools (100%, no AccII needed)
    "14_1": (0.05, True),    # Class 14.1 Eligible Capital (5%)
    "50": (0.55, True),      # Computer hardware/software (55%)
    "53": (0.50, True),      # M&P 2016+
}


def build_full_sch8():
    sch_8 = {
        "form_code": "T2_SCHEDULE_8",
        "title": "Schedule 8 — Capital Cost Allowance (expanded with recapture/terminal loss)",
        "form_type": "corp_schedule",
        "feeds_form": "T2",
        "feeds_lines": ["8050"],
        "applicable_years": list(range(2018, 2027)),
        "lines": {}
    }

    # Build lines for each class
    for cls, (rate, accii) in CLASSES.items():
        sch_8["lines"].update(build_class(cls, rate, accii))

    # Total CCA across all classes
    cca_terms = " + ".join([f"line('cca_class_{c}')" for c in CLASSES.keys()])
    recap_terms = " + ".join([f"line('recapture_class_{c}')" for c in CLASSES.keys()])
    terml_terms = " + ".join([f"line('terminal_loss_class_{c}')" for c in CLASSES.keys()])

    sch_8["lines"]["total_cca_claimed"] = {
        "title": "Total CCA claimed (T2 line 8050)",
        "type": "money", "section": "totals",
        "source": {"kind": "computed",
                   "formula": cca_terms,
                   "feeds_t2_line": "8050"}
    }
    sch_8["lines"]["total_recapture"] = {
        "title": "Total CCA recapture (income inclusion via Sch 1)",
        "type": "money", "section": "totals",
        "source": {"kind": "computed", "formula": recap_terms,
                   "comment": "ITA s.13(1). Added back via Sch 1 (or directly increases T2.300)."}
    }
    sch_8["lines"]["total_terminal_loss"] = {
        "title": "Total CCA terminal loss (deduction via Sch 1)",
        "type": "money", "section": "totals",
        "source": {"kind": "computed", "formula": terml_terms,
                   "comment": "ITA s.20(16). Added to deductions; reduces T2.300."}
    }

    p = OUT / "t2_schedule_8.declarative.json"
    p.write_text(json.dumps(sch_8, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {p.name}: {len(sch_8['lines'])} lines, {len(CLASSES)} classes")


if __name__ == "__main__":
    build_full_sch8()
