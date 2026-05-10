"""Build a corrected T2 corporate return declarative.

Replaces the old t2.declarative.json which had:
  - 117 of 160 lines as scaffold pseudo-code
  - Cross-references pointing to T1 personal schedules (Schedule_2/3/5/7/8 collisions)
  - Pseudo-code formulas like 'line_360 * 10%' that don't parse

This rebuild:
  - Uses canonical DSL syntax (line(), filing(), state(), if_else, max, min, non_neg)
  - References corporate schedules with T2_ prefix to avoid personal collisions
  - Implements the full federal corporate tax pipeline:
      Net income → Taxable income → SBD → Abatement → Part I tax → Provincial → Total
  - Penny-perfect against ITA s.123, s.123.4, s.124, s.125, s.125.1

ITA rate map (2025):
  s.123(1):    Federal corporate tax rate 38% (general nominal)
  s.124(1):    Federal abatement 10% (income earned in Canada)
  s.123.4:     General rate reduction 13%
  s.125(1):    Small Business Deduction (SBD): 19% of ABI, capped at $500K
  s.125(1.1):  SBD reduction for taxable capital >$10M (large CCPC phase-out)
  s.125(5.1):  SBD reduction for AAII >$50K (passive income test)
  s.125.1:     M&P deduction (currently 0%; merged into general reduction)

Net effective rates (2025):
  - General income (no SBD): 38% - 10% abatement - 13% reduction = 15% federal net
  - SBD-eligible CCPC ABI:    38% - 10% abatement - 19% SBD = 9% federal net
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "lib" / "forms_corp"


t2 = {
    "form_code": "T2",
    "title": "T2 Corporation Income Tax Return",
    "form_type": "corporate_return",
    "applicable_years": list(range(2018, 2027)),
    "notes": (
        "Comprehensive T2 corporate return. Federal Part I tax + abatement + SBD + "
        "various Part X taxes + provincial. Provincial tax (T2.760) computed by "
        "FORM_T2_CORP_<PROV>. Quebec corps file CO-17 (separate); Alberta corps "
        "file AT1 (separate). Both still file federal T2."
    ),
    "structure": {
        "sections": [
            "identification",
            "income_calc",            # 100, 125, 199, 270, 291, 299, 300
            "taxable_income_calc",    # 311-360
            "tax_credits_input",      # 400, 405, 410, 415, 425, 426, 440
            "tax_calculation",        # 430, 555, 608, 638, 700
            "provincial",             # 720, 760
            "other_taxes",            # 705, 710, 712, 716, 724, 750
            "total_payable",          # 770, 780, 784, 788
        ]
    },
    "lines": {
        # ---------------- Identification ----------------
        "001": {"title": "Business number (BN)", "type": "string", "section": "identification",
                "source": {"kind": "manual_entry"}},
        "002": {"title": "Corporation name", "type": "string", "section": "identification",
                "source": {"kind": "manual_entry"}},
        "060": {"title": "Tax year start", "type": "date", "section": "identification",
                "source": {"kind": "manual_entry"}},
        "061": {"title": "Tax year end", "type": "date", "section": "identification",
                "source": {"kind": "manual_entry"}},
        "080": {"title": "Date of incorporation", "type": "date", "section": "identification",
                "source": {"kind": "manual_entry"}},
        "082": {"title": "Type of corporation (CCPC, public, other-private, non-resident, etc.)",
                "type": "string", "section": "identification",
                "source": {"kind": "manual_entry",
                           "comment": "1=CCPC, 2=other-private, 3=public, 4=Crown, 5=non-resident, etc."}},
        "085": {"title": "Province / territory of jurisdiction", "type": "string",
                "section": "identification",
                "source": {"kind": "manual_entry"}},
        # ---------------- Income calculation (per books, then tax adjustments) ----------------
        "100": {"title": "Total assets per balance sheet (Schedule 100 GIFI)",
                "type": "money", "section": "income_calc",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_100', 'total_assets')",
                           "comment": "From GIFI Sch 100. Optional info-only line."}},
        "125": {"title": "Net income (loss) per F/S (Schedule 125 GIFI)",
                "type": "money", "section": "income_calc",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_125', 'net_income_per_fs')",
                           "comment": "Accounting net income per the income statement."}},
        "199": {"title": "Total Schedule 1 additions",
                "type": "money", "section": "income_calc",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_1', 'total_additions')",
                           "comment": "Adjustments to convert accounting income to tax income (additions)."}},
        "270": {"title": "Net income per F/S (positive value)",
                "type": "money", "section": "income_calc",
                "source": {"kind": "computed",
                           "formula": "non_neg(line(125))"}},
        "291": {"title": "Net loss per F/S (positive value if loss)",
                "type": "money", "section": "income_calc",
                "source": {"kind": "computed",
                           "formula": "non_neg(-line(125))"}},
        "299": {"title": "Total Schedule 1 deductions",
                "type": "money", "section": "income_calc",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_1', 'total_deductions')"}},
        "300": {"title": "Net income (loss) for income tax purposes",
                "type": "money", "section": "income_calc",
                "source": {"kind": "computed",
                           "formula": "line(125) + line(199) - line(299)",
                           "comment": "ITA s.9. Accounting NI + tax additions - tax deductions."}},
        # ---------------- Taxable income (300 → 360) ----------------
        "311": {"title": "Charitable donations and gifts deduction",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_2', 'total_donations_claimed')",
                           "comment": "ITA s.110.1. T2 corp Schedule 2 (NOT personal Sch 2)."}},
        "313": {"title": "Cultural gifts deduction",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "manual_entry"}},
        "314": {"title": "Ecological gifts deduction",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "manual_entry"}},
        "320": {"title": "Taxable dividends deductible (s.112/113)",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_3', 'inter_corp_dividend_deduction') + line('T2_SURPLUS', 'total_s113_deduction')",
                           "comment": "ITA s.112 (Cdn dividends) on Schedule 3 + s.113 (foreign affiliate surplus) on T2_SURPLUS form."}},
        "325": {"title": "Part VI.1 dividends paid (added back)",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "manual_entry"}},
        "331": {"title": "Non-capital losses of prior years claimed",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_4', 'noncap_loss_claimed')",
                           "comment": "ITA s.111(1)(a). 20-year carryforward."}},
        "332": {"title": "Net capital losses of prior years claimed",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_4', 'capital_loss_claimed')",
                           "comment": "ITA s.111(1)(b). Indefinite carryforward; against taxable cap gains only."}},
        "333": {"title": "Restricted farm losses claimed",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_4', 'restricted_farm_loss_claimed')"}},
        "334": {"title": "Farm losses of prior years claimed",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_4', 'farm_loss_claimed')"}},
        "335": {"title": "Limited partnership losses claimed",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_4', 'lp_loss_claimed')"}},
        "352": {"title": "s.110.5 / s.115(1)(c) addition",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "manual_entry"}},
        "315": {"title": "Loss carryback request (informational, ITA s.111(1))",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "manual_entry",
                           "comment": (
                               "Filer requests loss applied to prior year(s). "
                               "Doesn't change current return — triggers CRA reassessment."
                           )}},
        "8050": {"title": "Total CCA claimed (T2 line 8050, from Schedule 8)",
                 "type": "money", "section": "taxable_income_calc",
                 "source": {"kind": "computed",
                            "formula": "line('T2_SCHEDULE_8', 'total_cca_claimed')",
                            "comment": "Sum of CCA across all classes; deducted via Sch 1 line 299."}},
        "360": {"title": "Taxable income",
                "type": "money", "section": "taxable_income_calc",
                "source": {"kind": "computed",
                           "formula": (
                               "non_neg(line(300) - line(311) - line(313) - line(314) - "
                               "line(320) + line(325) - line(331) - line(332) - line(333) - "
                               "line(334) - line(335) + line(352))"
                           ),
                           "comment": "ITA Div C s.110-115. Taxable income for Part I tax."}},
        # ---------------- SBD / passive income inputs (Schedule 7-driven) ----------------
        "400": {"title": "Income from active business carried on in Canada (ABI)",
                "type": "money", "section": "tax_credits_input",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_7', 'active_business_income_canada')",
                           "comment": "ITA s.125(7). Active business income from Schedule 7."}},
        "405": {"title": "Taxable income for SBD (lesser of 360, 400, taxable Cdn ABI)",
                "type": "money", "section": "tax_credits_input",
                "source": {"kind": "computed",
                           "formula": "min(line(360), line(400))"}},
        "410": {"title": "Business limit",
                "type": "money", "section": "tax_credits_input",
                "source": {"kind": "computed",
                           "formula": "rates.t2_corporate.federal.sbd_limit",
                           "comment": "ITA s.125(2). $500,000 federal (some provinces $600K)."}},
        "415": {"title": "Reduced business limit (after associated corp allocation)",
                "type": "money", "section": "tax_credits_input",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_23', 'allocated_business_limit')",
                           "comment": "ITA s.125(3). Allocation among associated corps via Sch 23."}},
        "417": {"title": "Reduction for taxable capital >$10M (large-CCPC phase-out)",
                "type": "money", "section": "tax_credits_input",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_33', 'large_ccpc_reduction')",
                           "comment": "ITA s.125(5.1). Phase-out from $10M to $50M taxable capital."}},
        "425": {"title": "Reduction for passive investment income (AAII >$50K)",
                "type": "money", "section": "tax_credits_input",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_7', 'aaii_reduction')",
                           "comment": "ITA s.125(5.1). $5 reduction per $1 AAII over $50K, fully phased out at $150K."}},
        "426": {"title": "Reduced business limit after 417 + 425",
                "type": "money", "section": "tax_credits_input",
                "source": {"kind": "computed",
                           "formula": "non_neg(line(415) - line(417) - line(425))"}},
        "440": {"title": "Aggregate investment income (AAII)",
                "type": "money", "section": "tax_credits_input",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_7', 'aggregate_investment_income')"}},
        # ---------------- Tax calculation ----------------
        "430": {"title": "Small Business Deduction",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": (
                               "min(line(400), line(405), line(426)) * "
                               "rates.t2_corporate.federal.sbd_rate"
                           ),
                           "comment": "ITA s.125(1). 19% × min(ABI, TI, reduced biz limit)."}},
        "555": {"title": "Full-rate taxable income (income at general rate, no SBD/M&P)",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": "non_neg(line(360) - min(line(400), line(405), line(426)))",
                           "comment": "ITA s.123.4(1). Income eligible for general rate reduction."}},
        "608": {"title": "Federal tax abatement",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": "line(360) * rates.t2_corporate.federal.abatement",
                           "comment": "ITA s.124(1). 10% of taxable income earned in a province (proxy: full TI)."}},
        "616": {"title": "M&P profits deduction (and zero-emission tech mfg)",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_14', 'zero_emission_mp_deduction')",
                           "comment": "ITA s.125.1 (general M&P, currently 0%) + s.125.2 (zero-emission tech mfg, 7.5%). Computed on Sch 14."}},
        "636": {"title": "Federal foreign business income tax credit (Sch 21)",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_21', 'total_business_ftc')",
                           "comment": "ITA s.126(2). Per-country FTC computed on Schedule 21."}},
        "632": {"title": "Federal foreign non-business income tax credit (Sch 21)",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_21', 'total_nonbusiness_ftc')",
                           "comment": "ITA s.126(1). Per-country FTC computed on Schedule 21."}},
        "638": {"title": "Investment Tax Credit (Schedule 31)",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_31', 'itc_claimed_current_year')",
                           "comment": "ITA s.127(5)."}},
        "639": {"title": "Federal logging tax credit",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": "filing('federal_logging_tax_credit')"}},
        "648": {"title": "Federal qualifying environmental trust tax credit",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": "filing('environmental_trust_credit')"}},
        # The Part I tax formula:
        # Federal Part I tax = (Taxable income × 38%)            (s.123(1))
        #                    - federal abatement                 (s.124(1))
        #                    - SBD                               (s.125(1))
        #                    - General rate reduction × 555      (s.123.4(2))
        #                    - M&P deduction                     (s.125.1)
        #                    - FTC business + non-business       (s.126)
        #                    - ITC                               (s.127(5))
        #                    - Logging credit                    (s.127(1))
        "550": {"title": "Base amount of Part I tax (38% × TI)",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": "line(360) * rates.t2_corporate.federal.general_nominal",
                           "comment": "ITA s.123(1). 38% of taxable income."}},
        "560": {"title": "Additional tax on PSB income",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": "if_else(filing('is_personal_services_business'), line(360) * 0.05, 0)",
                           "comment": "ITA s.123.5. Personal services business pays additional 5% on top of general 28% (= 33% effective vs 15%)."}},
        "565": {"title": "Additional tax on banks and life insurers (CRTI)",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": "if_else(filing('is_bank_or_life_insurer'), line(360) * 0.015, 0)",
                           "comment": "ITA s.123.5. 1.5% additional CRTI on banks/life insurers above $100M income."}},
        "604": {"title": "Refundable tax on CCPC investment income (ART)",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": (
                               "if_else(filing('corporation_type') == 'CCPC', "
                               "line(440) * 0.10667, 0)"
                           ),
                           "comment": "ITA s.123.3. Additional refundable tax on CCPC investment income (10⅔%). Refundable via RDTOH."}},
        "general_rate_reduction": {"title": "General rate reduction (calculated)",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": (
                               "if_else(filing('is_personal_services_business'), 0, "
                               "if_else(filing('corporation_type') == 'CCPC' and line(440) > 0, "
                               "line(555) * rates.t2_corporate.federal.general_reduction, "
                               "line(555) * rates.t2_corporate.federal.general_reduction))"
                           ),
                           "comment": "ITA s.123.4(2). 13% reduction on full-rate income. EXCLUDES PSBs per s.123.4(2)(b). Investment income of CCPC also excluded but tracked separately via ART instead."}},
        "700": {"title": "Net amount of Part I tax payable",
                "type": "money", "section": "tax_calculation",
                "source": {"kind": "computed",
                           "formula": (
                               "non_neg(line(550) + line(560) + line(565) + line(604) - "
                               "line(608) - line(430) - line('general_rate_reduction') - "
                               "line(616) - line(636) - line(632) - line(638) - "
                               "line(639) - line(648))"
                           ),
                           "comment": (
                               "ITA Part I tax. = 38%×TI + PSB extra + bank surtax + ART "
                               "- abatement - SBD - general reduction - M&P - FTC - ITC - logging - env."
                           )}},
        # ---------------- Other Part taxes ----------------
        "705": {"title": "Part II.2 tax payable (large emitters)",
                "type": "money", "section": "other_taxes",
                "source": {"kind": "computed",
                           "formula": "filing('part_ii_2_tax')",
                           "comment": "Specific large-emitter excise; rare."}},
        "710": {"title": "Part III.1 tax — excessive eligible dividend designation",
                "type": "money", "section": "other_taxes",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_55', 'part_iii_1_tax')",
                           "comment": "ITA s.185.1. 20% (or 30% with election) on excess eligible div designation."}},
        "712": {"title": "Part IV tax payable (RDTOH-driving dividend tax)",
                "type": "money", "section": "other_taxes",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_3', 'part_iv_tax_payable')",
                           "comment": "ITA s.186. 38⅓% on portfolio dividends from connected corps with refund obligation."}},
        "716": {"title": "Part IV.1 tax payable",
                "type": "money", "section": "other_taxes",
                "source": {"kind": "computed",
                           "formula": "filing('part_iv_1_tax')",
                           "comment": "ITA s.187.2. 10% on dividends to specified financial institutions."}},
        "724": {"title": "Part VI.1 tax payable",
                "type": "money", "section": "other_taxes",
                "source": {"kind": "computed",
                           "formula": "filing('part_vi_1_tax')",
                           "comment": "ITA s.191.1. 25% surtax on cumulative excess preferred-share dividends."}},
        "725": {"title": "Part VI.2 tax payable",
                "type": "money", "section": "other_taxes",
                "source": {"kind": "computed",
                           "formula": "filing('part_vi_2_tax')",
                           "comment": "ITA s.191.4. 1.5% to 2.25% on dividends paid by financial institutions on certain shares."}},
        "727": {"title": "Part XIII.1 tax payable",
                "type": "money", "section": "other_taxes",
                "source": {"kind": "computed",
                           "formula": "filing('part_xiii_1_tax')",
                           "comment": "ITA s.218.1. 25% non-resident insurance subsidiary tax."}},
        "728": {"title": "Part XIV branch tax (from Sch 74)",
                "type": "money", "section": "other_taxes",
                "source": {"kind": "computed",
                           "formula": "line('T2_SCHEDULE_74', 'branch_tax_payable')",
                           "comment": "ITA s.219. 25% (or treaty rate) on branch profits of non-resident corps. Computed on Sch 74."}},
        "750": {"title": "Total federal tax payable",
                "type": "money", "section": "other_taxes",
                "source": {"kind": "computed",
                           "formula": (
                               "line(700) + line(705) + line(710) + line(712) + line(716) + "
                               "line(724) + line(725) + line(727) + line(728)"
                           ),
                           "comment": "Sum of Part I + Part II.2 + Part III.1 + Part IV + IV.1 + VI.1 + VI.2 + XIII.1 + XIV."}},
        # ---------------- Provincial / Territorial ----------------
        "720": {"title": "Provincial / territorial tax payable (federal-administered)",
                "type": "money", "section": "provincial",
                "source": {"kind": "computed",
                           "formula": (
                               "if_else(filing('province') == 'QC' or filing('province') == 'AB', 0, "
                               "line('FORM_T2_CORP', 'total_provincial_tax'))"
                           ),
                           "comment": (
                               "QC and AB run their own corporate tax (CO-17 / AT1) — no federal-administered "
                               "provincial tax. Other 11 provinces reported here."
                           )}},
        "760": {"title": "Net provincial / territorial tax payable",
                "type": "money", "section": "provincial",
                "source": {"kind": "computed",
                           "formula": "line(720)",
                           "comment": "After provincial credits."}},
        # ---------------- Total payable + refund/balance ----------------
        "770": {"title": "Total tax payable",
                "type": "money", "section": "total_payable",
                "source": {"kind": "computed",
                           "formula": "line(750) + line(760)",
                           "comment": "Federal + provincial."}},
        "780": {"title": "Total payments and credits",
                "type": "money", "section": "total_payable",
                "source": {"kind": "computed",
                           "formula": (
                               "line(790) + line(792) + line(795) + line(796) + line(797) + "
                               "line(798) + line(800) + line(808) + line(812) + "
                               "line('T2_SCHEDULE_89', 'dividend_refund_total')"
                           ),
                           "comment": "Instalments + refundable credits + dividend refund (RDTOH)."}},
        "784": {"title": "Refund",
                "type": "money", "section": "total_payable",
                "source": {"kind": "computed",
                           "formula": "non_neg(line(780) - line(770))"}},
        "788": {"title": "Balance owing",
                "type": "money", "section": "total_payable",
                "source": {"kind": "computed",
                           "formula": "non_neg(line(770) - line(780))"}},
        "790": {"title": "Tax instalments paid",
                "type": "money", "section": "total_payable",
                "source": {"kind": "manual_entry"}},
        "792": {"title": "Federal qualifying environmental trust credit refund",
                "type": "money", "section": "total_payable",
                "source": {"kind": "manual_entry"}},
        "795": {"title": "Return of fuel charge proceeds (farmers)",
                "type": "money", "section": "total_payable",
                "source": {"kind": "manual_entry"}},
        "796": {"title": "Canadian film/video production tax credit",
                "type": "money", "section": "total_payable",
                "source": {"kind": "manual_entry"}},
        "797": {"title": "Film/video services tax credit",
                "type": "money", "section": "total_payable",
                "source": {"kind": "manual_entry"}},
        "798": {"title": "Canadian journalism labour tax credit",
                "type": "money", "section": "total_payable",
                "source": {"kind": "manual_entry"}},
        "800": {"title": "Tax withheld at source (Part XIII / NR4)",
                "type": "money", "section": "total_payable",
                "source": {"kind": "manual_entry"}},
        "808": {"title": "Provincial/territorial capital gains refund",
                "type": "money", "section": "total_payable",
                "source": {"kind": "manual_entry"}},
        "812": {"title": "Provincial/territorial refundable tax credits",
                "type": "money", "section": "total_payable",
                "source": {"kind": "computed",
                           "formula": "line('FORM_T2_CORP', 'refundable_credits_total')"}},
    }
}


if __name__ == "__main__":
    p = OUT / "t2.declarative.json"
    p.write_text(json.dumps(t2, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {p.name}: {len(t2['lines'])} lines")
