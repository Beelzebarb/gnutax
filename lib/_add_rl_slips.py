"""Add Quebec RL-1, RL-2, RL-3 slip schemas to lib/slips.json.

These are the Quebec relevés (statements) issued by employers/payers to
Quebec residents. The boxes feed TP-1 lines.

RL-1 — Employment and other income (analogous to T4)
RL-2 — Retirement and annuity income (analogous to T4A / T4RIF / T4RSP)
RL-3 — Investment income (analogous to T5)
"""
import json
from pathlib import Path

SLIPS_FILE = Path(__file__).resolve().parents[1] / "lib" / "slips.json"


RL_SLIPS = {
    "RL-1": {
        "title": "Revenu Québec Relevé 1 — Employment and other income",
        "source": "manual",
        "guides": ["RL-1 Guide"],
        "boxes": {
            "A": {"title": "Employment income (gross)",
                  "destination_tp1_lines": ["101"]},
            "B": {"title": "QPP contribution",
                  "destination_tp1_lines": ["207", "397"]},
            "C": {"title": "QPIP premium",
                  "destination_tp1_lines": ["451"]},
            "D": {"title": "Employee RPP contribution",
                  "destination_tp1_lines": ["205"]},
            "E": {"title": "Quebec income tax withheld",
                  "destination_tp1_lines": ["459"]},
            "F": {"title": "Union dues",
                  "destination_tp1_lines": ["248"]},
            "G": {"title": "Pensionable salary under the QPP",
                  "destination_tp1_lines": []},
            "H": {"title": "QPIP-insurable earnings",
                  "destination_tp1_lines": []},
            "I": {"title": "Salary subject to QPIP premium",
                  "destination_tp1_lines": []},
            "J": {"title": "Private health services plan contributions",
                  "destination_tp1_lines": []},
            "K": {"title": "Trips made by an employee in remote area",
                  "destination_tp1_lines": []},
            "L": {"title": "Other benefits",
                  "destination_tp1_lines": []},
            "M": {"title": "Commissions included in box A",
                  "destination_tp1_lines": []},
            "N": {"title": "Charitable donations made through payroll",
                  "destination_tp1_lines": ["395"]},
        }
    },
    "RL-2": {
        "title": "Revenu Québec Relevé 2 — Retirement and annuity income",
        "source": "manual",
        "guides": ["RL-2 Guide"],
        "boxes": {
            "A": {"title": "Pension income from RRIF / RRSP / DPSP",
                  "destination_tp1_lines": ["110"]},
            "B": {"title": "Other annuity / life income fund payments",
                  "destination_tp1_lines": ["110"]},
            "C": {"title": "QPP retirement benefits",
                  "destination_tp1_lines": ["108"]},
            "D": {"title": "QPP disability benefits",
                  "destination_tp1_lines": ["114"]},
            "E": {"title": "Death benefit (taxable)",
                  "destination_tp1_lines": []},
            "F": {"title": "Refund of unused contributions",
                  "destination_tp1_lines": []},
            "G": {"title": "Refund of premiums to surviving spouse",
                  "destination_tp1_lines": []},
            "J": {"title": "Quebec income tax withheld",
                  "destination_tp1_lines": ["459"]},
            "L": {"title": "Foreign pension income",
                  "destination_tp1_lines": []},
        }
    },
    "RL-3": {
        "title": "Revenu Québec Relevé 3 — Investment income",
        "source": "manual",
        "guides": ["RL-3 Guide"],
        "boxes": {
            "A1": {"title": "Actual ordinary dividends from Canadian corporations",
                   "destination_tp1_lines": ["120"]},
            "A2": {"title": "Actual eligible dividends from Canadian corporations",
                   "destination_tp1_lines": ["120"]},
            "B": {"title": "Taxable amount of ordinary dividends (A1 × 1.15)",
                  "destination_tp1_lines": []},
            "C": {"title": "Interest from Canadian sources",
                  "destination_tp1_lines": ["130"]},
            "D": {"title": "Foreign income (gross)",
                  "destination_tp1_lines": ["130"]},
            "E": {"title": "Foreign income tax withheld",
                  "destination_tp1_lines": []},
            "F": {"title": "Quebec income tax withheld",
                  "destination_tp1_lines": ["459"]},
            "G": {"title": "Capital gain dividends",
                  "destination_tp1_lines": ["128"]},
            "H": {"title": "Other investment income",
                  "destination_tp1_lines": ["130"]},
        }
    },
}


def main():
    d = json.loads(SLIPS_FILE.read_text(encoding="utf-8"))
    added = 0
    for code, info in RL_SLIPS.items():
        if code in d["slips"]:
            continue
        d["slips"][code] = info
        added += 1
    SLIPS_FILE.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Added {added} RL slips to {SLIPS_FILE.name}")


if __name__ == "__main__":
    main()
