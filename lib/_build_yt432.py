"""Build Form YT432 — Yukon First Nations Tax declarative.

For Yukon residents who are citizens of a self-governing Yukon First Nation
AND resided on settlement land at year-end. Splits federal + YT tax between
the federal/YT governments and the First Nation per personal-income-tax
administration agreements.

Form YT432:
  Line 1 (43200 input): federal basic tax (T1 line 42900)
  Line 2: federal abatement rate × Line 1
  Line 3: feeds T1 line 44100 (federal refundable FN abatement)
  Line 4: YT tax (Form YT428 line 74)
  Line 5: YT FN credit rate × Line 4
  Line 6: feeds Form YT428 line 75 (subtracts from YT tax)
  Line 7 (43200 output): sum of 3 + 6 → T1 line 43200

Rates are NEGOTIATED per First Nation. Common rates are 75% federal abatement
and 95% YT credit, but vary. User specifies via filing flags:
  - is_yt_first_nations: boolean
  - yt_fn_abatement_rate: 0..1 (default 0.75 if FN, else 0)
  - yt_fn_credit_rate: 0..1 (default 0.95 if FN, else 0)
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "lib" / "forms"


yt432 = {
    "form_code": "YT432",
    "title": "Yukon First Nations Tax (Form YT432)",
    "form_type": "supplementary_t1",
    "applicable_years": list(range(2018, 2027)),
    "feeds_form": "T1",
    "notes": "Reduces federal + YT tax payable for citizens of a self-governing Yukon First Nation residing on settlement land. Rates negotiated per Nation.",
    "lines": {
        "fn_abatement": {
            "title": "Federal refundable First Nations abatement (line 3 → T1.44100)",
            "type": "money",
            "section": "yt432_step1",
            "source": {
                "kind": "computed",
                "formula": "if_else(filing('is_yt_first_nations'), line('T1', 42900) * filing('yt_fn_abatement_rate'), 0)",
                "feeds_t1_line": "44100",
                "comment": "ITA s.120(2.1) and Yukon FN tax administration agreements. Default rate ~0.75; varies per Nation."
            }
        },
        "yt_fn_credit": {
            "title": "Yukon First Nations income tax credit (line 6 → reduces YT428)",
            "type": "money",
            "section": "yt432_step2",
            "source": {
                "kind": "computed",
                "formula": "if_else(filing('is_yt_first_nations'), line('FORM_428_YT', 42800) * filing('yt_fn_credit_rate'), 0)",
                "comment": "Yukon Income Tax Act and FN tax administration agreements. Default rate ~0.95; varies per Nation."
            }
        },
        "yt432_total": {
            "title": "Yukon First Nations tax (T1 line 43200)",
            "type": "money",
            "section": "yt432_total",
            "source": {
                "kind": "computed",
                "formula": "line('fn_abatement') + line('yt_fn_credit')",
                "feeds_t1_line": "43200",
                "comment": "Sum of federal abatement + YT credit, feeds T1 line 43200."
            }
        }
    }
}


if __name__ == "__main__":
    p = OUT_DIR / "yt432.declarative.json"
    p.write_text(json.dumps(yt432, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {p.name}: {len(yt432['lines'])} lines")
