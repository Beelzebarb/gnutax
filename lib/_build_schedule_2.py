"""Build Schedule 2 — Federal Amounts Transferred from Spouse / Common-Law Partner.

Per ITA s.118.8, a filer can claim portions of certain non-refundable credits
that the spouse couldn't fully use against their own tax. The transferable
items are:

  Line 35200 — Age amount (s.118(2))
  Line 35300 — Pension income amount (s.118(3))
  Line 35500 — Disability amount (s.118.3)
  Line 36000 — Tuition amount (s.118.81), max $5,000 transferred
  Line 35700 — Canada caregiver amount for infirm spouse

  Line 36100 = sum of these transfers, then reduced if spouse has tax
              payable (i.e., the spouse used some of these credits themselves).

  Line 36100 → T1 line 32600.

Filing flags used (entered by the filer with the spouse's information):
  spouse_age_amount_transfer       — already-prorated transferable age amount
  spouse_pension_amount_transfer   — already-prorated pension amount
  spouse_disability_amount_transfer
  spouse_tuition_transfer          — capped at 5,000 by spouse's worksheet
  spouse_caregiver_for_infirm_spouse_transfer
  spouse_net_income_minus_credits  — used to reduce total if spouse has
                                     remaining tax base (handled at filer
                                     level by entering accurate transfer amts)
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "lib" / "forms"


schedule_2 = {
    "form_code": "Schedule_2",
    "title": "Federal Amounts Transferred from Your Spouse or Common-Law Partner",
    "form_type": "schedule",
    "feeds_form": "T1",
    "feeds_lines": ["32600"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "ITA s.118.8. Allows transfer of UNUSED portion of spouse's age, pension, "
        "disability, tuition, and infirm-spouse caregiver credits. "
        "Filing flags should reflect spouse's UNUSED amount (i.e., post their own "
        "tax reduction). Filer enters those amounts; engine totals and feeds T1.32600."
    ),
    "lines": {
        "35200": {
            "title": "Age amount transferred from spouse (line 35200)",
            "type": "money",
            "section": "schedule_2_age",
            "eligibility": {"marital_status_in": ["married", "common_law"]},
            "source": {
                "kind": "computed",
                "formula": "filing('spouse_age_amount_transfer')",
                "comment": "ITA s.118(2). Transferable age amount = unused portion of spouse's age credit. Filer enters spouse's residual."
            }
        },
        "35300": {
            "title": "Pension income amount transferred from spouse (line 35300)",
            "type": "money",
            "section": "schedule_2_pension",
            "eligibility": {"marital_status_in": ["married", "common_law"]},
            "source": {
                "kind": "computed",
                "formula": "filing('spouse_pension_amount_transfer')",
                "comment": "ITA s.118(3). Up to $2,000 of spouse's pension income amount, less what spouse claimed themselves."
            }
        },
        "35500": {
            "title": "Disability amount transferred from spouse (line 35500)",
            "type": "money",
            "section": "schedule_2_disability",
            "eligibility": {"marital_status_in": ["married", "common_law"]},
            "source": {
                "kind": "computed",
                "formula": "filing('spouse_disability_amount_transfer')",
                "comment": "ITA s.118.3. Disability amount unused by spouse (T2201 must be on file with CRA)."
            }
        },
        "35700": {
            "title": "Canada caregiver amount for infirm spouse (line 35700)",
            "type": "money",
            "section": "schedule_2_caregiver",
            "eligibility": {"marital_status_in": ["married", "common_law"]},
            "source": {
                "kind": "computed",
                "formula": "filing('spouse_caregiver_infirm_transfer')",
                "comment": "ITA s.118(1)(b.1)/(d). Caregiver amount where spouse is dependent due to infirmity."
            }
        },
        "36000": {
            "title": "Tuition amount transferred from spouse (line 36000)",
            "type": "money",
            "section": "schedule_2_tuition",
            "eligibility": {"marital_status_in": ["married", "common_law"]},
            "source": {
                "kind": "computed",
                "formula": "min(filing('spouse_tuition_transfer'), 5000)",
                "comment": "ITA s.118.81. Lifetime cap is $5,000 per spouse per year (designation by spouse on their Schedule 11)."
            }
        },
        "36100": {
            "title": "Total amounts transferred from spouse (line 36100 → T1.32600)",
            "type": "money",
            "section": "schedule_2_total",
            "eligibility": {"marital_status_in": ["married", "common_law"]},
            "source": {
                "kind": "computed",
                "formula": (
                    "line('35200') + line('35300') + line('35500') + "
                    "line('35700') + line('36000')"
                ),
                "feeds_t1_line": "32600",
                "comment": "Sum of all transferable amounts. Feeds T1 line 32600 (Amounts transferred from spouse)."
            }
        }
    }
}


if __name__ == "__main__":
    p = OUT_DIR / "schedule_2.declarative.json"
    p.write_text(json.dumps(schedule_2, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {p.name}: {len(schedule_2['lines'])} lines")
