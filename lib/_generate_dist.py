"""Generator: take declarative form models + rate library + slip library
and emit self-contained data/personal/{year}/{form}.json files.

Usage:
    python _generate_dist.py             # all years, all forms
    python _generate_dist.py --year 2025
    python _generate_dist.py --year 2025 --form t1

The dist file is the file you grab when you actually do tax math: rates inlined,
slip references resolved with descriptions, line descriptions attached, formulas
expanded with their concrete year-specific values.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "lib"
DIST = ROOT / "data" / "personal"
EXT = ROOT / "docs" / "extracted"


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def fuzzy_lookup_indexed(amounts: dict, want_key: str) -> dict | None:
    """Resolve a short alias to one or more matching indexed-amount entries.

    First tries exact match (provincial dicts use short keys); falls back to
    substring filtering (federal dict uses long slug keys).

    Returns a dict {primary: ..., variants: [...]} so the dist file can preserve
    full structure for amounts that have phase-outs or eligibility variants.
    """
    # Exact match first — works for provincial indexed_amounts (short keys)
    if want_key in amounts:
        v = amounts[want_key]
        if isinstance(v, (int, float)):
            return {"primary_value": v, "primary_indexed_key": want_key, "variants": []}
        if isinstance(v, dict):
            return {
                "primary_value": v.get("value_money") or v.get("value_pct") or v,
                "primary_indexed_key": want_key,
                "primary_value_string": v.get("value_string"),
                "primary_caption": v.get("caption"),
                "primary_description": v.get("description"),
                "variants": [],
            }
    # Each alias -> (predicate that picks the PRIMARY value, list of all relevant substring filters)
    # Primary is what most filers use; variants capture phase-out edges, caregiver bonuses, etc.
    # Alias -> ordered list of substring filters. First match becomes primary; rest are variants.
    # Use "__X" to anchor on suffix-match.
    alias_filters = {
        "basic_personal_amount": [
            "basic_personal_amount_maximum_for_individuals",       # primary: max (low-income)
            "basic_personal_amount_for_individuals_whose_net_income_for_the_year_is_greater_than_or_equal",  # min (high-income)
            "maximum_enhanced_amount_of_the_basic_personal_amount",
        ],
        "age_amount": [
            "__age_amount",
            "net_income_threshold_for_age_amount",
        ],
        "spouse_amount": [
            "spouse_or_common_law_partner_amount_maximum_for_individuals_whose_net_income_for_the_year_is_less_than_or_equal",     # max (low-inc)
            "spouse_or_common_law_partner_amount_maximum_for_individuals_whose_net_income_for_the_year_is_greater_than",            # max (high-inc)
            "spouse_or_common_law_partner_amount_for_individuals_whose_net_income_for_the_year_is_less_than_or_equal_to_the_amount_at_which_the_29_tax_bracket_begins_maximum_if_eligible_for_the_canada_caregiver_amount",   # +caregiver low
            "spouse_or_common_law_partner_amount_for_individuals_whose_net_income_for_the_year_is_greater_than_or_equal_to_the_amount_at_which_the_33_tax_bracket_begins_maximum_if_eligible_for_the_canada_caregiver_amount", # +caregiver high
        ],
        "eligible_dependant_amount": [
            "amount_for_an_eligible_dependant_maximum_for_individuals_whose_net_income_for_the_year_is_less_than_or_equal",     # primary: max (low-inc)
            "amount_for_an_eligible_dependant_maximum_for_individuals_whose_net_income_for_the_year_is_greater_than_or_equal",  # max (high-inc)
            "amount_for_an_eligible_dependant_for_individuals_whose_net_income_for_the_year_is_less_than_or_equal",             # +caregiver low
            "amount_for_an_eligible_dependant_for_individuals_whose_net_income_for_the_year_is_greater_than_or_equal",          # +caregiver high
        ],
        "disability_amount": [
            "__disability_amount",                                # primary: federal disability amount for self
            "supplement_for_children_with_disabilities",          # supplement under 18
        ],
        "canada_employment_amount": ["canada_employment_amount_maximum", "canada_employment_amount"],
        "canada_caregiver_amount": [
            "canada_caregiver_amount_for_children_under_age_18",
            "canada_caregiver_amount_for_other_infirm_dependants",
            "net_income_threshold_for_canada_caregiver_amount",
        ],
        "adoption_expenses_max": ["adoption_expenses_maximum_per_adoption"],
        "medical_expense_tcr_floor": ["medical_expense_tax_credit_3_of_net_income_ceiling"],
        "tfsa_annual_limit": ["annual_tfsa_dollar_limit"],
        "oas_repayment_threshold": ["old_age_security_repayment_threshold"],
        "rrsp_dollar_limit": ["rrsp_dollar_limit"],
        "lifetime_capital_gains_exemption": ["exemption_limit"],
        "ccb_under_6": ["ccb_base_benefit_child_under_age_6"],
        "ccb_6_to_17": ["ccb_base_benefit_child_aged_6_to_17"],
        "ccb_phaseout_start": ["adjusted_family_net_income_at_which_phase_out_begins"],
        "cdb_max": ["child_disability_benefit_cdb__maximum_benefit"],
        "cwb_single_max": ["maximum_benefit_for_single_individuals_with_no_children"],
        "cwb_family_max": ["maximum_benefit_for_families"],
    }
    filters = alias_filters.get(want_key, [want_key])
    matches = []
    for f in filters:
        for full_key, val in amounts.items():
            if f.startswith("__"):
                if full_key.endswith(f[2:]):
                    matches.append((full_key, val, f))
            else:
                if f in full_key:
                    matches.append((full_key, val, f))
    if not matches:
        return None
    primary = matches[0]
    return {
        "primary_value": primary[1].get("value_money") or primary[1].get("value_pct"),
        "primary_value_string": primary[1].get("value_string"),
        "primary_indexed_key": primary[0],
        "primary_caption": primary[1].get("caption"),
        "primary_description": primary[1].get("description"),
        "variants": [
            {
                "value": v.get("value_money") or v.get("value_pct"),
                "value_string": v.get("value_string"),
                "indexed_key": k,
                "description": v.get("description"),
            }
            for k, v, _ in matches
        ],
    }


def resolve_rate_token(token: str, rates: dict) -> dict | None:
    """Resolve a @rates token to its concrete value.

    Examples:
      @rates.federal.tax_brackets                           -> federal.tax_brackets list
      @rates.federal.indexed_amounts.basic_personal_amount  -> alias to indexed-amount lookup
      @rates.federal.basic_personal_amount                  -> shortcut, same as above
      @rates.cpp.max_pensionable                            -> cpp.max_pensionable
    """
    if not token.startswith("@rates."):
        return None
    path = token[len("@rates."):].split(".")
    cur = rates
    for i, key in enumerate(path):
        if not isinstance(cur, dict):
            return None
        if key in cur:
            cur = cur[key]
            continue
        # not found exactly — try fuzzy:
        # case A: cur IS already an indexed_amounts dict (long-named keys), use it directly
        hit = fuzzy_lookup_indexed(cur, key)
        if hit:
            return hit
        # case B: cur has an indexed_amounts child — descend into it for the rest of the path
        if "indexed_amounts" in cur:
            hit = fuzzy_lookup_indexed(cur["indexed_amounts"], key)
            if hit:
                return hit
        return None
    return {"value": cur, "resolved_via": ".".join(path)}


def attach_line_description(line_num: str) -> dict | None:
    p = EXT / "lines" / f"{line_num}.json"
    if not p.exists():
        return None
    d = load(p)
    desc = d.get("description", "")
    return {
        "summary": (desc[:600] + "...") if len(desc) > 600 else desc,
        "full_description_path": f"docs/extracted/lines/{line_num}.json",
        "source_url": d.get("source_url"),
    }


def attach_slip_box(slip_code: str, box_num: str, slips_lib: dict) -> dict | None:
    sd = slips_lib.get("slips", {}).get(slip_code)
    if not sd:
        return None
    box = sd.get("boxes", {}).get(box_num)
    if not box:
        return None
    return {
        "slip_code": slip_code,
        "box": box_num,
        "title": box.get("title"),
        "description_excerpt": (box.get("description", "")[:300]
                                + ("..." if len(box.get("description", "")) > 300 else "")),
    }


def resolve_source(source: dict, rates: dict, slips_lib: dict) -> dict:
    """Recursively resolve a source spec into a fully-inlined dict."""
    if not isinstance(source, dict):
        return source
    kind = source.get("kind")
    out = dict(source)
    if kind == "rate_lookup":
        ref = source.get("ref")
        resolved = resolve_rate_token(ref, rates) if ref else None
        out["resolved"] = resolved
    elif kind == "slip_sum":
        slip = source.get("slip")
        box = source.get("box")
        if slip and box:
            box_info = attach_slip_box(slip, box, slips_lib)
            if box_info:
                out["box_info"] = box_info
    elif kind == "computed":
        components = source.get("components")
        if components:
            out["components"] = [resolve_source(c, rates, slips_lib) for c in components]
        formula = source.get("formula", "")
        # inline rate tokens that appear in formula text
        for m in re.finditer(r"@rates\.[a-zA-Z0-9_.]+", formula):
            token = m.group()
            r = resolve_rate_token(token, rates)
            if r:
                val = r.get("value")
                if val is None:
                    val = r.get("primary_value")
                if val is not None:
                    formula = formula.replace(token, f"{token}(={val})")
        if formula:
            out["formula_resolved"] = formula
    elif kind == "from_form":
        out["note"] = "value comes from a separate form/schedule worksheet (modeled separately)"
    return out


def attach_legal_basis(line_num: str, form_code: str, legal_basis: dict) -> dict | None:
    """Pull legal-basis info for this line, if curated."""
    if form_code.upper() == "T1":
        bucket = legal_basis.get("t1_lines", {})
    elif form_code.upper() == "T2":
        bucket = legal_basis.get("t2_lines", {})
    else:
        # try T1 first as a fallback (schedules feed T1 lines)
        bucket = legal_basis.get("t1_lines", {})
    return bucket.get(line_num)


def generate_form(form_code: str, year: int, declarative: dict, rates: dict, slips_lib: dict, legal_basis: dict) -> dict:
    out = {
        "form_code": form_code.upper(),
        "title": declarative.get("title"),
        "form_type": declarative.get("form_type"),
        "tax_year": year,
        "rates_snapshot": {
            "federal_brackets": rates.get("federal", {}).get("tax_brackets"),
            "federal_credit_rate": rates.get("federal", {}).get("non_refundable_credit_rate"),
            "cpp": rates.get("cpp"),
            "ei": rates.get("ei"),
            "indexed_amounts_keys": list((rates.get("federal", {}).get("indexed_amounts") or {}).keys()),
        },
        "structure": declarative.get("structure"),
        "lines": {},
    }
    for line_num, line_info in declarative.get("lines", {}).items():
        line = dict(line_info)
        if "source" in line:
            line["source"] = resolve_source(line["source"], rates, slips_lib)
        # attach human-readable description from extracted corpus
        attached = attach_line_description(line_num)
        if attached:
            line["description"] = attached
        # attach legal basis (ITA / ITR section reference)
        legal = attach_legal_basis(line_num, form_code, legal_basis)
        if legal:
            line["legal_basis"] = legal
        out["lines"][line_num] = line
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=None)
    ap.add_argument("--form", default=None)
    args = ap.parse_args()

    forms = list((LIB / "forms").glob("*.declarative.json"))
    rates_files = sorted((ROOT / "data" / "rates").glob("*.json"))
    slips_lib = load(LIB / "slips.json")
    legal_basis_path = LIB / "legal_basis.json"
    legal_basis = load(legal_basis_path) if legal_basis_path.exists() else {}

    years_to_build = [args.year] if args.year else [int(p.stem) for p in rates_files]
    forms_to_build = []
    for f in forms:
        # Prefer the JSON's form_code field if present — filename can't always
        # represent the canonical form code (e.g. T1-M with hyphen, T2038-IND).
        try:
            decl_quick = json.loads(f.read_text(encoding="utf-8"))
            code = decl_quick.get("form_code") or f.stem.replace(".declarative", "")
        except Exception:
            code = f.stem.replace(".declarative", "")
        if args.form and code.lower() != args.form.lower():
            continue
        forms_to_build.append((code, f))

    written = 0
    for year in years_to_build:
        rates_path = ROOT / "data" / "rates" / f"{year}.json"
        if not rates_path.exists():
            print(f"  skip year {year} (no rates file)")
            continue
        rates = load(rates_path)
        for code, decl_path in forms_to_build:
            decl = load(decl_path)
            if year not in decl.get("applicable_years", []):
                continue
            out = generate_form(code, year, decl, rates, slips_lib, legal_basis)
            target = DIST / str(year) / f"{code}.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
            written += 1
            print(f"  wrote {target.relative_to(ROOT)}  ({len(json.dumps(out))/1024:.0f} KB)")

    print(f"\nGenerated {written} dist files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
