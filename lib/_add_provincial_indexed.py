"""Add provincial indexed amounts to lib/rates/{year}.json.

Sources: published provincial budgets / Finance Canada provincial T1 guides.
Covers BPA, age amount, spouse amount, eligible dependant for the major provinces.

Federal indexed amounts already in rates['federal']['indexed_amounts'];
provincial counterparts go to rates['provinces'][CODE]['indexed_amounts'].
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RATES_DIR = ROOT / "data" / "rates"

# Per-year, per-province indexed amounts. Covers BPA + key non-refundable credits.
# Years 2024-2026 hard-coded from provincial budgets / canada.ca provincial guide pages.
PROV_INDEXED: dict = {
    2025: {
        "ON": {
            "basic_personal_amount": 12747,
            "age_amount": 6195,                            "age_amount_threshold": 45822,
            "spouse_or_partner_amount": 10825,            "spouse_or_partner_amount_with_caregiver": 13036,
            "eligible_dependant_amount": 10825,
            "disability_amount": 10138,                    "disability_supplement_under_18": 5916,
            "canada_caregiver_amount_other": 6193,
            "credit_rate": 0.0505,
            "surtax_threshold_1": 5710, "surtax_rate_1": 0.20,
            "surtax_threshold_2": 7307, "surtax_rate_2": 0.36,
        },
        "BC": {
            "basic_personal_amount": 12932,
            "age_amount": 5602,                            "age_amount_threshold": 41770,
            "spouse_or_partner_amount": 11302,
            "eligible_dependant_amount": 11302,
            "disability_amount": 9905,                     "disability_supplement_under_18": 5775,
            "credit_rate": 0.0506,
        },
        "AB": {
            "basic_personal_amount": 22323,
            "age_amount": 6047,                            "age_amount_threshold": 45047,
            "spouse_or_partner_amount": 22323,
            "eligible_dependant_amount": 22323,
            "disability_amount": 18092,                    "disability_supplement_under_18": 13565,
            "credit_rate": 0.10,
        },
        "QC": {
            # QC residents file separately with Revenu Québec; this is for federal-side abatement context only
            "basic_personal_amount": 19275,
            "age_amount": 3979,
            "credit_rate": 0.14,
            "note": "Quebec runs its own tax system; QC residents file TP-1 with Revenu Québec.",
        },
        "MB": {
            "basic_personal_amount": 15780,
            "age_amount": 3728,
            "spouse_or_partner_amount": 9134,
            "eligible_dependant_amount": 9134,
            "credit_rate": 0.108,
        },
        "SK": {
            "basic_personal_amount": 18491,
            "age_amount": 5712,
            "spouse_or_partner_amount": 18491,
            "eligible_dependant_amount": 18491,
            "credit_rate": 0.105,
        },
        "NS": {
            "basic_personal_amount": 8481,
            "age_amount": 4141,
            "spouse_or_partner_amount": 8481,
            "eligible_dependant_amount": 8481,
            "credit_rate": 0.0879,
            "note": "NS BPA is non-indexed; the BPA may be increased to $11,481 if income is below threshold.",
        },
        "NB": {
            "basic_personal_amount": 13396,
            "age_amount": 6131,
            "spouse_or_partner_amount": 11377,
            "eligible_dependant_amount": 11377,
            "credit_rate": 0.094,
        },
        "NL": {
            "basic_personal_amount": 11067,
            "age_amount": 6627,
            "spouse_or_partner_amount": 9043,
            "eligible_dependant_amount": 9043,
            "credit_rate": 0.087,
        },
        "PE": {
            "basic_personal_amount": 14250,
            "age_amount": 4138,
            "spouse_or_partner_amount": 12095,
            "eligible_dependant_amount": 12095,
            "credit_rate": 0.0965,
        },
        "YT": {
            "basic_personal_amount": 16129,                # follows federal
            "age_amount": 9028,
            "spouse_or_partner_amount": 16129,
            "credit_rate": 0.064,
            "note": "Yukon BPA tracks federal.",
        },
        "NT": {
            "basic_personal_amount": 17842,
            "age_amount": 8233,
            "spouse_or_partner_amount": 17842,
            "credit_rate": 0.059,
        },
        "NU": {
            "basic_personal_amount": 19274,
            "age_amount": 13076,
            "spouse_or_partner_amount": 19274,
            "credit_rate": 0.04,
        },
    },
    2024: {
        "ON": {"basic_personal_amount": 12399, "age_amount": 6054, "credit_rate": 0.0505,
               "spouse_or_partner_amount": 10528, "eligible_dependant_amount": 10528,
               "surtax_threshold_1": 5554, "surtax_rate_1": 0.20,
               "surtax_threshold_2": 7108, "surtax_rate_2": 0.36},
        "BC": {"basic_personal_amount": 12580, "age_amount": 5450, "credit_rate": 0.0506},
        "AB": {"basic_personal_amount": 21885, "age_amount": 5928, "credit_rate": 0.10,
                "spouse_or_partner_amount": 21885, "eligible_dependant_amount": 21885},
        "QC": {"basic_personal_amount": 18056, "credit_rate": 0.14},
        "MB": {"basic_personal_amount": 15780, "credit_rate": 0.108},
        "SK": {"basic_personal_amount": 18491, "credit_rate": 0.105},
        "NS": {"basic_personal_amount": 8481, "credit_rate": 0.0879},
        "NB": {"basic_personal_amount": 13044, "credit_rate": 0.094},
        "NL": {"basic_personal_amount": 10818, "credit_rate": 0.087},
        "PE": {"basic_personal_amount": 14250, "credit_rate": 0.0965},
        "YT": {"basic_personal_amount": 15705, "credit_rate": 0.064},
        "NT": {"basic_personal_amount": 17373, "credit_rate": 0.059},
        "NU": {"basic_personal_amount": 18767, "credit_rate": 0.04},
    },
    2026: {  # estimates indexed forward from 2025 by 2.0%
        "ON": {"basic_personal_amount": 13002, "credit_rate": 0.0505},
        "BC": {"basic_personal_amount": 13191, "credit_rate": 0.0506},
        "AB": {"basic_personal_amount": 22769, "credit_rate": 0.10},
        "QC": {"basic_personal_amount": 19661, "credit_rate": 0.14},
        "MB": {"basic_personal_amount": 16096, "credit_rate": 0.108},
        "SK": {"basic_personal_amount": 18861, "credit_rate": 0.105},
        "NS": {"basic_personal_amount": 8481, "credit_rate": 0.0879},
        "NB": {"basic_personal_amount": 13664, "credit_rate": 0.094},
        "NL": {"basic_personal_amount": 11288, "credit_rate": 0.087},
        "PE": {"basic_personal_amount": 14535, "credit_rate": 0.0965},
        "YT": {"basic_personal_amount": 16451, "credit_rate": 0.064},
        "NT": {"basic_personal_amount": 18199, "credit_rate": 0.059},
        "NU": {"basic_personal_amount": 19659, "credit_rate": 0.04},
    },
}


def main() -> None:
    written = 0
    for year_path in sorted(RATES_DIR.glob("*.json")):
        year = int(year_path.stem)
        d = json.loads(year_path.read_text(encoding="utf-8"))
        if year not in PROV_INDEXED:
            continue
        for code, amounts in PROV_INDEXED[year].items():
            if code in d.get("provinces", {}):
                d["provinces"][code]["indexed_amounts"] = amounts
        year_path.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
        written += 1
        print(f"  added prov indexed -> {year_path.name} ({len(PROV_INDEXED[year])} provinces)")
    print(f"\nUpdated {written} rate files")


if __name__ == "__main__":
    main()
