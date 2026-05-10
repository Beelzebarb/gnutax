"""Final cleanup patch — fix the remaining real bugs found by once-over.

1. Add QPIP, AMT rates to all rate files
2. Fix T2 declarative rate-token paths
3. Add `info_only` source for placeholder/info fields (T1135 categories, etc.)
4. Add ON foreign tax credit source rule
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "lib"


def load(p): return json.loads(p.read_text(encoding="utf-8"))
def save(p, d): p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")


# 1. Add QPIP rates + AMT settings to rate files
QPIP_BY_YEAR = {
    2018: {"rate_employee": 0.00548, "rate_self_employed": 0.00973, "max_insurable_earnings": 74000},
    2019: {"rate_employee": 0.00526, "rate_self_employed": 0.00934, "max_insurable_earnings": 76500},
    2020: {"rate_employee": 0.00494, "rate_self_employed": 0.00878, "max_insurable_earnings": 78500},
    2021: {"rate_employee": 0.00494, "rate_self_employed": 0.00878, "max_insurable_earnings": 83500},
    2022: {"rate_employee": 0.00494, "rate_self_employed": 0.00878, "max_insurable_earnings": 88000},
    2023: {"rate_employee": 0.00494, "rate_self_employed": 0.00878, "max_insurable_earnings": 91000},
    2024: {"rate_employee": 0.00494, "rate_self_employed": 0.00878, "max_insurable_earnings": 94000},
    2025: {"rate_employee": 0.00494, "rate_self_employed": 0.00878, "max_insurable_earnings": 98000},
    2026: {"rate_employee": 0.00494, "rate_self_employed": 0.00878, "max_insurable_earnings": 100000},
}

AMT_BY_YEAR = {
    2018: {"exemption": 40000, "rate": 0.15},
    2019: {"exemption": 40000, "rate": 0.15},
    2020: {"exemption": 40000, "rate": 0.15},
    2021: {"exemption": 40000, "rate": 0.15},
    2022: {"exemption": 40000, "rate": 0.15},
    2023: {"exemption": 40000, "rate": 0.15},
    2024: {"exemption": 173205, "rate": 0.205, "note": "AMT reformed by Bill C-69 — exemption raised to top-of-3rd bracket, rate 20.5%, capital gains inclusion 100%"},
    2025: {"exemption": 177882, "rate": 0.205},
    2026: {"exemption": 181400, "rate": 0.205},
}

for path in sorted((ROOT / "data" / "rates").glob("*.json")):
    yr = int(path.stem)
    d = load(path)
    if yr in QPIP_BY_YEAR:
        d["qpip"] = QPIP_BY_YEAR[yr]
    if yr in AMT_BY_YEAR:
        d.setdefault("federal", {})["amt"] = AMT_BY_YEAR[yr]
    save(path, d)
print("  Added QPIP + AMT to all rate files")


# 2. Fix T2 declarative rate-token paths
t2_path = LIB / "forms" / "t2.declarative.json"
t2 = load(t2_path)
fixes = {
    "410": ("@rates.federal.t2_small_business_limit", "@rates.t2_corporate.federal.sbd_limit"),
    "430": ("@rates.federal.t2_sbd_rate",            "@rates.t2_corporate.federal.sbd_net_after_general"),
    "700": ("@rates.federal.t2_corporate_rate",      "@rates.t2_corporate.federal.general_net"),
}
for line_num, (old_token, new_token) in fixes.items():
    info = t2["lines"].get(line_num)
    if not info:
        continue
    src = info.get("source", {})
    if "ref" in src and src["ref"] == old_token:
        src["ref"] = new_token
    if "formula" in src:
        src["formula"] = src["formula"].replace(old_token, new_token)
save(t2_path, t2)
print("  Fixed T2 rate-token paths")


# 3. Add info_only source for placeholder/info fields
def patch_form(form_filename: str, lines_to_mark: list[str], reason: str = "info field, no calculation"):
    p = LIB / "forms" / form_filename
    if not p.exists():
        return
    d = load(p)
    changed = 0
    for line_num in lines_to_mark:
        info = d["lines"].get(line_num)
        if not info:
            continue
        src = info.get("source") or {}
        if not src.get("kind") or src.get("kind") == "scaffold":
            info["source"] = {"kind": "info_only", "reason": reason}
            changed += 1
    save(p, d)
    print(f"  {form_filename}: marked {changed} fields as info_only")


patch_form("t1135.declarative.json",
            ["category_1", "category_2", "category_3", "category_4",
             "category_5", "category_6", "category_7"],
            reason="T1135 captures foreign property categories — info-only return, not a calculation")

patch_form("schedule_11.declarative.json", ["32001", "32100"],
            reason="Carry-forward / transfer fields populated from prior year or other taxpayer")

patch_form("t2125.declarative.json", ["8518", "9931", "9943", "9945"],
            reason="Calculated by accountant from supporting documents (no slip source)")

patch_form("t776.declarative.json", ["9281"], reason="Motor vehicle expenses — derived from manual records")


# 4. ON form 428 line 61460 (Ontario foreign tax credit)
on_path = LIB / "forms" / "form_428_on.declarative.json"
on = load(on_path)
on_61460 = on["lines"].get("61460")
if on_61460 and not (on_61460.get("source") or {}).get("kind"):
    on_61460["source"] = {"kind": "computed",
                           "formula": "see ON-foreign-tax-credit worksheet — applies when foreign income tax was paid on foreign non-business income"}
    save(on_path, on)
    print("  ON form 428 line 61460: added source rule")
