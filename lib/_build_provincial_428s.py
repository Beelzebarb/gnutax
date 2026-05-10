"""Build declarative models for provincial / territorial Form 428s.

Form 428 is the provincial counterpart to T1 federal tax calculation. Each province
applies its own tax brackets and non-refundable credits, then surtaxes/reductions.

Currently building: ON, BC, AB, QC (the four largest jurisdictions) plus a generic
template for the others.

Each provincial form mirrors the federal credit structure (BPA, age, spouse, etc.)
at the provincial credit rate (typically equal to the lowest provincial tax bracket).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "lib" / "forms"


# Common credit lines that appear in every provincial 428, with provincially-indexed amounts
def scaffolded(title: str) -> dict:
    """Default placeholder for credit lines that are calculated per-province."""
    return {"title": title, "type": "money", "source": {"kind": "scaffold"}}


COMMON_PROV_CREDITS = {
    "58040":  scaffolded("Provincial basic personal amount"),
    "58080":  scaffolded("Provincial age amount"),
    "58120":  scaffolded("Provincial spouse or common-law partner amount"),
    "58160":  scaffolded("Provincial amount for an eligible dependant"),
    "58185":  scaffolded("Provincial caregiver amount"),
    "58280":  scaffolded("Provincial CPP/QPP contributions through employment"),
    "58300":  scaffolded("Provincial CPP/QPP contributions on self-employment"),
    "58305":  scaffolded("Provincial EI premiums through employment"),
    "58315":  scaffolded("Provincial PPIP premiums (Quebec only)"),
    "58330":  scaffolded("Provincial volunteer firefighter / search & rescue amount"),
    "58360":  scaffolded("Provincial Canada employment amount (some provinces)"),
    "58440":  scaffolded("Provincial disability amount (self)"),
    "58480":  scaffolded("Provincial disability transferred from dependant"),
    "58520":  scaffolded("Provincial interest paid on student loans"),
    "58560":  scaffolded("Provincial tuition + education amounts"),
    "58600":  scaffolded("Provincial tuition transferred from a child"),
    "58640":  scaffolded("Provincial spouse amounts transferred"),
    "58729":  scaffolded("Provincial allowable medical expenses"),
    "58800":  {"title": "Total provincial non-refundable tax credit amounts (sum)",
                "type": "money",
                "source": {"kind": "computed", "formula": "sum_section(58040..58729)"}},
    "58840":  {"title": "Provincial donations and gifts",
                "type": "money",
                "source": {"kind": "from_form", "form": "Schedule_9"}},
    "58969":  {"title": "Total provincial non-refundable tax credit amount × provincial credit rate",
                "type": "money",
                "source": {"kind": "computed",
                            "formula": "line_58800 * @rates.federal.non_refundable_credit_rate (provincial)"}},
}


def make_428(code: str, name: str, brackets_token: str,
             surtax: list | None = None,
             extra_lines: dict | None = None,
             feeds_form: str = "T1",
             feeds_t1_line: str = "42800") -> dict:
    lines: dict = {}
    # Bracket-based provincial tax
    lines["50990"] = {
        "title": f"{name} tax on taxable income",
        "type": "money",
        "section": "prov_tax_calc",
        "source": {"kind": "computed",
                    "formula": f"apply_brackets(line('T1', 26000), {brackets_token})"},
    }
    lines.update({k: dict(v) for k, v in COMMON_PROV_CREDITS.items()})

    # 58040: Provincial BPA (rate_lookup against the province's indexed amounts)
    lines["58040"]["source"] = {"kind": "rate_lookup",
                                 "ref": f"@rates.provinces.{code}.basic_personal_amount"}
    lines["58040"]["section"] = "prov_credits"

    # 58080: Provincial age amount — eligibility 65+, lookup of the province's age_amount
    lines["58080"]["source"] = {"kind": "rate_lookup",
                                  "ref": f"@rates.provinces.{code}.age_amount"}
    lines["58080"]["eligibility"] = {"age_at_least": 65}
    lines["58080"]["section"] = "prov_credits"

    # 58120: Provincial spouse amount — auto-compute from filing data
    lines["58120"]["source"] = {"kind": "computed",
                                  "formula": f"non_neg(rates.provinces.{code}.indexed_amounts.spouse_or_partner_amount - filing('spouse_net_income'))"}
    lines["58120"]["eligibility"] = {"marital_status_in": ["married", "common_law"]}
    lines["58120"]["section"] = "prov_credits"

    # 58160: Provincial eligible dependant amount
    lines["58160"]["source"] = {"kind": "computed",
                                  "formula": f"non_neg(rates.provinces.{code}.indexed_amounts.eligible_dependant_amount - filing('eligible_dependant_net_income'))"}
    lines["58160"]["eligibility"] = {"has_eligible_dependant": True}
    lines["58160"]["section"] = "prov_credits"

    # 58280: Provincial CPP/QPP through employment.
    # Only the BASE portion (4.95/5.95 of total T4 box 16/17) qualifies as
    # a provincial nonref tax credit — same split as federal line 30800.
    # The enhanced 1.0% portion goes to T1.22215 as a deduction.
    lines["58280"]["source"] = {"kind": "computed",
                                 "formula": "(slip_sum('T4', 16) + slip_sum('T4', 17)) * (4.95 / 5.95)"}
    lines["58280"]["section"] = "prov_credits"

    # 58305: Provincial EI premiums through employment
    lines["58305"]["source"] = {"kind": "slip_sum", "slip": "T4", "box": "18"}
    lines["58305"]["section"] = "prov_credits"

    # 58440: Provincial disability amount (self) — eligibility = has DTC certificate
    lines["58440"]["source"] = {"kind": "rate_lookup",
                                  "ref": f"@rates.provinces.{code}.disability_amount"}
    lines["58440"]["eligibility"] = {"has_dtc_certificate": True}
    lines["58440"]["section"] = "prov_credits"

    # 58729: Provincial allowable medical expenses — leave as scaffold (0 default)
    lines["58729"]["source"] = {"kind": "scaffold"}
    lines["58729"]["section"] = "prov_credits"

    # Default-tag every other common-prov line with prov_credits section so sum_section finds them
    for k in COMMON_PROV_CREDITS.keys():
        if k in ("58800", "58840", "58969"):
            continue
        lines[k].setdefault("section", "prov_credits")

    # 58800 = sum of provincial non-refundable credits (the AMOUNTS, not the credit value)
    lines["58800"] = {
        "title": "Total provincial non-refundable tax credit amounts",
        "type": "money",
        "section": "prov_credits_subtotal",
        "source": {"kind": "computed", "formula": "sum_section('prov_credits')"},
    }
    # 58840 = donations (credit value already at the higher rate per ITA s.118.1) — placeholder 0
    lines["58840"] = {
        "title": "Provincial donations and gifts",
        "type": "money",
        "section": "prov_credits_subtotal",
        "source": {"kind": "from_form", "form": "Schedule_9"},
    }
    # 58969 = total provincial non-refundable tax credit value = 58800 * provincial credit rate
    lines["58969"] = {
        "title": "Total provincial non-refundable tax credit (value, after rate)",
        "type": "money",
        "section": "prov_credits_total",
        "source": {"kind": "computed",
                    "formula": f"line(58800) * rates.provinces.{code}.non_refundable_credit_rate"},
    }

    # 52000 = provincial tax after non-refundable credits
    lines["52000"] = {
        "title": f"{name} tax after non-refundable credits",
        "type": "money",
        "section": "prov_tax_after_credits",
        "source": {"kind": "computed", "formula": "non_neg(line(50990) - line(58969) - line(58840))"},
    }
    if extra_lines:
        lines.update(extra_lines)

    # Final feeds-T1 line — sums all provincial-tax components (subclasses can extend extra_lines with surtax/reductions)
    lines[feeds_t1_line] = {
        "title": f"{name} tax (feeds T1 line {feeds_t1_line})",
        "type": "money",
        "section": "prov_tax_total",
        "source": {"kind": "computed",
                    "formula": "non_neg(line(52000) + line('prov_surtax') - line('prov_reduction') + line('prov_special_credits'))",
                    "feeds_t1_line": feeds_t1_line},
    }

    # Stub surtax / reduction / special-credits lines (default 0 unless overridden)
    for stub_id, stub_title in [
        ("prov_surtax", f"{name} surtax (computed in subclass)"),
        ("prov_reduction", f"{name} tax reduction (low-income)"),
        ("prov_special_credits", f"{name} special credits / adjustments"),
    ]:
        lines.setdefault(stub_id, {"title": stub_title, "type": "money",
                                     "source": {"kind": "scaffold"}})

    return {
        "form_code": f"Form_428_{code}",
        "title": f"{name} Tax — Form {code}428",
        "form_type": "provincial_tax_form",
        "feeds_form": feeds_form,
        "feeds_t1_line": feeds_t1_line,
        "province_code": code,
        "applicable_years": list(range(2018, 2027)),
        "lines": lines,
    }


# ============= Ontario =============
on428 = make_428(
    "ON", "Ontario",
    brackets_token="@rates.provinces.ON.tax_brackets",
    extra_lines={
        # ----- Ontario refundable credits (paid via Form ON-BEN; tracked here for completeness) -----
        "on_ben_oeptc":    {"title": "Ontario Energy and Property Tax Credit (OEPTC)",
                              "type": "money", "section": "prov_refundable",
                              "source": {"kind": "manual_entry",
                                          "comment": "Refundable. Form ON-BEN. 2025: up to $1,248 (18-64) or $1,421 (65+)."}},
        "on_ben_noec":     {"title": "Northern Ontario Energy Credit (NOEC)",
                              "type": "money", "section": "prov_refundable",
                              "source": {"kind": "manual_entry",
                                          "comment": "Refundable. Northern ON only. 2025: up to $180 single / $277 couple."}},
        "on_ben_ostc":     {"title": "Ontario Sales Tax Credit (OSTC)",
                              "type": "money", "section": "prov_refundable",
                              "source": {"kind": "manual_entry",
                                          "comment": "Refundable. 2025: up to $371/adult and $371/child, family-income tested."}},
        "on_care_credit":  {"title": "Ontario CARE childcare access tax credit",
                              "type": "money", "section": "prov_refundable",
                              "source": {"kind": "manual_entry",
                                          "comment": "Refundable, up to 75% of child care expenses, family-income tested."}},
        "on_senior_homeowners_grant": {"title": "Ontario Senior Homeowners' Property Tax Grant",
                                          "type": "money", "section": "prov_refundable",
                                          "source": {"kind": "manual_entry",
                                                      "comment": "Refundable, up to $500 for ON seniors with property tax."}},
        # Real Ontario surtax — replaces the generic stub
        "prov_surtax": {
            "title": "Ontario surtax (2 tiers)",
            "type": "money",
            "section": "prov_surtax_calc",
            "source": {"kind": "computed",
                        "formula": "non_neg(line(52000) - 5710) * 0.20 + non_neg(line(52000) - 7307) * 0.16",
                        "comment": "ON surtax 2025: 20% on tax over $5,710, plus extra 16% on tax over $7,307 (so total 36% on second tier)."}},
        # Real Ontario low-income tax reduction (Form ON428 Step 4)
        # Reduction = max(0, 2 × (personal_amount) − ON_tax_after_credits)
        #   personal_amount = $290 + $533 × dependants (children under 18 + infirm relatives the filer claimed credits for)
        # Capped at the actual ON tax + surtax — if 2A ≥ tax, ON tax is fully reduced to 0.
        "prov_reduction": {
            "title": "Ontario low-income tax reduction",
            "type": "money",
            "section": "prov_reduction_calc",
            "source": {"kind": "computed",
                        "formula": "min(line(52000) + line('prov_surtax'), max(0, 2 * (290 + 533 * filing('num_dependants_under_18')) - line(52000) - line('prov_surtax')))",
                        "comment": "Form ON428 Step 4: 2 × ($290 + $533 per dependant) reduces ON tax. If reduction exceeds tax, capped at tax."}},
        "61460": {"title": "Ontario foreign tax credit",
                   "type": "money", "section": "prov_special_credits_calc",
                   "source": {"kind": "manual_entry"}},

        # === Ontario Fertility Treatment Tax Credit (ON479 line 161268) ===
        # Refundable. 25% of eligible fertility-treatment medical expenses, max $5,000.
        # Statute: ON Taxation Act, 2007 s.103.0.7 (Ontario fertility treatment tax credit).
        "on_fertility_treatment_expenses": {
            "title": "ON Fertility — eligible expenses (ON479 line 161268 input)",
            "type": "money", "section": "prov_refundable_calc",
            "source": {"kind": "manual_entry",
                        "comment": "Total eligible fertility-treatment medical expenses for the year. User enters; engine multiplies by 25% capped at $5,000."}},
        "on_fertility_credit": {
            "title": "ON Fertility Treatment Tax Credit (refundable, ON479)",
            "type": "money", "section": "prov_refundable",
            "source": {"kind": "computed",
                        "formula": "min(5000, line('on_fertility_treatment_expenses') * 0.25)",
                        "comment": "ITA prov: ON Taxation Act 2007 s.103.0.7. Refundable; 25% of expenses, max $5,000."}},
        "62120": {"title": "Ontario dividend tax credit",
                   "type": "money",
                   "source": {"kind": "computed",
                               "formula": "(slip_sum('T5', 25) + slip_sum('T3', 50)) * 0.10 + (slip_sum('T5', 11) + slip_sum('T3', 32)) * 0.029863"}},

        # Ontario Health Premium (Form ON428 line 89, computed from the
        # lookup chart on page 4 of Form 5006-C). Based on TAXABLE income.
        "on_health_premium": {
            "title": "Ontario Health Premium (Form ON428 line 89)",
            "type": "money",
            "section": "prov_special_credits_calc",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(line('T1', 26000) <= 20000, 0, "
                            "if_else(line('T1', 26000) <= 25000, "
                              "(line('T1', 26000) - 20000) * 0.06, "
                            "if_else(line('T1', 26000) <= 36000, 300, "
                            "if_else(line('T1', 26000) <= 38500, "
                              "300 + (line('T1', 26000) - 36000) * 0.06, "
                            "if_else(line('T1', 26000) <= 48000, 450, "
                            "if_else(line('T1', 26000) <= 48600, "
                              "450 + (line('T1', 26000) - 48000) * 0.25, "
                            "if_else(line('T1', 26000) <= 72000, 600, "
                            "if_else(line('T1', 26000) <= 72600, "
                              "600 + (line('T1', 26000) - 72000) * 0.25, "
                            "if_else(line('T1', 26000) <= 200000, 750, "
                            "if_else(line('T1', 26000) <= 200600, "
                              "750 + (line('T1', 26000) - 200000) * 0.25, "
                            "900))))))))))"
                        )},
        },

        # Ontario LIFT credit (Schedule ON428-A 2024). Verified against a
        # real H&R Block-filed T1: gives $420.28 for $41,979.16 employment
        # income, $41,594.37 net income, single, no kids — matches NOA.
        "lift_max_credit": {
            "title": "LIFT — max credit (line 5 of Sch ON428-A)",
            "type": "money",
            "section": "prov_special_credits_calc",
            "source": {"kind": "computed",
                        "formula": "min(875, (line('T1', 10100) + line('T1', 10400)) * 0.0505)",
                        "comment": "5.05% × employment income, capped at $875 single / $1,750 family for 2024."}},
        "lift_adj_net_income": {
            "title": "LIFT — adjusted net income (line 13 of Sch ON428-A)",
            "type": "money",
            "section": "prov_special_credits_calc",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('T1', 23600) + line('T1', 21300) - line('T1', 11700))"}},
        "lift_individual_excess": {
            "title": "LIFT — individual excess over $32,500 (line 17)",
            "type": "money",
            "section": "prov_special_credits_calc",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('lift_adj_net_income') - 32500)"}},
        "lift_family_excess": {
            "title": "LIFT — family excess over $65,000 (line 37)",
            "type": "money",
            "section": "prov_special_credits_calc",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('lift_adj_net_income') + filing('spouse_net_income') - 65000)"}},
        "lift_excess_used": {
            "title": "LIFT — phase-out excess used (greater of indiv vs family if married)",
            "type": "money",
            "section": "prov_special_credits_calc",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(filing('marital_status') == 'married' or filing('marital_status') == 'common_law', "
                            "max(line('lift_individual_excess'), line('lift_family_excess')), "
                            "line('lift_individual_excess'))"
                        )}},
        "lift_credit": {
            "title": "LIFT — Low-Income Individuals & Families Tax credit (line 62140)",
            "type": "money",
            "section": "prov_special_credits_calc",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('lift_max_credit') - line('lift_excess_used') * 0.05)"}},

        # ON's prov_special_credits = HP minus LIFT.
        # The 42800 formula (in make_428) does:
        #   52000 + surtax − reduction + prov_special_credits
        # So substituting (HP − LIFT) gives:  52000 − LIFT + HP — matches ON428.
        "prov_special_credits": {
            "title": "Ontario tax adjustments (Health Premium minus LIFT)",
            "type": "money",
            "section": "prov_special_credits_calc",
            "source": {"kind": "computed",
                        "formula": "line('on_health_premium') - line('lift_credit')"}},

        # === Ontario CARE credit (Schedule ON479-A) ===
        # Refundable. Multiplier × line 21400 child-care deduction.
        # Multiplier is a step function of family-adjusted income (FAI):
        #   <= 20,000: 75%; -22,500: 73%; ... falling to 0% above 150K.
        "on_care_family_adjusted_income": {
            "title": "CARE — family adjusted income (Sch ON479-A line 5)",
            "type": "money", "section": "prov_refundable_calc",
            "source": {"kind": "computed",
                        "formula": "non_neg(line('T1', 23600)) + non_neg(filing('spouse_net_income')) + line('T1', 21400) + filing('spouse_child_care_expenses') + line('T1', 23500) + filing('spouse_social_benefits_repayment')"}},
        "on_care_rate": {
            "title": "CARE — tax credit rate (Sch ON479-A line 7)",
            "type": "money", "section": "prov_refundable_calc",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(line('on_care_family_adjusted_income') <= 20000, 0.75, "
                            "if_else(line('on_care_family_adjusted_income') <= 22500, 0.73, "
                            "if_else(line('on_care_family_adjusted_income') <= 25000, 0.71, "
                            "if_else(line('on_care_family_adjusted_income') <= 27500, 0.69, "
                            "if_else(line('on_care_family_adjusted_income') <= 30000, 0.67, "
                            "if_else(line('on_care_family_adjusted_income') <= 32500, 0.65, "
                            "if_else(line('on_care_family_adjusted_income') <= 35000, 0.63, "
                            "if_else(line('on_care_family_adjusted_income') <= 37500, 0.61, "
                            "if_else(line('on_care_family_adjusted_income') <= 40000, 0.59, "
                            "if_else(line('on_care_family_adjusted_income') <= 45000, 0.57, "
                            "if_else(line('on_care_family_adjusted_income') <= 50000, 0.55, "
                            "if_else(line('on_care_family_adjusted_income') <= 55000, 0.53, "
                            "if_else(line('on_care_family_adjusted_income') <= 60000, 0.51, "
                            "if_else(line('on_care_family_adjusted_income') <= 63600, 0.49, "
                            "if_else(line('on_care_family_adjusted_income') <= 67200, 0.47, "
                            "if_else(line('on_care_family_adjusted_income') <= 70800, 0.45, "
                            "if_else(line('on_care_family_adjusted_income') <= 74400, 0.43, "
                            "if_else(line('on_care_family_adjusted_income') <= 78000, 0.41, "
                            "if_else(line('on_care_family_adjusted_income') <= 81600, 0.39, "
                            "if_else(line('on_care_family_adjusted_income') <= 85200, 0.37, "
                            "if_else(line('on_care_family_adjusted_income') <= 88800, 0.35, "
                            "if_else(line('on_care_family_adjusted_income') <= 92400, 0.33, "
                            "if_else(line('on_care_family_adjusted_income') <= 96000, 0.31, "
                            "if_else(line('on_care_family_adjusted_income') <= 99600, 0.29, "
                            "if_else(line('on_care_family_adjusted_income') <= 103200, 0.27, "
                            "if_else(line('on_care_family_adjusted_income') <= 106800, 0.25, "
                            "if_else(line('on_care_family_adjusted_income') <= 110400, 0.23, "
                            "if_else(line('on_care_family_adjusted_income') <= 114000, 0.21, "
                            "if_else(line('on_care_family_adjusted_income') <= 117600, 0.19, "
                            "if_else(line('on_care_family_adjusted_income') <= 121200, 0.17, "
                            "if_else(line('on_care_family_adjusted_income') <= 124800, 0.15, "
                            "if_else(line('on_care_family_adjusted_income') <= 128400, 0.13, "
                            "if_else(line('on_care_family_adjusted_income') <= 132000, 0.11, "
                            "if_else(line('on_care_family_adjusted_income') <= 135600, 0.09, "
                            "if_else(line('on_care_family_adjusted_income') <= 139200, 0.07, "
                            "if_else(line('on_care_family_adjusted_income') <= 142800, 0.05, "
                            "if_else(line('on_care_family_adjusted_income') <= 146400, 0.03, "
                            "if_else(line('on_care_family_adjusted_income') <= 150000, 0.01, 0.0)"
                            ")))))))))))))))))))))))))))))))))))))"
                        )}},
        "on_care_credit_v2": {
            "title": "CARE credit value (Sch ON479-A line 8 → ON479 63050)",
            "type": "money", "section": "prov_refundable_calc",
            "source": {"kind": "computed",
                        "formula": "line('T1', 21400) * line('on_care_rate')"}},
        # Override the existing manual_entry on_care_credit so it auto-computes.
        "on_care_credit": {
            "title": "Ontario CARE childcare access tax credit",
            "type": "money", "section": "prov_refundable",
            "source": {"kind": "computed",
                        "formula": "line('on_care_credit_v2')",
                        "comment": "ITA prov: Ontario Taxation Act 2007 s.103.0.5. Refundable; up to 75% of eligible child care expenses, family-income tested."}},
    },
)
(OUT_DIR / "form_428_on.declarative.json").write_text(json.dumps(on428, indent=2, ensure_ascii=False), encoding="utf-8")

# ============= British Columbia =============
bc428 = make_428(
    "BC", "British Columbia",
    brackets_token="@rates.provinces.BC.tax_brackets",
    extra_lines={
        # ----- BC refundable credits -----
        "bc_sales_tax_credit":   {"title": "BC Sales Tax Credit (refundable)",
                                     "type": "money", "section": "prov_refundable",
                                     "source": {"kind": "manual_entry",
                                                 "comment": "Refundable. $75 per adult, $75 per child. Phased out 2% above family income $15,000 (single) / $18,000 (couple)."}},
        "bc_renter_tax_credit":  {"title": "BC Renter's Tax Credit (refundable, NEW 2023+)",
                                     "type": "money", "section": "prov_refundable",
                                     "source": {"kind": "manual_entry",
                                                 "comment": "Refundable. Up to $400. Phased out at family income above $63,000."}},
        "bc_climate_action":     {"title": "BC Climate Action Tax Credit (refundable, paid quarterly)",
                                     "type": "money", "section": "prov_refundable",
                                     "source": {"kind": "manual_entry",
                                                 "comment": "Refundable. Now paid quarterly direct deposit; not strictly on T1 but tracked here."}},
        "bc_seniors_home_reno":  {"title": "BC Home Renovation Tax Credit for Seniors and Persons with Disabilities",
                                     "type": "money", "section": "prov_refundable",
                                     "source": {"kind": "manual_entry",
                                                 "comment": "Refundable. 10% of eligible renovation expenses up to $10,000 (max credit $1,000)."}},
        "prov_reduction": {
            "title": "BC tax reduction (low-income)",
            "type": "money",
            "section": "prov_reduction_calc",
            "source": {"kind": "computed",
                        "formula": "min(line(52000) + line('prov_surtax'), max(0, 522 - 0.0356 * non_neg(line('T1', 23600) - 24338)))",
                        "comment": "BC tax reduction 2025: $522 base, phased out at 3.56% of net income above $24,338. Capped at BC tax."}},
        "62120": {"title": "BC dividend tax credit",
                   "type": "money",
                   "source": {"kind": "computed",
                               "formula": "(slip_sum('T5', 25) + slip_sum('T3', 50)) * 0.12 + (slip_sum('T5', 11) + slip_sum('T3', 32)) * 0.0196"}},
    },
)
(OUT_DIR / "form_428_bc.declarative.json").write_text(json.dumps(bc428, indent=2, ensure_ascii=False), encoding="utf-8")

# ============= Alberta =============
ab428 = make_428(
    "AB", "Alberta",
    brackets_token="@rates.provinces.AB.tax_brackets",
    extra_lines={
        "62120": {"title": "Alberta dividend tax credit",
                   "type": "money",
                   "source": {"kind": "computed",
                               "formula": "(slip_sum('T5', 25) + slip_sum('T3', 50)) * 0.0812 + (slip_sum('T5', 11) + slip_sum('T3', 32)) * 0.0218"}},
        # AB Pension Income Amount (line 58360, max $1,719 in 2025) — overrides
        # the default "Canada employment amount" label inherited from make_428.
        # Statute: Alberta Personal Income Tax Act s.22 (Pension credit).
        # Formula: min(qualifying pension income, $1,719). Pension income comes
        # from federal T1 line 11500 (private pension) + 11600 (split-pension).
        "58360": {"title": "AB Pension income amount (line 58360, max $1,719)",
                   "type": "money", "section": "prov_credits",
                   "source": {"kind": "computed",
                               "formula": "min(1719, line('T1', 11500) + line('T1', 11600))",
                               "comment": "AB Personal Income Tax Act s.22. Up to $1,719 of qualifying pension income."}},
    },
)
(OUT_DIR / "form_428_ab.declarative.json").write_text(json.dumps(ab428, indent=2, ensure_ascii=False), encoding="utf-8")

# ============= Quebec (note: federal Form 428 is for federal-side only; QC residents file separately with Revenu Québec) =============
qc428 = make_428(
    "QC", "Quebec (federal-side abatement)",
    brackets_token="@rates.provinces.QC.tax_brackets",
    feeds_t1_line="44000",  # Quebec abatement on federal return
    extra_lines={
        "44000": {"title": "Refundable Quebec abatement",
                   "source": {"kind": "computed",
                               "formula": "line_42000 * 16.5%",
                               "feeds_t1_line": "44000"}},
    },
)
(OUT_DIR / "form_428_qc.declarative.json").write_text(json.dumps(qc428, indent=2, ensure_ascii=False), encoding="utf-8")

# ============= Manitoba =============
mb428 = make_428("MB", "Manitoba", brackets_token="@rates.provinces.MB.tax_brackets",
    extra_lines={
        "62120": {"title": "Manitoba dividend tax credit", "type": "money",
                   "source": {"kind": "computed",
                               "formula": "(slip_sum('T5', 25) + slip_sum('T3', 50)) * 0.08 + (slip_sum('T5', 11) + slip_sum('T3', 32)) * 0.0072725"}},
        "65000": {"title": "Manitoba personal tax credit (refundable, family income tested)",
                   "type": "money", "section": "prov_refundable",
                   "source": {"kind": "manual_entry",
                               "comment": "$190 per adult + $25 per child, phased out 1% above family net income $15,100. Form MB479."}},
        # === MB Homeowners Affordability Tax Credit (MB479 lines 20-28) ===
        # Replaces the historical Seniors' School Tax Rebate (MB Income Tax Act
        # s.5.1, repealed and merged into this affordability credit).
        # Formula: min(school_taxes - advance, base_amount × (days/365)) - advance
        # Base amount: $350 (general)
        # Statute: MB Income Tax Act s.5.7.
        "mb_school_taxes_paid": {
            "title": "MB — school taxes paid (line 61120 input)",
            "type": "money", "section": "prov_refundable_calc",
            "source": {"kind": "manual_entry",
                        "comment": "Gross school taxes paid in MB for principal residence (MB479 line 61120)."}},
        "mb_homeowners_advance": {
            "title": "MB — homeowners affordability advance received (line 61140)",
            "type": "money", "section": "prov_refundable_calc",
            "source": {"kind": "manual_entry",
                        "comment": "Advance shown on property tax statement (MB479 line 61140); $0 if none."}},
        "mb_days_at_residence": {
            "title": "MB — days qualifying at MB residence (line 61163)",
            "type": "money", "section": "prov_refundable_calc",
            "source": {"kind": "manual_entry",
                        "comment": "Days in 2025 you qualified for the credit; 365 if full-year MB resident."}},
        "mb_homeowners_credit": {
            "title": "MB Homeowners Affordability Tax Credit (refundable, line 28)",
            "type": "money", "section": "prov_refundable",
            "source": {"kind": "computed",
                        "formula": (
                            "non_neg("
                            "  min("
                            "    line('mb_school_taxes_paid') + line('mb_homeowners_advance'),"
                            "    350 * (if_else(line('mb_days_at_residence') > 0, line('mb_days_at_residence'), 0) / 365)"
                            "  ) - line('mb_homeowners_advance')"
                            ")"
                        ),
                        "comment": "MB Income Tax Act s.5.7. Min of (school taxes paid, $350 prorated by days) minus advance already received."}},

        # === MB Renters Affordability Tax Credit (MB479 lines 29-39) ===
        # Statute: MB Income Tax Act s.6.1.
        # For ages 65+: base $400 minus 0.8214% × family income (capped $328.57),
        #   then per-month from full-year base, multiplied by months at MB rental
        # For under-65: $47.91 per month flat
        # Capped at actual rent paid.
        "mb_rent_paid": {
            "title": "MB — rent paid (line 61165 input)",
            "type": "money", "section": "prov_refundable_calc",
            "source": {"kind": "manual_entry",
                        "comment": "Total rent paid for MB principal residence (MB479 line 61165)."}},
        "mb_rental_months": {
            "title": "MB — number of months at MB rental (line 61167 input)",
            "type": "money", "section": "prov_refundable_calc",
            "source": {"kind": "manual_entry",
                        "comment": "Number of months you rented in MB (MB479 line 61167); 12 if full-year."}},
        "mb_renters_per_month_amount": {
            "title": "MB — per-month renters affordability rate",
            "type": "money", "section": "prov_refundable_calc",
            "source": {"kind": "computed",
                        "formula": (
                            "if_else(filing('age') >= 65,"
                            "  max(47.91, (400 - min(328.57, non_neg(line('T1', 23600)) * 0.008214)) / 12),"
                            "  47.91"
                            ")"
                        ),
                        "comment": "MB Income Tax Act s.6.1. Senior phase-in: ($400 - 0.8214% × net inc) / 12, min $47.91. Under-65: flat $47.91/mo."}},
        "mb_renter_credit": {
            "title": "MB Renters Affordability Tax Credit (refundable)",
            "type": "money", "section": "prov_refundable",
            "source": {"kind": "computed",
                        "formula": "min(line('mb_rent_paid'), line('mb_renters_per_month_amount') * line('mb_rental_months'))",
                        "comment": "MB Income Tax Act s.6.1. Capped at actual rent paid."}},

        # MB Education Property Tax Credit was rolled into Homeowners Affordability
        # for 2024+ (MB Income Tax Act s.5.7). Kept as a manual override slot for
        # filers reconciling pre-2024 claims.
        "mb_education_property": {"title": "MB Education Property Tax Credit (legacy, pre-2024)",
                                     "type": "money", "section": "prov_refundable",
                                     "source": {"kind": "manual_entry",
                                                 "comment": "LEGACY (pre-2024). MB Income Tax Act s.5.6 (repealed). For 2024+ use Homeowners Affordability Tax Credit instead."}},
        # MB Family Tax Benefit (Schedule MB428-A 2025) — auto-computed.
        # Reduces MB tax by sum of $2,065 per qualifying status item, less 9% of net income.
        # Refundable-equivalent (offsets MB tax). Goes to Form MB428 line 61470.
        # Quoted form text: "Line 11: Net income from line 23600 of your return × 9% = -"
        # Status items add $2,065 each (or $2,752 for disability ones).
        # Statute: Manitoba Income Tax Act s.4.6 (Family Tax Benefit).
        "mb_ftb_basic":     {"title": "MB FTB — basic amount ($2,065)", "type": "money",
                                "section": "prov_refundable_calc",
                                "source": {"kind": "computed", "formula": "2065"}},
        "mb_ftb_age_self":  {"title": "MB FTB — age amount for self (born 1960 or earlier)",
                                "type": "money", "section": "prov_refundable_calc",
                                "source": {"kind": "computed",
                                            "formula": "if_else(filing('age') >= 65, 2065, 0)"}},
        "mb_ftb_dep_kids":  {"title": "MB FTB — dependent kids born 2007+ ($2,752 each)",
                                "type": "money", "section": "prov_refundable_calc",
                                "source": {"kind": "computed",
                                            "formula": "2752 * filing('num_dependants_under_18')"}},
        "mb_ftb_max_credit": {"title": "MB FTB — sum of basic + claimable amounts",
                                "type": "money", "section": "prov_refundable_calc",
                                "source": {"kind": "computed",
                                            "formula": "line('mb_ftb_basic') + line('mb_ftb_age_self') + line('mb_ftb_dep_kids')"}},
        "mb_ftb_reduction": {"title": "MB FTB — reduction (9% of net income)",
                                "type": "money", "section": "prov_refundable_calc",
                                "source": {"kind": "computed",
                                            "formula": "non_neg(line('T1', 23600)) * 0.09"}},
        "mb_family_tax_benefit": {"title": "MB Family Tax Benefit (auto-computed; line 61470)",
                                     "type": "money", "section": "prov_refundable",
                                     "source": {"kind": "computed",
                                                 "formula": "non_neg(line('mb_ftb_max_credit') - line('mb_ftb_reduction'))",
                                                 "comment": "Manitoba Income Tax Act s.4.6. Schedule MB428-A. Sum of status amounts minus 9% of net income."}},
        "mb_caregiver_credit":   {"title": "MB Primary Caregiver Tax Credit",
                                     "type": "money", "section": "prov_refundable",
                                     "source": {"kind": "manual_entry",
                                                 "comment": "Refundable. Up to $1,400 per care recipient for unpaid caregivers."}},
    })
(OUT_DIR / "form_428_mb.declarative.json").write_text(json.dumps(mb428, indent=2, ensure_ascii=False), encoding="utf-8")

# ============= Saskatchewan =============
sk428 = make_428("SK", "Saskatchewan", brackets_token="@rates.provinces.SK.tax_brackets",
    extra_lines={
        "62120": {"title": "Saskatchewan dividend tax credit", "type": "money",
                   "source": {"kind": "computed",
                               "formula": "(slip_sum('T5', 25) + slip_sum('T3', 50)) * 0.11 + (slip_sum('T5', 11) + slip_sum('T3', 32)) * 0.02105"}},
        "65000": {"title": "Saskatchewan low-income tax credit (refundable)",
                   "type": "money", "section": "prov_refundable",
                   "source": {"kind": "manual_entry",
                               "comment": "Refundable, paid quarterly with GST credit."}},
        "sk_active_families":  {"title": "Saskatchewan Active Families Benefit",
                                   "type": "money", "section": "prov_refundable",
                                   "source": {"kind": "manual_entry",
                                               "comment": "Refundable. Up to $150 per child for sport/recreation/cultural activities. Family income tested."}},
        "sk_home_reno":        {"title": "Saskatchewan Home Renovation Tax Credit",
                                   "type": "money", "section": "prov_refundable",
                                   "source": {"kind": "manual_entry",
                                               "comment": "Refundable. 10.5% of eligible expenses up to $20,000 (max credit $2,100). Means-tested."}},
        "sk_first_time_buyer": {"title": "SK First-Time Home Buyers' Tax Credit",
                                   "type": "money", "section": "prov_refundable",
                                   "source": {"kind": "manual_entry",
                                               "comment": "Provincial parallel to federal home buyer's credit. ~$1,100 (10.5% × $10,500 amount in 2025)."}},
    })
(OUT_DIR / "form_428_sk.declarative.json").write_text(json.dumps(sk428, indent=2, ensure_ascii=False), encoding="utf-8")

# ============= Nova Scotia =============
ns428 = make_428("NS", "Nova Scotia", brackets_token="@rates.provinces.NS.tax_brackets",
    extra_lines={
        "ns_affordable_living":   {"title": "NS Affordable Living Tax Credit (refundable)",
                                      "type": "money", "section": "prov_refundable",
                                      "source": {"kind": "manual_entry",
                                                  "comment": "Refundable. $255 base + $60 per dependant child. Phased out 5% above family income $30,000."}},
        "ns_poverty_reduction":   {"title": "NS Poverty Reduction Credit (refundable)",
                                      "type": "money", "section": "prov_refundable",
                                      "source": {"kind": "manual_entry",
                                                  "comment": "Refundable, $500 max. For income assistance recipients only."}},
        # NS Volunteer Firefighter / SAR — flat $500 if filer has 200+ hours of
        # qualifying service. Filer toggles via filing("is_volunteer_firefighter").
        # Form NS479 line 62400. Statute: NS Income Tax Act s.39 (Volunteer firefighter credit).
        "ns_volunteer_firefighter":{"title": "NS Volunteer Firefighters/Search-and-Rescue tax credit (refundable, NS479 line 62400)",
                                       "type": "money", "section": "prov_refundable",
                                       "source": {"kind": "computed",
                                                   "formula": "if_else(filing('is_volunteer_firefighter'), 500, 0)",
                                                   "comment": "NS Income Tax Act s.39. $500 flat if 200+ hours of qualifying service."}},
        # NS Children's Sports & Arts Tax Credit (NS479 line 62410).
        # Refundable. Up to $500 of expenses per child × the lowest NS bracket rate (8.79% in 2025).
        # Statute: NS Income Tax Act s.40.
        "ns_children_sports_arts_expenses": {
            "title": "NS — children's sports/arts expenses (NS479 line 62410 input)",
            "type": "money", "section": "prov_refundable_calc",
            "source": {"kind": "manual_entry",
                        "comment": "Total eligible expenses for kids' sports/arts/recreation, max $500/child. User enters total (after cap)."}},
        "ns_children_sports_arts": {
            "title": "NS Children's Sports & Arts Tax Credit (refundable)",
            "type": "money", "section": "prov_refundable",
            "source": {"kind": "computed",
                        "formula": "line('ns_children_sports_arts_expenses') * 0.0879",
                        "comment": "NS Income Tax Act s.40. Expenses (capped at $500/child) × NS lowest bracket rate."}},
        # NS Naturopath Tax Credit (NS Income Tax Act s.12) — REPEALED for 2014+.
        # Kept as manual_entry for users filing pre-2014 returns.
        "ns_naturopath_legacy": {
            "title": "NS Naturopath Tax Credit (REPEALED 2014+; legacy years only)",
            "type": "money", "section": "prov_refundable",
            "source": {"kind": "manual_entry",
                        "comment": "REPEALED for 2014+ tax years. NS Income Tax Act s.12 (repealed). Available for legacy filings only."}},
        # NS Graduate Tax Credit (NS Income Tax Act s.17) — REPEALED for 2014+.
        "ns_graduate_legacy": {
            "title": "NS Graduate Tax Credit (REPEALED 2014+; legacy years only)",
            "type": "money", "section": "prov_refundable",
            "source": {"kind": "manual_entry",
                        "comment": "REPEALED for 2014+ tax years. NS Income Tax Act s.17 (repealed). Was up to $2,500 for new graduates; replaced by federal mobility/student programs."}},
        "prov_reduction": {"title": "Nova Scotia low-income tax reduction",
                            "type": "money", "section": "prov_reduction_calc",
                            "source": {"kind": "computed",
                                        "formula": "min(line(52000) + line('prov_surtax'), max(0, (300 + 300 * filing('has_eligible_spouse_or_dependant_for_credit') + 165 * filing('num_dependants_under_18')) - 0.05 * non_neg(line('T1', 23600) - 30000)))",
                                        "comment": "NS reduction 2025: $300 personal + $300 spouse/eligible dependant + $165 per child, phased out 5% above family net income $30,000."}},
        "62120": {"title": "Nova Scotia dividend tax credit", "type": "money",
                   "source": {"kind": "computed",
                               "formula": "(slip_sum('T5', 25) + slip_sum('T3', 50)) * 0.0885 + (slip_sum('T5', 11) + slip_sum('T3', 32)) * 0.0299"}},
    })
(OUT_DIR / "form_428_ns.declarative.json").write_text(json.dumps(ns428, indent=2, ensure_ascii=False), encoding="utf-8")

# ============= New Brunswick =============
nb428 = make_428("NB", "New Brunswick", brackets_token="@rates.provinces.NB.tax_brackets",
    extra_lines={
        "prov_reduction": {"title": "New Brunswick low-income tax reduction",
                            "type": "money", "section": "prov_reduction_calc",
                            "source": {"kind": "computed",
                                        "formula": "min(line(52000) + line('prov_surtax'), max(0, (665 + 665 * filing('has_eligible_spouse_or_dependant_for_credit')) - 0.05 * non_neg(line('T1', 23600) - 19177)))",
                                        "comment": "NB reduction 2025: $665 personal + $665 spouse/eligible dependant, phased out 5% above $19,177."}},
        "62120": {"title": "New Brunswick dividend tax credit", "type": "money",
                   "source": {"kind": "computed",
                               "formula": "(slip_sum('T5', 25) + slip_sum('T3', 50)) * 0.14 + (slip_sum('T5', 11) + slip_sum('T3', 32)) * 0.0275"}},
    })
(OUT_DIR / "form_428_nb.declarative.json").write_text(json.dumps(nb428, indent=2, ensure_ascii=False), encoding="utf-8")

# ============= Newfoundland and Labrador =============
nl428 = make_428("NL", "Newfoundland and Labrador", brackets_token="@rates.provinces.NL.tax_brackets",
    extra_lines={
        "nl_income_supplement":   {"title": "NL Income Supplement (refundable)",
                                      "type": "money", "section": "prov_refundable",
                                      "source": {"kind": "manual_entry",
                                                  "comment": "Refundable. Up to $520 single / $1,040 couple. Phase-out above family income $15,000."}},
        "nl_seniors_benefit":     {"title": "NL Seniors' Benefit (refundable)",
                                      "type": "money", "section": "prov_refundable",
                                      "source": {"kind": "manual_entry",
                                                  "comment": "Refundable, age 65+. Up to $1,540, phased out above income $30,000."}},
        "nl_physical_activity":   {"title": "NL Physical Activity Tax Credit",
                                      "type": "money", "section": "prov_refundable",
                                      "source": {"kind": "manual_entry",
                                                  "comment": "Refundable. Up to $2,000 per family, max $174/person credit. NL residents only."}},
        "nl_volunteer_firefighter":{"title": "NL Volunteer Firefighter / Search-and-Rescue Volunteer Tax Credit",
                                       "type": "money", "section": "prov_refundable",
                                       "source": {"kind": "manual_entry"}},
        "prov_reduction": {"title": "Newfoundland and Labrador low-income tax reduction",
                            "type": "money", "section": "prov_reduction_calc",
                            "source": {"kind": "computed",
                                        "formula": "min(line(52000) + line('prov_surtax'), max(0, (755 + 419 * filing('has_eligible_spouse_or_dependant_for_credit')) - 0.16 * non_neg(line('T1', 23600) - 22773)))",
                                        "comment": "NL reduction 2025: $755 personal + $419 spouse, phased out 16% above $22,773."}},
        "62120": {"title": "NL dividend tax credit", "type": "money",
                   "source": {"kind": "computed",
                               "formula": "(slip_sum('T5', 25) + slip_sum('T3', 50)) * 0.063 + (slip_sum('T5', 11) + slip_sum('T3', 32)) * 0.035"}},
    })
(OUT_DIR / "form_428_nl.declarative.json").write_text(json.dumps(nl428, indent=2, ensure_ascii=False), encoding="utf-8")

# ============= Prince Edward Island =============
pe428 = make_428("PE", "Prince Edward Island", brackets_token="@rates.provinces.PE.tax_brackets",
    extra_lines={
        "pe_senior_care_at_home": {"title": "PE Seniors Care at Home Tax Credit",
                                      "type": "money", "section": "prov_refundable",
                                      "source": {"kind": "manual_entry",
                                                  "comment": "Refundable, up to $750 to seniors paying for in-home care."}},
        "pe_volunteer_firefighter":{"title": "PE Volunteer Firefighter / Search-and-Rescue tax credit",
                                       "type": "money", "section": "prov_refundable",
                                       "source": {"kind": "manual_entry"}},
        "pe_equity_credit":       {"title": "PE Equity Tax Credit (investments in eligible PE small businesses)",
                                      "type": "money", "section": "prov_refundable",
                                      "source": {"kind": "manual_entry",
                                                  "comment": "Refundable. 35% of investment up to $20K (max credit $7K)."}},
        "prov_reduction": {"title": "PEI low-income tax reduction",
                            "type": "money", "section": "prov_reduction_calc",
                            "source": {"kind": "computed",
                                        "formula": "min(line(52000) + line('prov_surtax'), max(0, (250 + 200 * filing('has_eligible_spouse_or_dependant_for_credit') + 125 * filing('num_dependants_under_18')) - 0.05 * non_neg(line('T1', 23600) - 21500)))",
                                        "comment": "PE reduction 2025: $250 personal + $200 spouse + $125/child, phased out 5% above $21,500."}},
        "62120": {"title": "PEI dividend tax credit", "type": "money",
                   "source": {"kind": "computed",
                               "formula": "(slip_sum('T5', 25) + slip_sum('T3', 50)) * 0.105 + (slip_sum('T5', 11) + slip_sum('T3', 32)) * 0.013"}},
    })
(OUT_DIR / "form_428_pe.declarative.json").write_text(json.dumps(pe428, indent=2, ensure_ascii=False), encoding="utf-8")

# ============= Yukon =============
yt428 = make_428("YT", "Yukon", brackets_token="@rates.provinces.YT.tax_brackets",
    extra_lines={
        "yt_carbon_rebate":       {"title": "Yukon Carbon Price Rebate (refundable)",
                                      "type": "money", "section": "prov_refundable",
                                      "source": {"kind": "manual_entry",
                                                  "comment": "Refundable. Quarterly rebate of carbon tax revenue."}},
        "yt_first_nations":       {"title": "Yukon First Nations Income Tax Credit",
                                      "type": "money", "section": "prov_refundable",
                                      "source": {"kind": "manual_entry",
                                                  "comment": "Refundable for First Nations citizens of self-governing nations under YFNT."}},
        "yt_childrens_fitness":   {"title": "Yukon Children's Fitness Tax Credit",
                                      "type": "money", "section": "prov_refundable",
                                      "source": {"kind": "manual_entry",
                                                  "comment": "Refundable. 6.4% of fitness expenses up to $1,000 per child."}},
        "yt_renewable_energy":    {"title": "Yukon Renewable Energy & Conservation Credit",
                                      "type": "money", "section": "prov_refundable",
                                      "source": {"kind": "manual_entry"}},
        "yukon_minimum_tax": {"title": "Yukon minimum tax (parallel to federal AMT)",
                                "type": "money", "section": "prov_special_credits_calc",
                                "source": {"kind": "computed",
                                            "formula": "non_neg(line('T691', 'amt_calculated') - line('T691', 'regular_net_federal_tax')) * 0.4565",
                                            "comment": "YT applies an additional minimum tax: ~45.65% of federal AMT excess. Approximate; refine when needed."}},
        "62120": {"title": "Yukon dividend tax credit", "type": "money",
                   "source": {"kind": "computed",
                               "formula": "(slip_sum('T5', 25) + slip_sum('T3', 50)) * 0.1202 + (slip_sum('T5', 11) + slip_sum('T3', 32)) * 0.0067"}},
    })
(OUT_DIR / "form_428_yt.declarative.json").write_text(json.dumps(yt428, indent=2, ensure_ascii=False), encoding="utf-8")

# ============= Northwest Territories =============
nt428 = make_428("NT", "Northwest Territories", brackets_token="@rates.provinces.NT.tax_brackets",
    extra_lines={
        "62120": {"title": "NT dividend tax credit", "type": "money",
                   "source": {"kind": "computed",
                               "formula": "(slip_sum('T5', 25) + slip_sum('T3', 50)) * 0.115 + (slip_sum('T5', 11) + slip_sum('T3', 32)) * 0.06"}},
        "63100": {"title": "NT cost-of-living tax credit (refundable, on NT479)",
                   "type": "money", "section": "prov_refundable",
                   "source": {"kind": "manual_entry",
                               "comment": "NT cost-of-living credit: refundable per-adult amount. Filed via Form NT479."}},
    })
(OUT_DIR / "form_428_nt.declarative.json").write_text(json.dumps(nt428, indent=2, ensure_ascii=False), encoding="utf-8")

# ============= Nunavut =============
nu428 = make_428("NU", "Nunavut", brackets_token="@rates.provinces.NU.tax_brackets",
    extra_lines={
        "62120": {"title": "NU dividend tax credit", "type": "money",
                   "source": {"kind": "computed",
                               "formula": "(slip_sum('T5', 25) + slip_sum('T3', 50)) * 0.0551 + (slip_sum('T5', 11) + slip_sum('T3', 32)) * 0.026"}},
        "63100": {"title": "Nunavut cost-of-living tax credit (refundable)",
                   "type": "money", "section": "prov_refundable",
                   "source": {"kind": "manual_entry",
                               "comment": "NU cost-of-living credit: refundable, claimed on Form NU479."}},
    })
(OUT_DIR / "form_428_nu.declarative.json").write_text(json.dumps(nu428, indent=2, ensure_ascii=False), encoding="utf-8")

# Quebec abatement formula was broken (used `16.5%` syntax). Re-write properly.
qc428["lines"]["44000"] = {
    "title": "Refundable Quebec abatement",
    "type": "money",
    "source": {"kind": "computed",
                "formula": "line('T1', 42000) * 0.165",
                "feeds_t1_line": "44000",
                "comment": "ITA s.120(2): QC residents get a 16.5% reduction of basic federal tax."},
}
(OUT_DIR / "form_428_qc.declarative.json").write_text(json.dumps(qc428, indent=2, ensure_ascii=False), encoding="utf-8")

print(f"Wrote {len(list(OUT_DIR.glob('form_428_*.declarative.json')))} provincial 428 declaratives")
