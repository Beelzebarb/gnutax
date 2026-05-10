# `lib/` — Form source + build pipeline (dev-time only)

This directory holds the **source-of-truth declarative form definitions**
plus the **build scripts** that compile them into the runtime-loadable
`data/` directory at the project root.

Runtime code (`engine/`, `gnutax/`) does **not** read from `lib/` — only from
the compiled `data/` outputs. `lib/` is dev-time only: edit, rebuild, test.

## Layout

```
lib/
├── forms/                  ← personal form definitions (T1, schedules, slips, Form_428_*)
├── forms_corp/             ← corporate form definitions (T2, schedules, CO-17, AT1, ...)
├── forms_trust/            ← trust form definitions (T3 + schedules)
├── lookups/                ← provinces, slip types, helper data
├── law/                    ← legal-text excerpts used by the legal_basis pipeline
├── slips.json              ← T-slip box → T1 line mapping
├── triage_provincial.json  ← provincial benefit eligibility triage
├── legal_basis.json        ← federal ITA citations (per line, machine-readable)
├── legal_basis_provincial.json  ← provincial statute citations
│
├── _build_*.py             ← form builders (T1/T2/T3 + every schedule)
├── _generate_*.py          ← compile lib/forms* → data/<type>/{year}/
├── _wire_*.py              ← cross-form wiring (carryover, provincial benefits, legal basis)
├── _backfill_legal_basis*.py    ← hand-curated legal-authority backfill
├── _add_*.py               ← additive patches (slips, indexed amounts, RL slips, T2 corp rates)
├── _extend_*.py            ← extensions to declarative forms
├── _fetch_*.py             ← data fetchers (CPP/EI/indexation/provincial acts)
├── _parse_*.py             ← parsers for fetched data
│
├── _raw_*.json             ← curated source data (consumed by _build_rates*.py)
├── _parsed_*.json          ← parsed rate sources (CPP, EI, federal brackets)
├── _indexed_amounts.json   ← indexed-amount source (BPA, age, OAS, TFSA, etc.)
│
└── _archive/               ← one-off probes/audits/patches no longer in active use
```

## Standard build pipeline

After cloning, if you need to regenerate the `data/` tree:

```bash
# 1. Rebuild rate tables (only needed when CRA publishes new rates)
python lib/_build_rates_v2.py            # → data/rates/{year}.json

# 2. Compile personal/corp/trust forms into data/
python lib/_generate_dist.py             # → data/personal/{year}/*.json
python lib/_generate_corp_dist.py        # → data/corp/{year}/*.json
python lib/_generate_trust_dist.py       # → data/trust/{year}/*.json

# 3. Wire cross-form references
python lib/_wire_carryover_to_t1.py
python lib/_wire_provincial_benefits.py
python lib/_wire_legal_basis_into_dist.py

# 4. Backfill hand-curated legal authority on top of auto-suggested matches
python lib/_backfill_legal_basis.py
python lib/_backfill_legal_basis_pass2.py
```

The committed `data/` directory is the result of running this pipeline —
you only need to re-run if you've changed a declarative form, added a
citation, or are updating to a new tax year.

## Yearly maintenance (when CRA publishes a new tax year)

```bash
# 1. Fetch the new year's published data
python lib/_fetch_indexation.py        # CRA indexed amounts
python lib/_fetch_cpp_ei.py            # CPP/EI rates
python lib/_fetch_rates_json.py        # federal + provincial brackets
python lib/_fetch_provincial_acts.py   # provincial statute updates (rare)

# 2. Parse the raw data into the rate-builder inputs
python lib/_parse_indexation.py
# (CPP and EI parsers are inside the fetch scripts)

# 3. Compile rate tables for the new year
python lib/_build_rates_v2.py

# 4. Re-run the standard build pipeline above
```

## Adding a new form

1. Create a `_build_<form>.py` script that emits a declarative JSON to
   `lib/forms/`, `lib/forms_corp/`, or `lib/forms_trust/`.
2. The form JSON follows the schema in `engine/formula_spec.md` — every line
   has `title`, `type`, `section`, `source` (one of `slip_sum` / `manual_entry`
   / `info_only` / `rate_lookup` / `from_form` / `computed`), optional
   `eligibility` predicate, optional `legal_basis` citation.
3. Run `python lib/_generate_dist*.py` to recompile.
4. Add a test scenario in `tests/scenarios*/` that exercises the new form.
5. Run `python tests/run.py` (or `run_corp.py` / `run_trust.py`).

## `_archive/`

Holds scripts used during initial development that aren't part of the
ongoing pipeline: one-off audits, exploratory probes, patches that
addressed specific historical bugs. Kept around for reference; not
required to build or run GNUTax.
