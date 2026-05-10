"""Build T1A (Loss Carryback) + T90 (Indian Act Exempt Income) declaratives.

Both are user-driven supplementary forms that don't change the current-year
computation directly — they're requests / declarations with downstream impact.
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "lib" / "forms"


# ---------------- T1A: Request for Loss Carryback ----------------
# Filed when a filer has a current-year non-capital, capital, or restricted
# farm loss that they want applied AGAINST PRIOR-YEAR INCOME (3-year window).
# Doesn't change the current-year T1 calc — triggers a CRA reassessment of
# prior years.
t1a = {
    "form_code": "T1A",
    "title": "Request for Loss Carryback (Form T1A)",
    "form_type": "supplementary_request",
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "Per ITA s.111(1): non-capital losses carry back 3 years (forward 20). "
        "Capital losses carry back 3 years (forward indefinitely). "
        "Restricted farm losses carry back 3 years (forward 20). "
        "Filing T1A requests CRA reassess prior years and refund the difference."
    ),
    "lines": {
        # Capital loss portion to carry back to each of 3 prior years
        "capital_loss_carryback_year_minus_1": {
            "title": "Capital loss to carry back to prior year (line 67100)",
            "type": "money", "section": "t1a_capital",
            "source": {"kind": "manual_entry"}
        },
        "capital_loss_carryback_year_minus_2": {
            "title": "Capital loss to carry back to year minus 2 (line 67110)",
            "type": "money", "section": "t1a_capital",
            "source": {"kind": "manual_entry"}
        },
        "capital_loss_carryback_year_minus_3": {
            "title": "Capital loss to carry back to year minus 3 (line 67120)",
            "type": "money", "section": "t1a_capital",
            "source": {"kind": "manual_entry"}
        },
        # Non-capital loss carryback
        "noncap_loss_carryback_year_minus_1": {
            "title": "Non-capital loss to carry back to prior year (line 67200)",
            "type": "money", "section": "t1a_noncap",
            "source": {"kind": "manual_entry"}
        },
        "noncap_loss_carryback_year_minus_2": {
            "title": "Non-capital loss to carry back to year minus 2 (line 67210)",
            "type": "money", "section": "t1a_noncap",
            "source": {"kind": "manual_entry"}
        },
        "noncap_loss_carryback_year_minus_3": {
            "title": "Non-capital loss to carry back to year minus 3 (line 67220)",
            "type": "money", "section": "t1a_noncap",
            "source": {"kind": "manual_entry"}
        },
        # Restricted farm loss carryback
        "farm_loss_carryback_year_minus_1": {
            "title": "Restricted farm loss to carry back to prior year (line 67300)",
            "type": "money", "section": "t1a_farm",
            "source": {"kind": "manual_entry"}
        },
        # Total carryback request
        "t1a_total_carryback": {
            "title": "Total loss carryback requested",
            "type": "money", "section": "t1a_total",
            "source": {"kind": "computed",
                        "formula": (
                            "line('capital_loss_carryback_year_minus_1') + "
                            "line('capital_loss_carryback_year_minus_2') + "
                            "line('capital_loss_carryback_year_minus_3') + "
                            "line('noncap_loss_carryback_year_minus_1') + "
                            "line('noncap_loss_carryback_year_minus_2') + "
                            "line('noncap_loss_carryback_year_minus_3') + "
                            "line('farm_loss_carryback_year_minus_1')"
                        ),
                        "comment": "Total losses requested for carryback. Engine doesn't apply these to current year — they trigger CRA reassessment of prior years."}
        }
    }
}


# ---------------- T90: Income Exempt under the Indian Act ----------------
# Filed by Status Indians whose income earned on a reserve is exempt under
# s.87 of the Indian Act and s.81(1)(a) of the Income Tax Act.
t90 = {
    "form_code": "T90",
    "title": "Income Exempt from Tax under the Indian Act (Form T90)",
    "form_type": "supplementary_disclosure",
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "ITA s.81(1)(a) and Indian Act s.87. Exempted income is REPORTED but not "
        "TAXED. Used for CWB, GST credit, and other benefits eligibility. "
        "Does NOT reduce taxable income directly — it's already excluded from line 15000."
    ),
    "lines": {
        "exempt_employment_income": {
            "title": "Exempt employment income (line 1)",
            "type": "money", "section": "t90_employment",
            "source": {"kind": "manual_entry",
                        "comment": "Employment income earned on reserve (s.81(1)(a) ITA). Must work + employer on reserve, OR specific Connecting Factors test."}
        },
        "exempt_self_employment_income": {
            "title": "Exempt self-employment income (line 2)",
            "type": "money", "section": "t90_employment",
            "source": {"kind": "manual_entry",
                        "comment": "Self-employment income earned on reserve."}
        },
        "exempt_pension_other": {
            "title": "Exempt pension and other income (line 3)",
            "type": "money", "section": "t90_other",
            "source": {"kind": "manual_entry"}
        },
        "exempt_total": {
            "title": "Total exempt income (line 4)",
            "type": "money", "section": "t90_total",
            "source": {"kind": "computed",
                        "formula": (
                            "line('exempt_employment_income') + "
                            "line('exempt_self_employment_income') + "
                            "line('exempt_pension_other')"
                        ),
                        "comment": "Sum of all exempt income — used for CWB benefit eligibility and other CRA-administered benefits."}
        }
    }
}


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for code, payload in [("t1a", t1a), ("t90", t90)]:
        p = OUT_DIR / f"{code}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
