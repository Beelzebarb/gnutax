"""Build T2209 — Federal Foreign Tax Credits.

Per ITA s.126, foreign tax credit is per-country and split between:
  - Non-business income FTC (s.126(1)): lesser of foreign tax paid or
    Canadian tax otherwise payable on that income.
  - Business income FTC (s.126(2)): same formula but on business income;
    excess can be carried 3 yrs back / 10 yrs forward (s.126(2.21)).

Non-business excess is NOT carryforwardable — use it or lose it.

Filer enters per-country foreign income/tax via filing flags:
  - foreign_income_country_1, foreign_tax_country_1, foreign_business_country_1 (bool)
  - foreign_income_country_2, foreign_tax_country_2, foreign_business_country_2
  - up to 5 countries (most filers have 1-2)

Engine sums the non-business and business FTCs separately and feeds T1.40500.
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "lib" / "forms"


# Build country FTC slots (1-5)
def country_lines(idx: int) -> dict:
    flag = lambda k: f"filing('{k}_country_{idx}')"
    return {
        f"country_{idx}_foreign_income": {
            "title": f"Country {idx} — Foreign income",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                        "formula": flag("foreign_income"),
                        "comment": f"Country {idx} non-business OR business foreign income."}
        },
        f"country_{idx}_foreign_tax": {
            "title": f"Country {idx} — Foreign tax paid",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                        "formula": flag("foreign_tax"),
                        "comment": f"Foreign income tax actually paid to country {idx}."}
        },
        f"country_{idx}_canadian_proportional": {
            "title": f"Country {idx} — Canadian tax on this income (proportional)",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                        "formula": (
                            f"line('country_{idx}_foreign_income') / "
                            "max(1, line('T1', 23600)) * line('T1', 40400)"
                        ),
                        "comment": "ITA s.126(1)/(2) cap: foreign income / net income × Canadian basic federal tax."}
        },
        f"country_{idx}_ftc": {
            "title": f"Country {idx} — FTC available",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                        "formula": (
                            f"min(line('country_{idx}_foreign_tax'), "
                            f"line('country_{idx}_canadian_proportional'))"
                        ),
                        "comment": "FTC = lesser of foreign tax paid or Canadian tax cap."}
        },
        f"country_{idx}_is_business": {
            "title": f"Country {idx} — Is business income? (for carryforward eligibility)",
            "type": "boolean", "section": f"country_{idx}",
            "source": {"kind": "computed",
                        "formula": flag("foreign_business"),
                        "comment": "Business: 3yr back / 10yr forward CF. Non-business: no CF."}
        },
        f"country_{idx}_business_excess": {
            "title": f"Country {idx} — Business excess (for CF)",
            "type": "money", "section": f"country_{idx}",
            "source": {"kind": "computed",
                        "formula": (
                            f"if_else(line('country_{idx}_is_business'), "
                            f"non_neg(line('country_{idx}_foreign_tax') - "
                            f"line('country_{idx}_ftc')), 0)"
                        )}
        },
    }


t2209 = {
    "form_code": "T2209",
    "title": "Federal Foreign Tax Credits (T2209)",
    "form_type": "supplementary_t1",
    "feeds_form": "T1",
    "feeds_lines": ["40500"],
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "Per-country FTC split between non-business (s.126(1)) and business "
        "(s.126(2)). Lesser of foreign tax paid or Canadian tax cap on that "
        "income. Business excess carries 3yr back / 10yr forward; non-business "
        "is use-it-or-lose-it."
    ),
    "lines": {}
}

# Add 5 country slots
for i in range(1, 6):
    t2209["lines"].update(country_lines(i))

# Total FTC across all countries
t2209["lines"]["total_ftc"] = {
    "title": "Total federal foreign tax credit (T1.40500)",
    "type": "money", "section": "total",
    "source": {"kind": "computed",
                "formula": (
                    "line('country_1_ftc') + line('country_2_ftc') + "
                    "line('country_3_ftc') + line('country_4_ftc') + "
                    "line('country_5_ftc')"
                ),
                "feeds_t1_line": "40500",
                "comment": "Sum of FTCs across all countries."}
}

# Total business excess (for CF — would feed a separate carryover line)
t2209["lines"]["total_business_excess"] = {
    "title": "Total business FTC excess (carryforward)",
    "type": "money", "section": "total",
    "state_out_key": "ftc_business_cf",
    "source": {"kind": "computed",
                "formula": (
                    "line('country_1_business_excess') + line('country_2_business_excess') + "
                    "line('country_3_business_excess') + line('country_4_business_excess') + "
                    "line('country_5_business_excess')"
                ),
                "comment": "ITA s.126(2.21). Carries 10 yrs forward, 3 yrs back via T1 reassessment."}
}


def patch_t1_40500():
    """Wire T1.40500 to read from T2209."""
    p = OUT_DIR / "t1.declarative.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["lines"]["40500"]["source"] = {
        "kind": "computed",
        "formula": "line('T2209', 'total_ftc')",
        "comment": "ITA s.126(1)/(2). Per-country FTC computed on T2209."
    }
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Patched T1.40500 to read from T2209")


if __name__ == "__main__":
    p = OUT_DIR / "t2209.declarative.json"
    p.write_text(json.dumps(t2209, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {p.name}: {len(t2209['lines'])} lines")
    patch_t1_40500()
