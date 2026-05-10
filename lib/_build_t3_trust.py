"""Build T3 trust return declarative.

T3 = Trust Income Tax and Information Return. Filed by trustees.
Different return entirely from T1/T2.

Key concepts:
- Inter vivos trust (taxed at top federal rate flat — no graduated rates)
- Testamentary trust → Graduated Rate Estate (GRE, first 36 months only — graduated rates)
                    → Qualified Disability Trust (QDT — also gets graduated rates)
- Trust deducts income paid/payable to beneficiaries (issues T3 slips to them).
- Income retained in trust is taxed at trust level (top rate for non-GRE/QDT inter vivos; graduated for GRE/QDT).
- Capital gains, dividends, interest, foreign income flow through to T3 slips when paid out.
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "lib" / "forms"


def w(code: str, d: dict) -> None:
    p = OUT_DIR / f"{code.lower()}.declarative.json"
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  wrote {p.name}  ({len(d.get('lines', {}))} lines)")


t3 = {
    "form_code": "T3",
    "title": "T3 Trust Income Tax and Information Return",
    "form_type": "trust_return",
    "applicable_years": list(range(2018, 2027)),
    "structure": {
        "steps": [
            {"step": 1, "title": "Trust identification (type, fiscal period)"},
            {"step": 2, "title": "Total trust income"},
            {"step": 3, "title": "Net income (deductions)"},
            {"step": 4, "title": "Allocations to beneficiaries (issues T3 slips)"},
            {"step": 5, "title": "Trust taxable income"},
            {"step": 6, "title": "Tax payable"},
        ],
    },
    "notes": "ITA s.104-108 govern trusts. Filed annually by trustee.",
    "lines": {
        # Identification
        "trust_type": {"title": "Type of trust",
                          "type": "code", "source": {"kind": "manual_entry"},
                          "comment": "1=inter vivos, 2=testamentary GRE, 3=testamentary other, 4=QDT, 5=spousal, 6=alter ego, 7=unit trust, 8=communal organization, etc."},
        "tax_year_end": {"title": "Tax year end (calendar year for inter vivos; can be off-calendar for GRE)",
                            "type": "date", "source": {"kind": "manual_entry"}},

        # Total trust income (Step 2)
        "01": {"title": "Taxable capital gains", "type": "money", "source": {"kind": "manual_entry"}},
        "02": {"title": "Pension income", "type": "money", "source": {"kind": "manual_entry"}},
        "03": {"title": "Actual amount of dividends from taxable Canadian corporations",
                 "type": "money", "source": {"kind": "manual_entry"}},
        "04": {"title": "Foreign business income", "type": "money", "source": {"kind": "manual_entry"}},
        "05": {"title": "Foreign non-business income", "type": "money", "source": {"kind": "manual_entry"}},
        "06": {"title": "Other investment income (interest)", "type": "money", "source": {"kind": "manual_entry"}},
        "07": {"title": "Business income", "type": "money", "source": {"kind": "manual_entry"}},
        "08": {"title": "Net rental income", "type": "money", "source": {"kind": "manual_entry"}},
        "10": {"title": "Other income", "type": "money", "source": {"kind": "manual_entry"}},
        "11": {"title": "Total income before allocations",
                 "type": "money",
                 "source": {"kind": "computed",
                             "formula": "line('01') + line('02') + line('03') + line('04') + line('05') + line('06') + line('07') + line('08') + line('10')"}},

        # Allocations to beneficiaries (Step 4)
        "23": {"title": "Total income allocated/designated to beneficiaries (deductible to trust)",
                 "type": "money", "source": {"kind": "manual_entry"},
                 "comment": "Issued via T3 slips to each beneficiary. Reduces trust taxable income dollar-for-dollar."},
        "24": {"title": "Net income for trust = total income - amounts allocated",
                 "type": "money",
                 "source": {"kind": "computed",
                             "formula": "non_neg(line('11') - line('23'))"}},

        # Tax calculation (Step 6)
        "47": {"title": "Tax payable",
                 "type": "money",
                 "source": {"kind": "computed",
                             "formula": "if_else(line('trust_type') == 2 or line('trust_type') == 4, apply_brackets(line('24'), rates.federal.tax_brackets), line('24') * 0.33)",
                             "comment": "Per ITA s.122(1): GRE (type 2) and QDT (type 4) use graduated rates; all other trusts (inter vivos, testamentary other, spousal, alter ego) pay flat 33% federal."}},
    },
}
w("t3", t3)


print("T3 trust declarative written.")
