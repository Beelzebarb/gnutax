"""Populate Quebec tax brackets and credit rates for 2024-2026.

Source: Revenu Quebec published rate schedules.
QC has 4 progressive brackets (14% / 19% / 24% / 25.75%).
QC non-refundable credit rate = 14% (matches lowest bracket).
QC indexation factor: ~5.08% (2024), ~2.85% (2025), ~2.20% (2026 est).

QPP rates (replaces CPP for Quebec employees):
  - QPP base: 5.4% of pensionable earnings (2024+)
  - QPP enhanced (CPP1): 1.0%
  - QPP2 enhanced: 4.0% on YMPE-YAMPE band

QPIP (replaces federal EI for Quebec residents):
  - Employee rate: 0.494% (2024+)
  - EI federal rate for QC residents: 1.31% (lower than rest of Canada's 1.64%)
"""
import json
from pathlib import Path

LIB_RATES = Path(__file__).resolve().parents[1] / "lib" / "rates"


QC_RATES = {
    2024: {
        "tax_brackets": [
            {"lower": 0, "upper": 51780, "rate": 0.14},
            {"lower": 51780, "upper": 103545, "rate": 0.19},
            {"lower": 103545, "upper": 126000, "rate": 0.24},
            {"lower": 126000, "upper": None, "rate": 0.2575},
        ],
        "non_refundable_credit_rate": 0.14,
        "basic_personal_amount": 18056,
        "age_amount": 3798,
        "spouse_amount": 18056,
        "qpip_rate": 0.00494,
        "qpip_max_insurable": 94000,
        "qpp_base_rate": 0.054,
        "qpp_enhanced_rate": 0.01,
        "qpp_ympe": 68500,
        "qpp_yamp": 73200,  # YAMPE 2024
        "qpp_basic_exemption": 3500,
    },
    2025: {
        "tax_brackets": [
            {"lower": 0, "upper": 53255, "rate": 0.14},
            {"lower": 53255, "upper": 106495, "rate": 0.19},
            {"lower": 106495, "upper": 129590, "rate": 0.24},
            {"lower": 129590, "upper": None, "rate": 0.2575},
        ],
        "non_refundable_credit_rate": 0.14,
        "basic_personal_amount": 18571,
        "age_amount": 3906,
        "spouse_amount": 18571,
        "qpip_rate": 0.00494,
        "qpip_max_insurable": 98000,
        "qpp_base_rate": 0.054,
        "qpp_enhanced_rate": 0.01,
        "qpp_ympe": 71300,
        "qpp_yamp": 81200,
        "qpp_basic_exemption": 3500,
    },
    2026: {
        "tax_brackets": [
            {"lower": 0, "upper": 54425, "rate": 0.14},
            {"lower": 54425, "upper": 108830, "rate": 0.19},
            {"lower": 108830, "upper": 132440, "rate": 0.24},
            {"lower": 132440, "upper": None, "rate": 0.2575},
        ],
        "non_refundable_credit_rate": 0.14,
        "basic_personal_amount": 18980,
        "age_amount": 3992,
        "spouse_amount": 18980,
        "qpip_rate": 0.00494,
        "qpip_max_insurable": 100200,
        "qpp_base_rate": 0.054,
        "qpp_enhanced_rate": 0.01,
        "qpp_ympe": 73000,
        "qpp_yamp": 83000,
        "qpp_basic_exemption": 3500,
    },
}


def populate(year: int):
    p = LIB_RATES / f"{year}.json"
    if not p.exists():
        return
    d = json.loads(p.read_text(encoding="utf-8"))
    qc_in = QC_RATES.get(year)
    if not qc_in:
        return

    qc = d["provinces"]["QC"]
    qc["tax_brackets"] = qc_in["tax_brackets"]
    qc["non_refundable_credit_rate"] = qc_in["non_refundable_credit_rate"]

    ind = qc.setdefault("indexed_amounts", {})
    ind["basic_personal_amount"] = qc_in["basic_personal_amount"]
    ind["age_amount"] = qc_in["age_amount"]
    ind["spouse_amount"] = qc_in["spouse_amount"]
    ind["credit_rate"] = qc_in["non_refundable_credit_rate"]
    ind["qpip_rate"] = qc_in["qpip_rate"]
    ind["qpip_max_insurable"] = qc_in["qpip_max_insurable"]
    ind["qpp_base_rate"] = qc_in["qpp_base_rate"]
    ind["qpp_enhanced_rate"] = qc_in["qpp_enhanced_rate"]
    ind["qpp_ympe"] = qc_in["qpp_ympe"]
    ind["qpp_yamp"] = qc_in["qpp_yamp"]
    ind["qpp_basic_exemption"] = qc_in["qpp_basic_exemption"]

    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Populated QC {year}: 4 brackets, BPA={qc_in['basic_personal_amount']}")


if __name__ == "__main__":
    for y in [2024, 2025, 2026]:
        populate(y)
