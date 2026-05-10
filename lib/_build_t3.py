"""Build a comprehensive T3 trust return + schedules.

ITA s.104-108 governs trust taxation.
ITA s.122(1) sets the trust tax rate.

Trust types (T3 box 1 codes):
  1 = inter vivos trust → flat 33% federal
  2 = Graduated Rate Estate (GRE, first 36 months testamentary) → graduated
  3 = testamentary trust (other) → flat 33%
  4 = Qualified Disability Trust (QDT) → graduated
  5 = spousal trust (alter ego, joint partner) → flat 33% on retained
  6 = alter ego / joint partner during settlor's life → graduated until death
  7 = unit trust → flat 33%
  8 = communal organization → special

Federal tax computation:
  - Type 2 (GRE) and 4 (QDT): graduated brackets (same as personal T1)
  - All others: flat 33% (per s.122(1))

Plus provincial trust tax (mirrors personal T1 brackets for the trust's
province of residence — typically province where the trust is administered).

T3 Schedules:
  T3_SCHEDULE_1   — Capital gains (T3 trust beneficiary)
  T3_SCHEDULE_8   — Capital cost allowance for trust property
  T3_SCHEDULE_9   — Allocations and designations to beneficiaries
  T3_SCHEDULE_11  — Federal income tax (graduated rates if applicable)
  T3_SCHEDULE_12  — Minimum tax (AMT for trusts)
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_trust"


# =======================================================================
# T3 main return
# =======================================================================
t3 = {
    "form_code": "T3",
    "title": "T3 Trust Income Tax and Information Return",
    "form_type": "trust_return",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        # Identification
        "trust_name": {"title": "Trust name", "type": "string", "section": "identification",
                       "source": {"kind": "manual_entry"}},
        "trust_account_number": {"title": "Trust account number", "type": "string", "section": "identification",
                                 "source": {"kind": "manual_entry"}},
        "trust_type": {"title": "Trust type code (1-8)", "type": "int", "section": "identification",
                       "source": {"kind": "manual_entry",
                                  "comment": "1=inter vivos, 2=GRE (first 36 months), 3=testamentary other, 4=QDT, 5=spousal, 6=alter ego, 7=unit, 8=communal."}},
        "tax_year_end": {"title": "Tax year end date", "type": "date", "section": "identification",
                         "source": {"kind": "manual_entry"}},
        "province_of_residence": {"title": "Province of residence (Dec 31)",
                                  "type": "string", "section": "identification",
                                  "source": {"kind": "computed",
                                             "formula": "filing('province')"}},
        # Income (Step 2)
        "01": {"title": "Taxable capital gains",
               "type": "money", "section": "income",
               "source": {"kind": "computed",
                          "formula": "line('T3_SCHEDULE_1', 'taxable_capital_gains')"}},
        "02": {"title": "Pension income",
               "type": "money", "section": "income",
               "source": {"kind": "manual_entry"}},
        "03": {"title": "Actual amount of dividends from taxable Cdn corps",
               "type": "money", "section": "income",
               "source": {"kind": "manual_entry"}},
        "04": {"title": "Foreign business income",
               "type": "money", "section": "income",
               "source": {"kind": "manual_entry"}},
        "05": {"title": "Foreign non-business income",
               "type": "money", "section": "income",
               "source": {"kind": "manual_entry"}},
        "06": {"title": "Other investment income (interest)",
               "type": "money", "section": "income",
               "source": {"kind": "manual_entry"}},
        "07": {"title": "Business income",
               "type": "money", "section": "income",
               "source": {"kind": "manual_entry"}},
        "08": {"title": "Net rental income",
               "type": "money", "section": "income",
               "source": {"kind": "manual_entry"}},
        "10": {"title": "Other income",
               "type": "money", "section": "income",
               "source": {"kind": "manual_entry"}},
        "11": {"title": "Total income before allocations",
               "type": "money", "section": "income",
               "source": {"kind": "computed",
                          "formula": (
                              "line('01') + line('02') + line('03') + line('04') + "
                              "line('05') + line('06') + line('07') + line('08') + line('10')"
                          )}},
        # Allocations (Step 4) — trust is a flow-through; what's NOT allocated is taxed at trust level
        "23": {"title": "Total income allocated/designated to beneficiaries (Schedule 9)",
               "type": "money", "section": "allocations",
               "source": {"kind": "computed",
                          "formula": "line('T3_SCHEDULE_9', 'total_allocations')",
                          "comment": "Per s.104(6). Trust deducts amounts paid/payable to beneficiaries."}},
        "24": {"title": "Net income for trust = total income - allocations",
               "type": "money", "section": "net_income",
               "source": {"kind": "computed",
                          "formula": "non_neg(line('11') - line('23'))",
                          "comment": "Retained income taxed at the trust level."}},
        # Deductions (Step 5)
        "26": {"title": "Non-capital losses CF claimed",
               "type": "money", "section": "deductions",
               "source": {"kind": "computed",
                          "formula": "min(state('trust_noncap_loss_cf'), line('24'))"}},
        "27": {"title": "Net capital losses CF claimed",
               "type": "money", "section": "deductions",
               "source": {"kind": "computed",
                          "formula": "min(state('trust_capital_loss_cf'), line('01'))"}},
        # Taxable income
        "30": {"title": "Trust taxable income",
               "type": "money", "section": "taxable_income",
               "source": {"kind": "computed",
                          "formula": "non_neg(line('24') - line('26') - line('27'))"}},
        # Tax payable
        "47": {"title": "Federal tax payable",
               "type": "money", "section": "tax",
               "source": {"kind": "computed",
                          "formula": "line('T3_SCHEDULE_11', 'federal_tax')",
                          "comment": "Computed on Schedule 11 — graduated for GRE/QDT, flat 33% for others."}},
        "48": {"title": "Provincial tax payable (mirrors personal brackets in trust's province)",
               "type": "money", "section": "tax",
               "source": {"kind": "computed",
                          "formula": "filing('trust_provincial_tax')",
                          "comment": "Filer enters; provincial trust tax mirrors personal T1 provincial brackets."}},
        "49": {"title": "Total tax payable",
               "type": "money", "section": "tax",
               "source": {"kind": "computed",
                          "formula": "line('47') + line('48')"}},
        "50": {"title": "Tax instalments paid",
               "type": "money", "section": "payable",
               "source": {"kind": "manual_entry"}},
        "51": {"title": "Refund",
               "type": "money", "section": "payable",
               "source": {"kind": "computed",
                          "formula": "non_neg(line('50') - line('49'))"}},
        "52": {"title": "Balance owing",
               "type": "money", "section": "payable",
               "source": {"kind": "computed",
                          "formula": "non_neg(line('49') - line('50'))"}},
        # Carryforward state outputs
        "close_trust_noncap_loss_cf": {"title": "Closing non-cap loss CF",
                                       "type": "money", "section": "carryover",
                                       "state_out_key": "trust_noncap_loss_cf",
                                       "source": {"kind": "computed",
                                                  "formula": "non_neg(state('trust_noncap_loss_cf') - line('26'))"}},
        "close_trust_capital_loss_cf": {"title": "Closing cap loss CF",
                                        "type": "money", "section": "carryover",
                                        "state_out_key": "trust_capital_loss_cf",
                                        "source": {"kind": "computed",
                                                   "formula": "non_neg(state('trust_capital_loss_cf') - line('27'))"}},
    }
}


# =======================================================================
# T3 Schedule 1 — Capital Gains
# =======================================================================
t3_sch_1 = {
    "form_code": "T3_SCHEDULE_1",
    "title": "T3 Schedule 1 — Capital Gains",
    "form_type": "trust_schedule",
    "feeds_form": "T3",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "proceeds_disposition": {"title": "Proceeds of disposition",
                                 "type": "money", "section": "input",
                                 "source": {"kind": "manual_entry"}},
        "acb": {"title": "Adjusted cost base",
                "type": "money", "section": "input",
                "source": {"kind": "manual_entry"}},
        "expenses": {"title": "Outlays + expenses of disposition",
                     "type": "money", "section": "input",
                     "source": {"kind": "manual_entry"}},
        "net_capital_gain_loss": {"title": "Net capital gain (loss)",
                                  "type": "money", "section": "calc",
                                  "source": {"kind": "computed",
                                             "formula": "line('proceeds_disposition') - line('acb') - line('expenses')"}},
        "taxable_capital_gains": {"title": "Taxable capital gains (50% inclusion)",
                                  "type": "money", "section": "output",
                                  "source": {"kind": "computed",
                                             "formula": "non_neg(line('net_capital_gain_loss')) * 0.5"}},
    }
}


# =======================================================================
# T3 Schedule 8 — CCA for trust-held property
# =======================================================================
t3_sch_8 = {
    "form_code": "T3_SCHEDULE_8",
    "title": "T3 Schedule 8 — Capital Cost Allowance",
    "form_type": "trust_schedule",
    "feeds_form": "T3",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "uccc_class_1_open": {"title": "Class 1 (buildings) UCC opening",
                              "type": "money", "section": "class_1",
                              "source": {"kind": "computed",
                                         "formula": "state('trust_class_1_ucc')"}},
        "additions_class_1": {"title": "Class 1 additions",
                              "type": "money", "section": "class_1",
                              "source": {"kind": "manual_entry"}},
        "cca_class_1": {"title": "Class 1 CCA (4%)",
                        "type": "money", "section": "class_1",
                        "source": {"kind": "computed",
                                   "formula": "non_neg(line('uccc_class_1_open') + line('additions_class_1') * 1.5) * 0.04"}},
        "uccc_class_1_close": {"title": "Class 1 UCC closing",
                               "type": "money", "section": "class_1",
                               "state_out_key": "trust_class_1_ucc",
                               "source": {"kind": "computed",
                                          "formula": "non_neg(line('uccc_class_1_open') + line('additions_class_1') - line('cca_class_1'))"}},
        "total_cca": {"title": "Total CCA (deducted in computing trust income)",
                      "type": "money", "section": "output",
                      "source": {"kind": "computed",
                                 "formula": "line('cca_class_1')"}},
    }
}


# =======================================================================
# T3 Schedule 9 — Allocations and Designations to Beneficiaries
# =======================================================================
t3_sch_9 = {
    "form_code": "T3_SCHEDULE_9",
    "title": "T3 Schedule 9 — Income Allocations and Designations to Beneficiaries",
    "form_type": "trust_schedule",
    "feeds_form": "T3",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "allocated_capital_gains": {"title": "Allocated taxable capital gains",
                                    "type": "money", "section": "allocations",
                                    "source": {"kind": "manual_entry"}},
        "allocated_dividends": {"title": "Allocated taxable Cdn dividends",
                                "type": "money", "section": "allocations",
                                "source": {"kind": "manual_entry"}},
        "allocated_pension": {"title": "Allocated pension/annuity income",
                              "type": "money", "section": "allocations",
                              "source": {"kind": "manual_entry"}},
        "allocated_other": {"title": "Allocated other income (interest, business, etc.)",
                            "type": "money", "section": "allocations",
                            "source": {"kind": "manual_entry"}},
        "total_allocations": {"title": "Total allocations to beneficiaries (T3 line 23)",
                              "type": "money", "section": "output",
                              "source": {"kind": "computed",
                                         "formula": (
                                             "line('allocated_capital_gains') + "
                                             "line('allocated_dividends') + "
                                             "line('allocated_pension') + "
                                             "line('allocated_other')"
                                         )}},
    }
}


# =======================================================================
# T3 Schedule 11 — Federal tax computation
# Per ITA s.122(1):
#   Type 2 (GRE) and 4 (QDT) → graduated brackets (same as personal T1)
#   All other types → flat 33%
# =======================================================================
t3_sch_11 = {
    "form_code": "T3_SCHEDULE_11",
    "title": "T3 Schedule 11 — Federal Tax Calculation",
    "form_type": "trust_schedule",
    "feeds_form": "T3",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "uses_graduated_rates": {"title": "Trust uses graduated rates (GRE or QDT)?",
                                 "type": "boolean", "section": "calc",
                                 "source": {"kind": "computed",
                                            "formula": "if_else(line('T3', 'trust_type') == 2, 1, if_else(line('T3', 'trust_type') == 4, 1, 0))"}},
        "tax_at_graduated_rates": {"title": "Tax computed at graduated personal rates (if applicable)",
                                   "type": "money", "section": "calc",
                                   "source": {"kind": "computed",
                                              "formula": "apply_brackets(line('T3', 30), rates.federal.tax_brackets)"}},
        "tax_at_flat_rate": {"title": "Tax computed at flat 33%",
                             "type": "money", "section": "calc",
                             "source": {"kind": "computed",
                                        "formula": "line('T3', 30) * 0.33",
                                        "comment": "ITA s.122(1). Flat 33% for non-GRE non-QDT trusts."}},
        "federal_tax": {"title": "Federal tax payable (T3 line 47)",
                        "type": "money", "section": "output",
                        "source": {"kind": "computed",
                                   "formula": "if_else(line('uses_graduated_rates'), line('tax_at_graduated_rates'), line('tax_at_flat_rate'))"}},
    }
}


# =======================================================================
# T3 Schedule 12 — Minimum Tax (AMT)
# Trusts are subject to AMT under s.127.5+. Mirror personal AMT structure.
# =======================================================================
t3_sch_12 = {
    "form_code": "T3_SCHEDULE_12",
    "title": "T3 Schedule 12 — Minimum Tax",
    "form_type": "trust_schedule",
    "feeds_form": "T3",
    "applicable_years": list(range(2018, 2027)),
    "lines": {
        "amt_taxable_income": {"title": "AMT-adjusted taxable income",
                               "type": "money", "section": "amt_calc",
                               "source": {"kind": "computed",
                                          "formula": "line('T3', 30) + line('T3', '01')",
                                          "comment": "Add back 50% non-taxable cap gains as preference."}},
        "amt_exemption": {"title": "AMT exemption ($173K for trusts since 2024)",
                          "type": "money", "section": "amt_calc",
                          "source": {"kind": "computed",
                                     "formula": "173205",
                                     "comment": "Same threshold as personal post-2024."}},
        "amt_calculated": {"title": "AMT (20.5% × excess over exemption)",
                           "type": "money", "section": "output",
                           "source": {"kind": "computed",
                                      "formula": "non_neg((line('amt_taxable_income') - line('amt_exemption')) * 0.205)"}},
    }
}


SCHEDULES = [
    ("t3", t3),
    ("t3_schedule_1", t3_sch_1),
    ("t3_schedule_8", t3_sch_8),
    ("t3_schedule_9", t3_sch_9),
    ("t3_schedule_11", t3_sch_11),
    ("t3_schedule_12", t3_sch_12),
]


if __name__ == "__main__":
    for filename, payload in SCHEDULES:
        p = OUT / f"{filename}.declarative.json"
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {p.name}: {len(payload['lines'])} lines")
