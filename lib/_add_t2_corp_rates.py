"""Add T2 corporate tax rates to each lib/rates/{year}.json file.

Federal T2 nominal rate is 38%, less:
  - 10% federal abatement (provincial portion)
  - 13% general rate reduction
  = 15% net general corporate rate

Small Business Deduction (SBD):
  - On first $500,000 of active business income (CCPC)
  - SBD rate brings effective rate to 9%
  - Phase-out: SBD reduced when taxable capital > $10M, eliminated at $50M (>$15M historically)

Other key T2 rates:
  - Refundable Part I tax on aggregate investment income: 10 2/3% additional refundable
  - Part IV tax on dividend income: 38 1/3% (same as RDTOH)
  - Capital gains inclusion rate: 50% (changed mid-2024 to 66.67% for >$250K, then reverted)

Source: T4012, Income Tax Act s.123-125
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RATES_DIR = ROOT / "data" / "rates"

# Year-specific T2 corporate rates (federal). Provincial corporate rates handled separately.
# Rates expressed as decimal fractions.
CORP_RATES_BY_YEAR = {
    2018: {"general_nominal": 0.38, "abatement": 0.10, "general_reduction": 0.13, "general_net": 0.15,
            "sbd_rate": 0.18, "sbd_net_after_general": 0.10, "sbd_limit": 500000,
            "capital_gains_inclusion": 0.50, "part_iv_tax": 0.3833, "rdtoh_refund_rate": 0.3833},
    2019: {"general_nominal": 0.38, "abatement": 0.10, "general_reduction": 0.13, "general_net": 0.15,
            "sbd_rate": 0.19, "sbd_net_after_general": 0.09, "sbd_limit": 500000,
            "capital_gains_inclusion": 0.50, "part_iv_tax": 0.3833, "rdtoh_refund_rate": 0.3833},
    2020: {"general_nominal": 0.38, "abatement": 0.10, "general_reduction": 0.13, "general_net": 0.15,
            "sbd_rate": 0.19, "sbd_net_after_general": 0.09, "sbd_limit": 500000,
            "capital_gains_inclusion": 0.50, "part_iv_tax": 0.3833, "rdtoh_refund_rate": 0.3833},
    2021: {"general_nominal": 0.38, "abatement": 0.10, "general_reduction": 0.13, "general_net": 0.15,
            "sbd_rate": 0.19, "sbd_net_after_general": 0.09, "sbd_limit": 500000,
            "capital_gains_inclusion": 0.50, "part_iv_tax": 0.3833, "rdtoh_refund_rate": 0.3833},
    2022: {"general_nominal": 0.38, "abatement": 0.10, "general_reduction": 0.13, "general_net": 0.15,
            "sbd_rate": 0.19, "sbd_net_after_general": 0.09, "sbd_limit": 500000,
            "capital_gains_inclusion": 0.50, "part_iv_tax": 0.3833, "rdtoh_refund_rate": 0.3833},
    2023: {"general_nominal": 0.38, "abatement": 0.10, "general_reduction": 0.13, "general_net": 0.15,
            "sbd_rate": 0.19, "sbd_net_after_general": 0.09, "sbd_limit": 500000,
            "capital_gains_inclusion": 0.50, "part_iv_tax": 0.3833, "rdtoh_refund_rate": 0.3833},
    2024: {"general_nominal": 0.38, "abatement": 0.10, "general_reduction": 0.13, "general_net": 0.15,
            "sbd_rate": 0.19, "sbd_net_after_general": 0.09, "sbd_limit": 500000,
            "capital_gains_inclusion": 0.50,  # but 66.67% for gains realized after June 24, 2024 over $250k
            "capital_gains_inclusion_split": {"effective_until": "2024-06-24",
                                              "rate_after_until": 0.50,
                                              "effective_after": "2024-06-25",
                                              "rate_after": 0.6667,
                                              "individual_threshold": 250000},
            "part_iv_tax": 0.3833, "rdtoh_refund_rate": 0.3833},
    2025: {"general_nominal": 0.38, "abatement": 0.10, "general_reduction": 0.13, "general_net": 0.15,
            "sbd_rate": 0.19, "sbd_net_after_general": 0.09, "sbd_limit": 500000,
            "capital_gains_inclusion": 0.50,  # reverted; the 2/3 inclusion was deferred / cancelled per 2025 fiscal update
            "part_iv_tax": 0.3833, "rdtoh_refund_rate": 0.3833},
    2026: {"general_nominal": 0.38, "abatement": 0.10, "general_reduction": 0.13, "general_net": 0.15,
            "sbd_rate": 0.19, "sbd_net_after_general": 0.09, "sbd_limit": 500000,
            "capital_gains_inclusion": 0.50,
            "part_iv_tax": 0.3833, "rdtoh_refund_rate": 0.3833},
}

# Provincial corporate tax rates (general + SBD)
# Source: published provincial budgets / Finance Canada summary
PROV_CORP_RATES = {
    2025: {
        "NL": {"general": 0.15,  "sbd": 0.025, "sbd_limit": 500000},
        "PE": {"general": 0.16,  "sbd": 0.01,  "sbd_limit": 500000},
        "NS": {"general": 0.14,  "sbd": 0.025, "sbd_limit": 500000},
        "NB": {"general": 0.14,  "sbd": 0.025, "sbd_limit": 500000},
        "QC": {"general": 0.1150,"sbd": 0.0325,"sbd_limit": 500000},
        "ON": {"general": 0.115, "sbd": 0.032, "sbd_limit": 500000},
        "MB": {"general": 0.12,  "sbd": 0.0,   "sbd_limit": 500000},
        "SK": {"general": 0.12,  "sbd": 0.01,  "sbd_limit": 600000},
        "AB": {"general": 0.08,  "sbd": 0.02,  "sbd_limit": 500000},
        "BC": {"general": 0.12,  "sbd": 0.02,  "sbd_limit": 500000},
        "YT": {"general": 0.12,  "sbd": 0.0,   "sbd_limit": 500000},
        "NT": {"general": 0.115, "sbd": 0.02,  "sbd_limit": 500000},
        "NU": {"general": 0.12,  "sbd": 0.03,  "sbd_limit": 500000},
    },
    # 2024 mostly same as 2025 except a few movements
    2024: {
        "NL": {"general": 0.15,  "sbd": 0.025, "sbd_limit": 500000},
        "PE": {"general": 0.16,  "sbd": 0.01,  "sbd_limit": 500000},
        "NS": {"general": 0.14,  "sbd": 0.025, "sbd_limit": 500000},
        "NB": {"general": 0.14,  "sbd": 0.025, "sbd_limit": 500000},
        "QC": {"general": 0.1150,"sbd": 0.0325,"sbd_limit": 500000},
        "ON": {"general": 0.115, "sbd": 0.032, "sbd_limit": 500000},
        "MB": {"general": 0.12,  "sbd": 0.0,   "sbd_limit": 500000},
        "SK": {"general": 0.12,  "sbd": 0.01,  "sbd_limit": 600000},
        "AB": {"general": 0.08,  "sbd": 0.02,  "sbd_limit": 500000},
        "BC": {"general": 0.12,  "sbd": 0.02,  "sbd_limit": 500000},
        "YT": {"general": 0.12,  "sbd": 0.0,   "sbd_limit": 500000},
        "NT": {"general": 0.115, "sbd": 0.02,  "sbd_limit": 500000},
        "NU": {"general": 0.12,  "sbd": 0.03,  "sbd_limit": 500000},
    },
}


def main() -> None:
    written = 0
    for year_path in sorted(RATES_DIR.glob("*.json")):
        year = int(year_path.stem)
        d = json.loads(year_path.read_text(encoding="utf-8"))
        if year in CORP_RATES_BY_YEAR:
            d["t2_corporate"] = {
                "federal": CORP_RATES_BY_YEAR[year],
                "provinces": PROV_CORP_RATES.get(year, PROV_CORP_RATES.get(2025, {})),
                "notes": [
                    "general_nominal - abatement - general_reduction = general_net",
                    "general_net + provincial_general = total general corporate rate",
                    "SBD rate replaces general_reduction for active business income up to sbd_limit",
                ],
            }
            year_path.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
            written += 1
            print(f"  added T2 rates -> {year_path.name}")
    print(f"\nUpdated {written} rate files")


if __name__ == "__main__":
    main()
