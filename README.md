# GNUTax

**Free, open-source Canadian tax software — personal, corporate, and trust returns, every province and territory, every form CRA actually publishes.**

GNUTax is a desktop application that handles the full Canadian tax-filing
pipeline: data entry, computation, official-form auto-fill, and multi-year
carryforward. It is designed to be **all-inclusive** — no "use CRA's online
calculator" hand-offs, no premium tiers, no upselling. If a benefit, credit,
or deduction exists in the *Income Tax Act*, GNUTax computes it from your
inputs.

> **Status: alpha.** Engine + form coverage is broad and audited; the GUI
> wizard is functional but evolving. Not yet certified for NETFILE EFILE
> transmission — output is for printable / PDF-fillable filing.

---

## Table of contents

1. [What GNUTax does](#what-gnutax-does)
2. [Tax coverage in detail](#tax-coverage-in-detail)
3. [Architecture](#architecture)
4. [Repository layout](#repository-layout)
5. [Compute engine](#compute-engine)
6. [GUI wizard](#gui-wizard)
7. [MDI workspace](#mdi-workspace)
8. [Test suite](#test-suite)
9. [Building from source](#building-from-source)
10. [Running GNUTax](#running-gnutax)
11. [Data model & file formats](#data-model--file-formats)
12. [Roadmap & known gaps](#roadmap--known-gaps)
13. [License & legal](#license--legal)

---

## What GNUTax does

- **Three return types from one app**: T1 personal, T2 corporate, T3 trust.
- **All 13 jurisdictions**: every province and territory, federal abatement
  for Quebec residents, and the full TP-1 (QC personal) / CO-17 (QC
  corporate) / AT1 (Alberta corporate) sets.
- **9 tax years**: 2018 through 2026, each year a fully isolated rate set
  (federal indexation, provincial brackets, CPP/EI ceilings, BPA phase-outs).
- **175 form definitions** across personal (59), corporate (90), and trust
  (26) — each compiled to a queryable JSON declarative spec referenced by
  legal authority (ITA section, regulation, or provincial statute).
- **Penny-perfect computation** — every formula is hand-validated against
  CRA worksheets and published rate tables. Test suite asserts within $0.01
  for corporate/trust scenarios and ~$1.00 for personal (rounding-margin).
- **Multi-year carryforward** — opening balances from prior year's NOA flow
  in via `state_in`, closing balances flow out via `state_out`. Capital loss
  pools, RRSP unused room, GRIP/LRIP/RDTOH/CDA pools, AMT credit carryovers,
  donations carryforward, tuition transfer — all tracked.
- **CRA form download + auto-fill** — pulls the official CRA T1/T2/T3 PDFs
  on demand (uses `curl_cffi` with Chrome impersonation since canada.ca
  blocks generic CLI agents) and fills the fillable form fields directly.
- **Plain-English wizard for normal humans** + **Advanced mode** that flips
  every label to the official line-number form for accountants. Toggle
  switches per-document and persists.

---

## Tax coverage in detail

### Personal (T1) — 59 forms

#### Main return + core schedules

| Form | Purpose |
|------|---------|
| **T1** | Income Tax and Benefit Return |
| **T1-M** | Moving expenses deduction |
| **T1A** | Request for loss carryback |
| **Schedule 2** | Federal amounts transferred from spouse |
| **Schedule 3** | Capital gains and losses |
| **Schedule 5** | Amounts for spouse and eligible dependants |
| **Schedule 6** | Canada Workers Benefit (CWB) — auto-computed |
| **Schedule 7** | RRSP / PRPP / SPP contributions and deduction |
| **Schedule 8** | CPP / QPP contributions on employment + self-employment |
| **Schedule 9** | Donations and gifts (federal credit) |
| **Schedule 11** | Tuition, education, textbook, Canada Training Credit |
| **Schedule 12** | Multigenerational Home Renovation TC (2023+) |
| **Schedule 13** | EI premiums on self-employment |

#### Income statements (self-employment, rental, etc.)

`T2125` (business/professional), `T2042` (farming), `T2121` (fishing),
`T776` (rental), `T777` (employment expenses).

#### Tax-credit and adjustment forms

`T691` (AMT), `T1206` (TOSI), `T1223` (clergy), `T1229` (resource & depletion),
`T929` (disability supports), `T657` (lifetime capital gains exemption),
`T2038-IND` (investment tax credit), `T2209` (federal foreign tax credits),
`T1032` (pension income split), `T2222` (Northern residents), `T778`
(child care), `T1135` (foreign income > $100K), `T90` (Indian Act exempt
income), `RC381` (inter-provincial CPP/QPP), `GST370` (employee GST/HST
rebate), `T1_CARRYOVER` (multi-year state).

#### Slip ingestion (income at source)

`T4`, `T4A`, `T4A(OAS)`, `T4A(P)`, `T4E`, `T4RIF`, `T4RSP`, `T5`, `T5007`,
`T5008`, `T2202`, `RC62`. Box-level normalization (leading zeros stripped),
multi-slip aggregation, automatic line population (T4 box 14 → line 10100,
T4E box 14 → line 11900, T5007 box 11 → line 14500 + 25000 deduction, etc.).

#### Quebec TP-1 (federal-side, for QC residents)

Full TP-1 main return + Schedules A (dependants), C (childcare), D
(solidarity), E (AMT), F (health services fund), G (capital gains), K
(prescription insurance), M (tuition), P (work premium), and form
TP-1029.8.36.PI (pension split).

#### Provincial Form 428 — every jurisdiction

`Form_428_AB`, `_BC`, `_MB`, `_NB`, `_NL`, `_NS`, `_NT`, `_NU`, `_ON`,
`_PE`, `_QC`, `_SK`, `_YT` — provincial tax + non-refundable credits,
plus YT432 (Yukon First Nations tax).

#### Refundable provincial benefits (computed, not "go to CRA's calculator")

- **ON** — OEPTC (energy + property + LTC), NOEC, OSTC ($371/adult+dep),
  Senior Homeowners' Property Tax Grant, CARE child-care, LIFT, Health
  Premium, Fertility Treatment TC.
- **BC** — Sales Tax Credit, Renter's Tax Credit (≥6 mo), Climate Action
  rebate notes.
- **MB** — Renter's Affordability Credit, Education Property Tax Credit,
  Family Tax Benefit.
- **SK** — Active Families Benefit ($150/child).
- **NS** — Affordable Living Tax Credit.
- **NL** — Seniors' Benefit, Income Supplement, Physical Activity TC,
  Volunteer Firefighter Credit.
- **PE** — Senior Care at Home Credit, Volunteer Firefighter Credit.
- **YT** — Children's Fitness Credit, carbon rebate (auto-paid).
- **NT / NU** — Cost of Living Tax Credit.

### Corporate (T2) — 90 forms

#### Main return + jurisdictional dispatchers

`T2` main + provincial T2 corporate-tax forms for **every** province
(BC, ON, MB, SK, NB, NL, NS, PE, YT, NT, NU) plus provincial dispatcher,
**CO-17** (Quebec), **AT1** (Alberta).

#### T2 schedules supported

`Schedule 1` (net-income reconciliation), `2` (charitable donations
carryforward), `3` (dividends received deduction), `4` (continuity of
losses), `5` (provincial allocation), `6` (capital gains/losses), `7`
(aggregate investment income / passive income SBD grind), `8` (CCA — 11+
classes including 39/52/54/55), `9` (related/associated corps), `11`
(transactions with shareholders/officers/employees), `12` through `17`
(specialized), `19` (foreign affiliate/non-arm's-length), `21` (foreign
tax credits), `23`, `25`, `27`, `28`, `31` (investment tax credit), `32`
(SR&ED detailed expenditures), `33` (taxable capital), `35` (financial
institution capital), `38` (Part VI capital tax), `42` (unused Part I
TC), `43` (thin capitalization), `50` (shareholder info), `53` (GRIP),
`54` (LRIP), `55` (Part III.1 tax), `71` (non-CCPC investment income),
`73` (life insurance corps), `74` (foreign branch income), `88`
(internet business activities), `89` (RDTOH — eligible & non-eligible
pools post-2019), `91` (designated investments), `100` (GIFI balance
sheet), `125` (GIFI income statement), `130`, `141`.

#### Specialty corporate forms

`T2054` (capital dividend election under s.83(2)), `T2_COOP` (s.135
cooperative), `T2_INVESTMENT_CORP` (s.130 investment corp), `T2_SURPLUS`
(s.113 foreign affiliate surplus accounts).

#### Quebec CO-17 annexes

Annexe B (associated corps), C (Quebec CCA), E (QC allocation),
T (new-corp tax holiday), CO-771 (QC SBD), CO-1029.7 (QC R&D wage TC),
CO-1029.8.36.SM (QC SR&ED), CO-737.SI (foreign-researcher tax holiday).

#### Alberta AT1 schedules

AT1 Schedules 1 (AB SBD), 2 (AB allocation), 3 (AB CCA), 5 (royalty TC),
13 (AB foreign TC), 15 (AB donations), 17 (AB AII), 21 (Innovation
Employment Grant).

#### Provincial corporate tax-credit forms

Every jurisdiction has a `*_corp_credits` form: BC + BC film/digital
media, ON + ON film/digital media, QC film production, AB, MB, SK, NB,
NL, NS, PE, YT, NT, NU.

### Trust (T3) — 26 forms

`T3` main return + Schedules 1 (capital gains), 2 (reserves/trustee
transactions), 3 (eligible taxable capital gains), 5 (spousal trust
attribution), 7 (pension benefits to beneficiaries), 8 (CCA), 9
(allocations/designations to beneficiaries), 10 (Part XII.2 tax), 11
(federal tax calc), 12 (AMT), `T3_DEEMED_DISP` (21-year deemed disposition
under s.104(4)).

Provincial trust forms for all 13 jurisdictions plus a dispatcher.

### Advanced features wired across the corpus

- **Income pools**: GRIP, LRIP, eRDTOH, nRDTOH, CDA tracking with
  multi-year carryover.
- **Capital cost allowance**: 30+ classes including the post-2018 AII
  enhancements (classes 39/52/54/55), recapture, terminal loss.
- **SR&ED**: wage tracking, expenditure pool, ITC computation, refundable
  vs. non-refundable distinction by corporation type.
- **Provincial allocation (Reg 402)**: PE-based, PE+payroll for
  multi-province corps.
- **M&P deduction (Reg 5202)**: M&P profits formula, federal abatement
  interaction.
- **Foreign affiliate surplus**: exempt / taxable / hybrid surplus pools
  per s.113.
- **Tax on split income (TOSI)**: T1206, kiddie tax flow through to T1.
- **Alternative minimum tax**: T691 personal, Schedule 12 trust.
- **Lifetime capital gains exemption**: T657 with cumulative tracking.
- **Dividend tax credit**: eligible vs. non-eligible at federal rates +
  every provincial DTC.
- **Foreign tax credit**: country-by-country with non-business / business
  income split (T2209, Schedule 21 corporate).

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                       gnutax/  (PySide6 GUI)                     │
│                                                                   │
│   splash → launcher → wizard → MainWindow (MDI workspace)        │
│              │           │              │                         │
│              ▼           ▼              ▼                         │
│         ReturnDoc (live document with Qt signals)                │
│              │                                                    │
└──────────────┼────────────────────────────────────────────────────┘
               │ doc.line(form, line) / doc.set_manual / set_filing
               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    engine/  (compute kernel)                     │
│                                                                   │
│   Engine(year, return_type, data_dir) → loads data/<type>/{year}/*.json   │
│        │                                                          │
│        ▼                                                          │
│   compute(scenario) → ComputedReturn                             │
│        │                                                          │
│        └─ lazy line evaluation, formula DSL, manual overrides    │
└──────────────┬───────────────────────────────────────────────────┘
               │ reads
               ▼
┌─────────────────────────────────────────────────────────────────┐
│   data/personal/{year}/  ← compiled personal forms              │
│   data/corp/{year}/      ← compiled corporate forms             │
│   data/trust/{year}/     ← compiled trust forms                 │
│   data/rates/{year}.json ← federal + provincial rate tables     │
│   lib/forms*/            ← declarative source (form definitions + DSL) │
└─────────────────────────────────────────────────────────────────┘
```

The split is deliberate:

- **Engine** has zero Qt dependencies — it can run headless from a script
  or in a server context.
- **GUI** has zero tax-logic — it only reads `doc.line()` and writes
  `doc.set_manual()` / `doc.set_filing()`.
- **Forms** are pure data — every formula, every reference, every legal
  citation lives in JSON, not Python. Adding a new credit means writing
  one declarative entry, not modifying the engine.

---

## Repository layout

```
GNUTax/
├── README.md                  ← you are here
├── build.py                   ← PyInstaller / Nuitka build driver
├── gnutax_main.py             ← entry-point shim (auto-generated by build.py)
│
├── engine/                    ← compute kernel (no Qt)
│   ├── compute.py             ← Engine, Scenario, ComputedReturn
│   ├── formula.py             ← DSL parser/evaluator (line/filing/state/...)
│   ├── scenario.py
│   ├── result.py
│   └── loader.py
│
├── lib/                       ← form source + build pipeline (dev-time only)
│   ├── forms/                 ← personal forms (T1, schedules, slips, Form_428_*)
│   ├── forms_corp/            ← corporate forms (T2, CO-17, AT1, schedules)
│   ├── forms_trust/           ← trust forms (T3, schedules)
│   ├── slips.json             ← T-slip box → T1 line map
│   ├── legal_basis.json       ← ITA section per line
│   ├── legal_basis_provincial.json
│   ├── lookups/               ← provinces, slip types, etc.
│   ├── _build_*.py            ← form-generation scripts
│   ├── _wire_*.py             ← cross-form wiring (carryover, provincial, legal basis)
│   ├── _fetch_*.py            ← CRA / StatCan data ingestion
│   └── _generate_*.py         ← compile lib/forms* → data/<type>/{year}/
│
├── data/                      ← compiled runtime data (engine reads these)
│   ├── rates/                 ← {2013..2026}.json — shared rate tables
│   ├── personal/              ← T1 + schedules + Form 428 per province
│   ├── corp/                  ← T2 + schedules + provincial T2 + CO-17 + AT1
│   └── trust/                 ← T3 + schedules + provincial T3
│
├── gnutax/                    ← PySide6 GUI
│   ├── app.py                 ← bootstrap: splash → launcher → wizard → MDI
│   ├── splash.py              ← SplashScreen + LauncherDialog
│   ├── wizard.py              ← _BaseWizard + Personal/Corporate/Trust subclasses
│   ├── wizard_pages/          ← 18 personal wizard pages
│   ├── wizard_pages_corp/     ← 5 corporate wizard pages
│   ├── wizard_pages_trust/    ← 5 trust wizard pages
│   ├── mainwindow.py          ← MDI workspace + menus + file I/O
│   ├── snapping_mdi.py        ← edge-snapping subwindows + custom resize
│   ├── theme.py               ← dark/light/system palette manager
│   ├── cra_browser.py         ← embedded CRA form download browser
│   ├── core/                  ← ReturnDoc, ReturnState, paths, form_loader
│   ├── widgets/               ← TaxLineEdit, QnaField, BenefitsPanel, ...
│   ├── forms/                 ← FormPanel + concrete panels (FilingInfo, Summary, Slips)
│   └── resources/             ← QSS themes
│
├── tests/
│   ├── run.py                 ← personal scenario runner (94 cases)
│   ├── run_corp.py            ← corporate runner (9 cases)
│   ├── run_trust.py           ← trust runner (4 cases)
│   ├── scenarios/             ← personal .json scenarios
│   ├── scenarios_corp/        ← corporate scenarios
│   ├── scenarios_trust/       ← trust scenarios
│   ├── audit_*.py             ← independent hand-calc / adversarial audit passes
│   ├── audit_corp_*.py        ← 8 corporate audit suites
│   └── audit_trust_*.py       ← 5 trust audit suites
│
└── docs/
    ├── forms/                 ← extracted CRA form HTML/PDF
    ├── extracted/             ← per-line CRA metadata corpus (lines/, slips/)
    ├── guides/                ← user + implementation guides
    ├── law/                   ← ITA + provincial statute references
    └── provincial/            ← provincial form guides
```

---

## Compute engine

### Engine class

```python
from engine.compute import Engine

eng = Engine(year=2025)                       # personal: data/personal/2025/
eng = Engine(year=2025, return_type="corp")    # corporate: data/corp/2025/
eng = Engine(year=2025, return_type="trust")   # trust:     data/trust/2025/
result = eng.compute(scenario)                # → ComputedReturn

result.line("T1", "23600")                    # → net income
result.slip_sum("T4", "14")                   # → total employment income across all T4s
result.indexed("basic_personal_amount")       # → 2025 BPA from rate table
result.state_out()                            # → carryover dict for next year's state_in
```

`Scenario` carries:
- `year`, `province` (e.g. `"ON"`)
- `slips: list[dict]` — one per T4/T5/T4A/etc with `{type, box: value}` map
- `manual: dict[form, dict[line, value]]` — user overrides
- `filing: dict` — flags (`marital_status`, `age`, `has_dtc_certificate`, ...)
- `state_in: dict` — opening balances from prior year

### Formula DSL

Every computed line has a `formula` string, parsed and evaluated via
Python's AST with a strict whitelist:

| Function / construct | Purpose |
|---|---|
| `line(N)` / `line(form, N)` | resolve a line value (form context aware) |
| `slip_sum(type, box)` | sum a box across all slips of `type` |
| `filing(key, default=0)` | read user-input flag |
| `state(key, default=0)` | read prior-year carryover |
| `indexed(alias)` | resolve indexed amount alias from rate table |
| `sum_section(name)` | sum every line tagged with `section: name` |
| `sum_lines([N1, N2, ...])` | sum specific lines on the current form |
| `sum_form_lines(form, [...])` | sum specific lines on another form |
| `apply_brackets(income, brackets)` | progressive tax calculation |
| `phase_out(amount, income, threshold, rate)` | linear phase-out |
| `non_neg(x)` | `max(x, 0)` |
| `if_else(cond, then, else)` | conditional |
| `min`, `max`, `abs`, `round` | arithmetic |
| `+ - * / // % **` | arithmetic operators |
| `< <= > >= == !=` | comparisons |
| `and or not` | boolean |
| `rates.federal.tax_brackets` | direct attribute access on rate table |

Eligibility predicates (`age_at_least`, `marital_status_in`, `province_in`,
`all_of`, `any_of`, `not`) gate non-zero evaluation per line.

### Multi-year carryforward

Lines marked with `state_out_key` write into `result.state_out()`. Lines
that read prior-year balances call `state("rrsp_unused_room")`,
`state("net_capital_loss_pool")`, etc. The `T1_CARRYOVER` form holds
year-end balances; load it as `state_in` for the next year's scenario.
Carryforward keys cover RRSP unused room, net capital loss / non-capital
loss pools, AMT credit, donations carryforward, tuition transfer,
GRIP/LRIP/RDTOH/CDA pools, and ~20 others.

### Manual overrides

`scenario.manual["T1"]["31200"] = 1234.56` forces line 31200 on T1 to
that value, bypassing the formula. Used sparingly — preferred path is
to fix the formula and let the engine compute. Audit tooling
(`tests/audit_no_overrides.py`, `audit_strip_and_compare.py`) detects
unnecessary overrides.

---

## GUI wizard

The wizard is a guided entry flow for new returns. Three variants
(`GNUTaxWizardPersonal` / `Corporate` / `Trust`) share a common base
that provides:

- **Simple / Advanced mode toggle** in the nav row. Simple mode shows
  plain-English questions (*"Did you contribute to an RRSP this year?"*);
  Advanced mode flips every label to the line-numbered form (*"RRSP
  deduction — line 20800"*).
- **Progress indicator**: "Step X of Y" updates per-page.
- **Auto-sizing** to the largest page on first show, with scroll-wrapped
  pages so nothing gets cramped.

### Personal wizard — 18 steps

1. **Welcome** — year + province
2. **Personal information** — name, SIN, DOB, marital, dependants, full address
3. **Prior-year balances** (carryover from last NOA)
4. **Employment slips (T4)** — multi-slip add/edit
5. **Other income slips** — T4A, T4E, T5, T5007, T4RIF, T4RSP, etc.
6. **Retirement savings** — RRSP, PRPP
7. **Work-related deductions** — union dues, T2200, clergy
8. **Care, moving & other deductions** — child care, moving, carrying charges, BIL, other
9. **Education credits** — tuition, student loan interest
10. **Medical & donations**
11. **Home & life events** — first-time buyer, accessibility, adoption, digital news
12. **Pension, disability transfer & refundable** — pension amount, DTC transfer, CTC, teacher supplies
13. **Other forms** — schedules to attach
14. **Provincial benefits** — auto-computed OEPTC / NOEC / OSTC / etc.
15. **Review** — summary of every line
16. **Forms** — download official CRA PDFs from canada.ca
17. **Auto-fill** — fill the PDF fillable fields
18. **Done**

### Corporate wizard

5 pages (welcome → identification → financials → review → done) — minimal
by design; corporate users primarily work in the MDI workspace where every
schedule is its own panel.

### Trust wizard

5 pages — same structure as corporate. Trust type (testamentary /
inter-vivos / spousal / QDT / other) selected on the welcome page drives
form availability downstream.

---

## MDI workspace

After the wizard finishes (or when opening a saved return), `MainWindow`
opens a multi-document interface where each form is a draggable,
resizable subwindow.

- **Snapping subwindows** (`SnappingMdiSubWindow`): drag a window near
  the viewport edge or another window's edge and it snaps within 8 px
  with hysteresis (must move 18 px to break free). Hold `Alt` to disable
  snapping for a drag.
- **Frameless custom title bars** matching the dark theme.
- **Edge-drag resize** on all four edges and corners — works through
  every panel descendant via a recursive event filter.
- **File menu**: New / Open / Save / Save As — `.gnutax` JSON files in
  `%APPDATA%/GNUTax/returns/` by default.
- **Theme menu**: Light / Dark / System (follows OS dark-mode setting).
- **Forms menu**: download required CRA PDFs, auto-fill, open in viewer.

Built-in panels include `FilingInfoPanel`, `SummaryPanel` (income →
deductions → tax → refund/owing), `SlipsPanel` (T4/T5/T4A list),
`BenefitsPanel` (province-aware refundable benefits with live computed
amounts), `NoaCalibratePanel` (reconcile against a CRA Notice of
Assessment), and a generic `FormPanel` that renders any form's lines.

---

## Test suite

The tests are not pytest — they are scenario runners that load a JSON
input, run the engine, and assert computed lines match expected values
within a tolerance.

```bash
python tests/run.py              # 94 personal scenarios — penny-perfect
python tests/run_corp.py         # 9 corporate scenarios
python tests/run_trust.py        # 4 trust scenarios
```

### Personal scenarios (94)

Coverage spans: T4 employee single-source, multi-employer T4 aggregation,
self-employed (T2125), senior with OAS+CPP, RRSP deduction, T5 dividend
income (eligible + non-eligible), eligible-dependant claims, BPA phase-out
at high income, full federal+ON pipeline with refund/balance, single-source
slips for every income type (T4E only, T4RSP only, T4RIF only, T5007 only,
T5 only, T4A only, T4A(P) only, T4A(OAS) only), Schedule 6 CWB, T778 child
care, T2222 Northern, refund-driven scenarios, mid-year province moves,
ON LIFT, ON Trillium, BC Renter's Credit, MB Education Property Tax,
SK Active Families, NS Affordable Living, PE Senior Care, Schedule 2
spousal transfer, multi-year carryover, Quebec TP-1, polish enforcement
(CPP/EI ceilings, donation cap, mutex rules, FTC), and a calibrated
penny-perfect verification against a real 2024 NOA.

### Audit passes

Beyond the scenario runner, **22 standalone audit scripts** check
specific bug classes:

**Personal** —
`audit_adversarial.py` (edge-input fuzzing),
`audit_paranoia.py` (CRA canonical values, indexation, rounding),
`audit_deep.py` (12 hand-calculated end-to-end scenarios),
`audit_hand_calc.py` (12 independent hand calculations vs engine),
`audit_section_integrity.py` (double-counting detector),
`audit_no_overrides.py` (engine auto-computation without manual help),
`audit_strip_and_compare.py` (strip suspect overrides → MATCH = redundant,
DIFFER = real bug).

**Corporate** —
`audit_corp_handcalc.py`, `audit_corp_deep.py`,
`audit_corp_pass{2..7}.py` (multi-province PE allocation, dividend
refund, donation carryforward, CCA chains, loss carryback, FTC, ITC,
SR&ED, GRIP/LRIP/RDTOH/CDA, M&P, foreign affiliate, FAPI),
`audit_corp_adversarial.py`.

**Trust** —
`audit_trust_handcalc.py`, `audit_trust_pass{2..5}.py` (multi-year, AMT,
Sch 1 capital gains, Sch 9 allocations, deemed disposition, spousal
attribution).

---

## Building from source

GNUTax ships as a single binary via PyInstaller or Nuitka.

```bash
# Compile data/ from source if not already present
python lib/_build_rates_v2.py             # data/rates/{year}.json
python lib/_generate_dist.py              # data/personal/{year}/*.json
python lib/_generate_corp_dist.py         # data/corp/{year}/*.json
python lib/_generate_trust_dist.py        # data/trust/{year}/*.json
python lib/_wire_legal_basis_into_dist.py
python lib/_backfill_legal_basis.py
python lib/_backfill_legal_basis_pass2.py

# Build the binary
python build.py pyinstaller            # default: PyInstaller --onefile --windowed
python build.py pyinstaller --debug    # console attached
python build.py nuitka                 # Nuitka onefile (smaller, faster)
python build.py nuitka-standalone      # Nuitka folder build (fastest startup)
python build.py clean                  # remove build artifacts
```

Output: `dist-bin/GNUTax.exe` (Windows) / `dist-bin/GNUTax` (Linux/macOS).

The build bundles:
- `data/` — compiled forms + rate tables for every supported year
- `gnutax/resources/` — QSS themes

### Dependencies

GNUTax depends on:

- **PySide6** ≥ 6.5 (GUI framework)
- **curl_cffi** (HTTP client with Chrome TLS impersonation — canada.ca
  blocks generic CLI agents)
- **pypdf** (PDF reading + form field manipulation)
- Python 3.11+

There is no `requirements.txt` yet — install via:

```bash
pip install PySide6 curl_cffi pypdf
```

---

## Running GNUTax

### From source

```bash
python -m gnutax
```

This runs `gnutax/__main__.py` which calls `gnutax.app.run()`.

### Bundled binary

Just double-click `GNUTax.exe` (or run from terminal). On first launch:

1. **Splash screen** — pick Personal / Corporate / Trust.
2. **Launcher** — Open existing `.gnutax` file or Start new.
3. If new → **Wizard** for the chosen return type.
4. After wizard → **MDI workspace** with the prepared return loaded.

Returns save to `%APPDATA%\GNUTax\returns\` (Windows) /
`~/.config/GNUTax/returns/` (Linux/macOS) by default, but can be saved
anywhere via File → Save As.

---

## Data model & file formats

### `.gnutax` save file

Plain JSON with the full `ReturnState`:

```json
{
  "year": 2025,
  "province": "ON",
  "filing": {"first_name": "...", "marital_status": "single", "age": 35, ...},
  "slips": [{"type": "T4", "14": 41979.16, "16": 1234.56, ...}, ...],
  "manual": {"T1": {"20800": 5000}},
  "state_in": {"rrsp_unused_room": 12500, "net_capital_loss_pool": 3000, ...},
  "ui": {"wizard_mode": "simple"}
}
```

Same format as `tests/scenarios/*.json` — scenario tests *are* saved
returns with an additional `expected` block.

### Compiled form JSON (`data/personal/{year}/T1.json`)

```json
{
  "form_code": "T1",
  "title": "Income Tax and Benefit Return",
  "year": 2025,
  "lines": {
    "10100": {
      "title": "Employment income",
      "type": "money",
      "section": "income",
      "step": 2,
      "source": {"kind": "slip_sum", "slip": "T4", "box": "14"},
      "description": "...",
      "legal_basis": "ITA s.5"
    },
    "23600": {
      "title": "Net income",
      "type": "money",
      "section": "income",
      "source": {
        "kind": "computed",
        "formula": "non_neg(line(15000) - line(23200) - line(20700) - ...)"
      }
    },
    ...
  },
  "rates_snapshot": { ... }
}
```

Source kinds: `slip_sum`, `manual_entry`, `info_only`, `rate_lookup`,
`from_form`, `computed`, `scaffold`.

---

## Roadmap & known gaps

- **NETFILE / EFILE certification** — output is currently print/PDF only.
  Certification with CRA requires a multi-month formal review.
- **AT3 / AT4** Alberta corporate amendments — not yet wired.
- **T5013 partnership** — partnership returns not implemented.
- **NR4 / NR6** — non-resident slips and rental election forms.
- **SR&ED Schedule 32 expanded fields** — basic flow works; the very
  long-form expenditure detail line set (~80 lines) is partial.
- **Linux/macOS testing** — code is portable but day-to-day testing has
  been on Windows; Mac/Linux smoke testing pending.
- **Quebec corporate** (CO-17) — schedules covered, but the QC-specific
  line-by-line audit pass (analogous to `audit_corp_pass2..7.py`) is
  smaller. More scenarios welcome.
- **Provincial benefit thresholds** — a handful of 2024-vintage rate
  constants (OEPTC threshold, BPA phase-out start) need updating to the
  2025 CRA-published figures.

See [`docs/`](docs/) for design notes and the per-line CRA corpus.

---

## License & legal

GNUTax is **free software** — no purchase, no subscription, no premium
tier. License: see `LICENSE` (forthcoming — intended GPL-3.0).

**This software is not affiliated with the Canada Revenue Agency, Revenu
Québec, or any provincial tax authority.** Form layouts, line numbers,
and rate tables are public information transcribed from CRA / RQ
publications. Every computed line carries a `legal_basis` reference to
the *Income Tax Act* section, regulation, or provincial statute that
authorizes it; see `lib/legal_basis.json` and
`lib/legal_basis_provincial.json`.

**No warranty.** GNUTax is alpha software. Verify results against the
official CRA worksheets before filing. The author and contributors
disclaim liability for any tax outcome arising from use of this
software.

---

*Built in Canada, for Canadians, in protest of $80 tax software.* 🍁
