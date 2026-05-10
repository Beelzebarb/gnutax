"""Patch lib/slips.json with missing slip stubs and missing T4 boxes.

Adds:
  - T4A(OAS) stub
  - T4A(P)   stub
  - RC62     stub
  - T2202 box keys (eligible_tuition_fees, etc.)
  - T4 box 42, 43 (missing from RC4120 extraction)
  - T4A box 105
"""
import json
from pathlib import Path

P = Path(__file__).resolve().parents[2] / "lib" / "slips.json"
d = json.loads(P.read_text(encoding="utf-8"))
slips = d["slips"]


def ensure_slip(code: str, title: str) -> dict:
    if code not in slips:
        slips[code] = {
            "title": title,
            "source": "stub",
            "guides": [],
            "boxes": {},
            "codes": {},
            "summary_lines": [],
        }
    return slips[code]


# T4A(OAS) — Statement of Old Age Security
oas = ensure_slip("T4A(OAS)", "Statement of Old Age Security")
oas["boxes"]["18"] = {"title": "Taxable pension paid",
                       "description": "Total OAS pension paid in the year",
                       "destination_t1_lines": ["11300"]}
oas["boxes"]["19"] = {"title": "Gross OAS pension",
                       "description": "Gross OAS pension before recovery tax",
                       "destination_t1_lines": []}
oas["boxes"]["20"] = {"title": "OAS overpayment recovered",
                       "destination_t1_lines": []}
oas["boxes"]["21"] = {"title": "Net federal supplements paid (GIS, allowance)",
                       "destination_t1_lines": ["14600"]}
oas["boxes"]["22"] = {"title": "Income tax deducted",
                       "destination_t1_lines": ["43700"]}
oas["boxes"]["23"] = {"title": "Quebec tax deducted",
                       "destination_t1_lines": []}
oas["boxes"]["27"] = {"title": "Place of payment / country code",
                       "destination_t1_lines": []}

# T4A(P) — Statement of CPP / QPP Benefits
cpp = ensure_slip("T4A(P)", "Statement of Canada Pension Plan Benefits")
cpp["boxes"]["14"] = {"title": "Retirement benefit",
                       "destination_t1_lines": ["11400"]}
cpp["boxes"]["15"] = {"title": "Survivor benefit",
                       "destination_t1_lines": ["11400"]}
cpp["boxes"]["16"] = {"title": "Disability benefit",
                       "destination_t1_lines": ["11410"]}
cpp["boxes"]["17"] = {"title": "Child benefit",
                       "destination_t1_lines": ["11400"]}
cpp["boxes"]["18"] = {"title": "Death benefit",
                       "destination_t1_lines": ["13000"]}
cpp["boxes"]["19"] = {"title": "Post-retirement benefit",
                       "destination_t1_lines": ["11400"]}
cpp["boxes"]["20"] = {"title": "Taxable CPP/QPP benefits (sum)",
                       "destination_t1_lines": ["11400"]}
cpp["boxes"]["22"] = {"title": "Income tax deducted",
                       "destination_t1_lines": ["43700"]}

# RC62 — Universal Child Care Benefit Statement
rc62 = ensure_slip("RC62", "Universal Child Care Benefit Statement")
rc62["boxes"]["10"] = {"title": "UCCB payments",
                        "destination_t1_lines": ["11700"]}
rc62["boxes"]["12"] = {"title": "UCCB repayments designated",
                        "destination_t1_lines": ["21300"]}

# T2202 — Tuition and Enrolment Certificate
t2202 = slips.get("T2202") or ensure_slip("T2202", "Tuition and Enrolment Certificate")
t2202["boxes"]["A"] = {"title": "Eligible tuition fees, part-time and full-time",
                        "destination_t1_lines": ["32300"]}
t2202["boxes"]["B"] = {"title": "Number of months — part-time",
                        "destination_t1_lines": []}
t2202["boxes"]["C"] = {"title": "Number of months — full-time",
                        "destination_t1_lines": []}
# back-compat alias for descriptive box name we used in Sch11
t2202["boxes"]["Eligible tuition fees"] = {
    "title": "Eligible tuition fees (alias for box A)",
    "destination_t1_lines": ["32300"],
}

# T4 — add missing boxes 42, 43
t4 = slips.get("T4")
if t4:
    if "42" not in t4["boxes"]:
        t4["boxes"]["42"] = {"title": "Employment commissions",
                              "description": "Commission portion of box 14 income (informational)",
                              "destination_t1_lines": ["10120"]}
    if "43" not in t4["boxes"]:
        t4["boxes"]["43"] = {"title": "Canadian Forces personnel and police deduction",
                              "description": "Eligible deduction amount for serving Canadian Forces members in high-/medium-risk operations",
                              "destination_t1_lines": ["24400"]}

# T4A — add missing box 105
t4a = slips.get("T4A")
if t4a:
    if "105" not in t4a["boxes"]:
        t4a["boxes"]["105"] = {"title": "Scholarships, fellowships, bursaries, study grants",
                                "description": "Scholarship-type income (may be partially or fully exempt — see line 13010)",
                                "destination_t1_lines": ["13010"]}
    if "16" not in t4a["boxes"]:
        # Sometimes T4A box 16 (pension/superannuation) wasn't extracted
        t4a["boxes"]["16"] = {"title": "Pension or superannuation",
                                "destination_t1_lines": ["11500"]}
    if "20" not in t4a["boxes"]:
        t4a["boxes"]["20"] = {"title": "Self-employed commissions",
                                "destination_t1_lines": ["10400"]}
    if "22" not in t4a["boxes"]:
        t4a["boxes"]["22"] = {"title": "Income tax deducted",
                                "destination_t1_lines": ["43700"]}

# Rebuild reverse map
from collections import defaultdict
t1_line_to_boxes: dict = defaultdict(list)
for slip_code, sd in slips.items():
    for box_num, box_info in sd.get("boxes", {}).items():
        for ln in box_info.get("destination_t1_lines", []) or []:
            t1_line_to_boxes[ln].append({"slip": slip_code, "box": box_num})
d["t1_line_to_boxes"] = dict(sorted(t1_line_to_boxes.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0))

P.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Patched. Slips: {len(slips)}, T1 lines with boxes: {len(t1_line_to_boxes)}")
print(f"Slips list: {sorted(slips.keys())}")
