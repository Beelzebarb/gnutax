"""Add remaining slip schemas to lib/slips.json:

T3       — Statement of Trust Income Allocations (beneficiary slip)
T5013    — Statement of Partnership Income (limited partners)
T4PS     — Statement of Employee Profit-Sharing Plan Allocations
T5018    — Statement of Contract Payments (subcontractor income)
TL11A    — Tuition and Enrolment Certificate — University outside Canada
TL11B    — Tuition Fees — Commuter to U.S.
TL11C    — Tuition Fees — Commuter to Canadian post-secondary (uncommon)
TL11D    — Tuition Fees — Educational institutions outside Canada
"""
import json
from pathlib import Path

SLIPS_FILE = Path(__file__).resolve().parents[1] / "lib" / "slips.json"


NEW_SLIPS = {
    "T3": {
        "title": "Statement of Trust Income Allocations and Designations",
        "source": "manual",
        "guides": ["T3 Guide"],
        "boxes": {
            "21": {"title": "Capital gains",
                   "destination_t1_lines": []},
            "22": {"title": "Lump-sum pension payment",
                   "destination_t1_lines": []},
            "23": {"title": "Actual amount of dividends — eligible",
                   "destination_t1_lines": []},
            "24": {"title": "Taxable amount of dividends — eligible",
                   "destination_t1_lines": ["12000"]},
            "25": {"title": "Foreign business income",
                   "destination_t1_lines": ["13500"]},
            "26": {"title": "Other income",
                   "destination_t1_lines": ["13000"]},
            "32": {"title": "Taxable amount of dividends other than eligible",
                   "destination_t1_lines": ["12010"]},
            "39": {"title": "Dividend tax credit — eligible",
                   "destination_t1_lines": ["40425"]},
            "47": {"title": "Insurance segregated fund capital gains/losses",
                   "destination_t1_lines": []},
            "49": {"title": "Actual amount of dividends other than eligible",
                   "destination_t1_lines": []},
            "50": {"title": "Eligible pension income",
                   "destination_t1_lines": []},
            "51": {"title": "Dividend tax credit — other than eligible",
                   "destination_t1_lines": ["40425"]},
        }
    },
    "T5013": {
        "title": "Statement of Partnership Income",
        "source": "manual",
        "guides": ["T5013 Guide"],
        "boxes": {
            "104": {"title": "Limited partner's net business income (loss)",
                    "destination_t1_lines": ["12200"]},
            "107": {"title": "Limited partner's farming income (loss)",
                    "destination_t1_lines": []},
            "110": {"title": "Limited partner's rental income (loss)",
                    "destination_t1_lines": []},
            "118": {"title": "Gross business income",
                    "destination_t1_lines": []},
            "120": {"title": "Professional income",
                    "destination_t1_lines": []},
            "151": {"title": "Capital gains (losses)",
                    "destination_t1_lines": []},
            "210": {"title": "Carrying charges and interest expense",
                    "destination_t1_lines": ["22100"]},
            "166": {"title": "Eligible dividends from Canadian corporations (taxable)",
                    "destination_t1_lines": ["12000"]},
            "167": {"title": "Other than eligible dividends from Canadian corps (taxable)",
                    "destination_t1_lines": ["12010"]},
            "171": {"title": "Foreign tax paid on non-business income",
                    "destination_t1_lines": ["40500"]},
            "172": {"title": "Foreign tax paid on business income",
                    "destination_t1_lines": ["40500"]},
        }
    },
    "T4PS": {
        "title": "Statement of Employee Profit-Sharing Plan Allocations",
        "source": "manual",
        "guides": ["T4PS Guide"],
        "boxes": {
            "30": {"title": "Capital gains (losses)",
                   "destination_t1_lines": []},
            "34": {"title": "Eligible dividends — taxable amount",
                   "destination_t1_lines": ["12000"]},
            "35": {"title": "Other than eligible dividends — taxable amount",
                   "destination_t1_lines": ["12010"]},
            "37": {"title": "Foreign non-business income",
                   "destination_t1_lines": ["12100"]},
            "38": {"title": "Foreign business income",
                   "destination_t1_lines": ["13500"]},
            "39": {"title": "Foreign non-business tax paid",
                   "destination_t1_lines": ["40500"]},
            "41": {"title": "Employees profit-sharing plan contributions (excess)",
                   "destination_t1_lines": []},
            "35-employer": {"title": "Employer contribution to EPSP",
                            "destination_t1_lines": ["10400"]},
        }
    },
    "T5018": {
        "title": "Statement of Contract Payments",
        "source": "manual",
        "guides": ["T5018 Guide"],
        "boxes": {
            "22": {"title": "Construction subcontractor payments",
                   "destination_t1_lines": ["13499"]},
        }
    },
    "TL11A": {
        "title": "Tuition and Enrolment Certificate — University Outside Canada",
        "source": "manual",
        "guides": ["TL11A Guide"],
        "boxes": {
            "A": {"title": "Eligible tuition fees",
                  "destination_t1_lines": ["32300"]},
            "B": {"title": "Number of months of study",
                  "destination_t1_lines": []},
        }
    },
    "TL11B": {
        "title": "Tuition Fees — U.S. Commuter Status",
        "source": "manual",
        "guides": ["TL11B Guide"],
        "boxes": {
            "A": {"title": "Eligible tuition fees",
                  "destination_t1_lines": ["32300"]},
            "B": {"title": "Number of months of study",
                  "destination_t1_lines": []},
        }
    },
    "TL11C": {
        "title": "Tuition Fees — Commuter to Canadian Institution",
        "source": "manual",
        "guides": ["TL11C Guide"],
        "boxes": {
            "A": {"title": "Eligible tuition fees",
                  "destination_t1_lines": ["32300"]},
            "B": {"title": "Number of months of study",
                  "destination_t1_lines": []},
        }
    },
    "TL11D": {
        "title": "Tuition Fees — Educational Institutions Outside Canada (Other)",
        "source": "manual",
        "guides": ["TL11D Guide"],
        "boxes": {
            "A": {"title": "Eligible tuition fees",
                  "destination_t1_lines": ["32300"]},
            "B": {"title": "Number of months of study",
                  "destination_t1_lines": []},
        }
    },
}


def main():
    d = json.loads(SLIPS_FILE.read_text(encoding="utf-8"))
    added = 0
    for code, info in NEW_SLIPS.items():
        if code in d["slips"]:
            continue
        d["slips"][code] = info
        added += 1
    SLIPS_FILE.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Added {added} slip schemas: {list(NEW_SLIPS.keys())}")


if __name__ == "__main__":
    main()
