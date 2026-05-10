"""GNUTax compute engine.

Loads the dist files for a given tax year, accepts a scenario (slips +
manual inputs), and computes every line lazily-recursively.

Usage:
    from engine import Engine
    eng = Engine(year=2025)
    result = eng.compute(scenario)
    print(result.line("T1", 48400))   # refund
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from .formula import (
    FormulaError, evaluate,
    apply_brackets, non_neg, phase_out, if_else,
)
from .trace import TraceNode

ROOT = Path(__file__).resolve().parent.parent
# All compiled data lives under data/ — rates + per-return-type form sets.
# The Engine accepts a `data_dir` (the parent of rates/, personal/, corp/, trust/)
# and a `return_type` to select which form-set to load.
DATA = ROOT / "data"


# ---------- namespace wrapper for rates -----------

class _AttrDict(dict):
    """Dict that also allows attribute access (rates.federal.tax_brackets)."""
    def __getattr__(self, key):
        if key in self:
            v = self[key]
            if isinstance(v, dict) and not isinstance(v, _AttrDict):
                v = _AttrDict(v)
                self[key] = v
            return v
        raise AttributeError(key)


# ---------- scenario types ----------

@dataclass
class Slip:
    type: str
    boxes: dict[str, float] = field(default_factory=dict)
    codes: dict[str, float] = field(default_factory=dict)


@dataclass
class Scenario:
    year: int
    province: str = "ON"
    slips: list[Slip] = field(default_factory=list)
    manual: dict[str, dict[str, Any]] = field(default_factory=dict)
    filing: dict[str, Any] = field(default_factory=dict)
    # Multi-year carryover state. `state_in` is opening balances from prior
    # year's NOA / saved state; `state_out` is filled by the engine after
    # compute. The GUI/user feeds state_in.year+1 = state_out.year.
    state_in: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> "Scenario":
        slips = []
        for s in d.get("slips", []):
            slips.append(Slip(
                type=s["type"],
                boxes={str(k): v for k, v in s.get("boxes", {}).items()},
                codes={str(k): v for k, v in s.get("codes", {}).items()},
            ))
        # Normalize manual-override keys: form names go upper-case, line numbers go str.
        # Lets users write "Schedule_3" or "FORM_428_ON" interchangeably.
        manual = {}
        for form_key, lines in (d.get("manual") or {}).items():
            normalized = {str(k): v for k, v in (lines or {}).items()}
            manual[form_key.upper()] = normalized
        return cls(
            year=d.get("year", 2025),
            province=d.get("province", "ON"),
            slips=slips,
            manual=manual,
            filing=d.get("filing", {}),
            state_in=d.get("state_in", {}) or {},
        )


# ---------- engine ----------

class Engine:
    def __init__(self, year: int = 2025,
                 return_type: str = "personal",
                 data_dir: Path | None = None,
                 # Backwards-compat: callers that still pass dist_dir
                 dist_dir: Path | None = None):
        """Build an engine for one (year, return_type).

        Args:
            year:        Tax year (e.g. 2025).
            return_type: One of "personal", "corp", "trust" — selects which
                         form set under data_dir/<return_type>/{year}/ to load.
            data_dir:    Override the location of compiled data (defaults to
                         project ROOT/data/). Useful for tests + bundled binaries.
            dist_dir:    DEPRECATED. If passed, it's interpreted as a direct
                         path to a forms directory (the old style: data/personal,
                         data/corp, data/trust, or anything compatible). Used by
                         older test runners; new code should use data_dir +
                         return_type.
        """
        self.year = year
        self.return_type = return_type
        self.data_dir = data_dir if data_dir is not None else DATA

        # Resolve forms_dir from one of the three input styles
        if dist_dir is not None:
            # Legacy: caller pointed us straight at a forms folder
            self.forms_dir = dist_dir
        else:
            self.forms_dir = self.data_dir / return_type

        # Backwards-compat alias — older code reads engine.dist_dir
        self.dist_dir = self.forms_dir

        self.forms = self._load_forms()
        self.rates = self._load_rates()
        # Each line resolution consumes ~9 Python frames (compute_line →
        # evaluate_line → eval_formula → AST visit → visit_BinOp → visit_Call
        # → _line closure → recursion). Default 1000-frame limit caps real
        # form chains at ~100 deep. Bump to 10000 to give headroom on any
        # plausible form chain depth.
        import sys as _sys
        if _sys.getrecursionlimit() < 10000:
            _sys.setrecursionlimit(10000)

    def _load_forms(self) -> dict:
        out = {}
        year_dir = self.forms_dir / str(self.year)
        if not year_dir.exists():
            raise FileNotFoundError(
                f"No compiled forms for year {self.year} at {year_dir}"
            )
        for f in year_dir.glob("*.json"):
            d = json.loads(f.read_text(encoding="utf-8"))
            code = d.get("form_code", f.stem.upper())
            out[code] = d
        return out

    def _load_rates(self) -> _AttrDict:
        # Rates live under data/rates/{year}.json — shared across all
        # return types. Fall back to the form's embedded rates_snapshot
        # if the rates file is missing.
        rates_path = self.data_dir / "rates" / f"{self.year}.json"
        if rates_path.exists():
            return _AttrDict(json.loads(rates_path.read_text(encoding="utf-8")))
        any_form = next(iter(self.forms.values()), None)
        if any_form and "rates_snapshot" in any_form:
            return _AttrDict(any_form["rates_snapshot"])
        return _AttrDict()

    # --------------- public API ---------------

    def compute(self, scenario_input) -> "ComputedReturn":
        scenario = (scenario_input if isinstance(scenario_input, Scenario)
                    else Scenario.from_dict(scenario_input))
        return ComputedReturn(self, scenario)


# ---------- computed-return state ----------

class ComputedReturn:
    """Holds engine state during a compute pass; resolves lines lazily."""

    def __init__(self, engine: Engine, scenario: Scenario):
        self.engine = engine
        self.scenario = scenario
        self.values: dict[tuple[str, str], Any] = {}     # (form, line) -> value
        self.warnings: list[str] = []
        self._stack: list[tuple[str, str]] = []          # cycle detection

    def state_out(self) -> dict[str, Any]:
        """Closing balances for next year. Walks every form for lines whose
        declarative info has `state_out_key`, computes them, returns flat dict.
        """
        out: dict[str, Any] = {}
        for form_code, form in self.engine.forms.items():
            for line_num, info in (form.get("lines") or {}).items():
                key = info.get("state_out_key")
                if not key:
                    src = info.get("source") or {}
                    key = src.get("state_out_key")
                if not key:
                    continue
                try:
                    out[key] = self._compute_line(form_code, str(line_num))
                except Exception:
                    out[key] = 0
        return out

    # --------- public lookups ---------

    def line(self, form_or_line, line_num=None):
        """Look up a line value. Two forms:
            line(N)        -> current form (resolved by formula context)
            line(form, N)  -> explicit form
        """
        if line_num is None:
            # caller passed only the line number; engine context decides form
            form = self._current_form_for_call
            n = form_or_line
        else:
            form = form_or_line
            n = line_num
        return self._compute_line(str(form), str(n))

    def slip_sum(self, slip_type, box):
        """Sum a box across all slips of the given type in the scenario.

        Box-code matching is leading-zero-tolerant: if asked for '16' on a T4A
        slip whose user-entered key is '016' (per CRA's 3-digit T4A box codes),
        we strip leading zeros from BOTH sides before comparing. This handles
        the T4A / T4 / T5 mismatch where some forms use 2-digit and some use
        3-digit box codes for the same conceptual position.
        """
        total = 0.0
        box_str = str(box)
        # Build a normalized lookup key (no leading zeros) for fallback matching
        normalized_target = box_str.lstrip("0") or "0"
        for slip in self.scenario.slips:
            if slip.type.upper() != str(slip_type).upper():
                continue
            # Exact match first
            v = slip.boxes.get(box_str)
            if v is None:
                v = slip.codes.get(box_str)
            # Fall back to leading-zero-tolerant match
            if v is None:
                for k, val in {**slip.boxes, **slip.codes}.items():
                    if str(k).lstrip("0") == normalized_target or k == box_str:
                        v = val
                        break
            if v is not None:
                total += float(v)
        return total

    # Curated alias filters: alias -> ordered list of substring filters.
    # First match wins (most specific PRIMARY value listed first).
    # Mirrors the dist generator's fuzzy_lookup_indexed for engine-time resolution.
    _INDEXED_ALIASES = {
        "basic_personal_amount":      ["basic_personal_amount_maximum_for_individuals", "basic_personal_amount"],
        "basic_personal_amount_min":  ["basic_personal_amount_for_individuals_whose_net_income_for_the_year_is_greater_than_or_equal"],
        "basic_personal_amount_enhancement": ["maximum_enhanced_amount_of_the_basic_personal_amount"],
        "age_amount":                 ["__age_amount"],
        "age_amount_threshold":       ["net_income_threshold_for_age_amount"],
        "spouse_amount":              ["spouse_or_common_law_partner_amount_maximum_for_individuals_whose_net_income_for_the_year_is_less_than_or_equal"],
        "spouse_amount_min":          ["spouse_or_common_law_partner_amount_maximum_for_individuals_whose_net_income_for_the_year_is_greater_than"],
        "eligible_dependant_amount":  ["amount_for_an_eligible_dependant_maximum_for_individuals_whose_net_income_for_the_year_is_less_than_or_equal"],
        "disability_amount":          ["__disability_amount"],
        "canada_employment_amount":   ["canada_employment_amount_maximum", "canada_employment_amount"],
        "canada_caregiver_amount":    ["canada_caregiver_amount_for_other_infirm_dependants", "canada_caregiver_amount_for_children_under_age_18"],
        "tfsa_annual_limit":          ["annual_tfsa_dollar_limit"],
        "oas_repayment_threshold":    ["old_age_security_repayment_threshold"],
        "pension_income_max":         ["pension_income_amount"],  # placeholder
    }

    def indexed(self, alias: str):
        """Resolve a short alias against rates.federal.indexed_amounts using the curated filter map."""
        rates = self.engine.rates
        federal = rates.get("federal", {}) if isinstance(rates, dict) else {}
        ind = federal.get("indexed_amounts", {}) if isinstance(federal, dict) else {}
        if not ind:
            return 0
        # try direct exact key first (provincial style)
        if alias in ind:
            v = ind[alias]
            if isinstance(v, dict):
                return v.get("value_money") or v.get("value_pct") or 0
            return v
        # try the curated filter map
        filters = self._INDEXED_ALIASES.get(alias, [alias])
        for f in filters:
            for k, v in ind.items():
                ok = (k.endswith(f[2:])) if f.startswith("__") else (f in k)
                if ok:
                    if isinstance(v, dict):
                        return v.get("value_money") or v.get("value_pct") or 0
                    return v
        return 0

    # --------- core resolver ---------

    _current_form_for_call: str = "T1"

    def _compute_line(self, form: str, line_num: str) -> float:
        # Case-insensitive form-name resolution so formulas can reference
        # other forms with mixed case (e.g. line('Schedule_7_T2', 400)).
        if form not in self.engine.forms and form.upper() in self.engine.forms:
            form = form.upper()
        key = (form, line_num)
        if key in self.values:
            return self.values[key]
        if key in self._stack:
            self.warnings.append(f"cycle: {' -> '.join(f'{f}.{n}' for f, n in self._stack)} -> {form}.{line_num}")
            return 0
        if form not in self.engine.forms:
            self.warnings.append(f"unknown form: {form}")
            return 0
        line_def = self.engine.forms[form].get("lines", {}).get(line_num)
        if not line_def:
            self.warnings.append(f"unknown line: {form}.{line_num}")
            return 0

        self._stack.append(key)
        prev_form = self._current_form_for_call
        self._current_form_for_call = form
        try:
            value = self._evaluate_line(form, line_num, line_def)
        finally:
            self._stack.pop()
            self._current_form_for_call = prev_form

        # check manual override
        manual = self.scenario.manual.get(form, {}).get(line_num)
        if manual is not None:
            value = float(manual)

        self.values[key] = value
        return value

    def _evaluate_line(self, form: str, line_num: str, line_def: dict) -> float:
        source = line_def.get("source") or {}
        kind = source.get("kind", "scaffold")

        # Eligibility gate — if the line has eligibility rules and they fail, return 0.
        eligibility = line_def.get("eligibility")
        if eligibility and not self._check_eligibility(eligibility):
            return 0

        if kind == "scaffold":
            return self.scenario.manual.get(form, {}).get(line_num, 0)

        if kind == "manual_entry":
            return self.scenario.manual.get(form, {}).get(line_num, 0)

        if kind == "info_only":
            return 0  # info-only lines don't compute a numeric value

        if kind == "slip_sum":
            slip = source.get("slip", "")
            box = source.get("box", "")
            return self.slip_sum(slip, box)

        if kind == "rate_lookup":
            resolved = source.get("resolved") or {}
            v = resolved.get("primary_value")
            if v is None:
                v = resolved.get("value")
            return float(v) if v is not None else 0

        if kind == "from_form":
            other_form = source.get("form")
            if not other_form:
                return 0
            # generic-to-specific resolution for province-keyed forms
            if other_form == "Form_428":
                prov = (self.scenario.province or "ON").upper()
                other_form = f"FORM_428_{prov}"
            elif other_form == "Form_479":
                prov = (self.scenario.province or "ON").upper()
                other_form = f"FORM_479_{prov}"
            # case-insensitive resolution: try as-is, then upper
            if other_form not in self.engine.forms and other_form.upper() in self.engine.forms:
                other_form = other_form.upper()
            # find what line on the other form feeds into us
            feeds = self._find_feeding_line(other_form, form, line_num)
            if feeds:
                return self._compute_line(other_form, feeds)
            return 0

        if kind == "computed":
            # try formula first, then components
            formula = source.get("formula")
            if formula:
                return self._eval_formula(formula, form, line_num)
            components = source.get("components")
            if components:
                return self._sum_components(components)
            return 0

        # unknown kind
        self.warnings.append(f"unknown source kind {kind!r} on {form}.{line_num}")
        return 0

    def _check_eligibility(self, predicate: dict) -> bool:
        """Evaluate an eligibility predicate against scenario.filing.

        Composite forms: all_of / any_of / not.
        Specific: age_at_least, age_at_most, marital_status_in, province(_in).
        Generic: any other "has_X" or boolean key checks scenario.filing[key].
        """
        if not isinstance(predicate, dict):
            return True
        f = self.scenario.filing or {}
        # composites
        for key in ("all_of", "any_of", "not"):
            if key in predicate:
                v = predicate[key]
                if key == "all_of":
                    return all(self._check_eligibility(p) for p in v)
                if key == "any_of":
                    return any(self._check_eligibility(p) for p in v)
                if key == "not":
                    return not self._check_eligibility(v)
        # specific operators
        for key, val in predicate.items():
            if key == "age_at_least":
                if (f.get("age", 0) or 0) < val: return False
            elif key == "age_at_most":
                if (f.get("age", 9999) or 9999) > val: return False
            elif key == "marital_status_in":
                if f.get("marital_status") not in val: return False
            elif key == "province":
                if self.scenario.province != val: return False
            elif key == "province_in":
                if self.scenario.province not in val: return False
            else:
                # generic: any boolean filing flag (has_X / is_X / etc.)
                actual = f.get(key)
                if isinstance(val, bool):
                    if bool(actual) != val: return False
                else:
                    if actual != val: return False
        return True

    def _find_feeding_line(self, other_form: str, target_form: str, target_line: str) -> Optional[str]:
        """In other_form's declarative, find a line that has feeds_t1_line==target_line (or similar)."""
        if other_form not in self.engine.forms:
            return None
        for ln, info in self.engine.forms[other_form].get("lines", {}).items():
            src = info.get("source") or {}
            if src.get("feeds_t1_line") == target_line:
                return ln
            # also check top-level feeds_line / feeds_t1_lines on the form definition
        # check form-level feeds_line
        form_def = self.engine.forms[other_form]
        feeds_line = form_def.get("feeds_line")
        if feeds_line == target_line:
            # use the highest-numbered "result" line — typically the last in the form
            lines = form_def.get("lines", {})
            if lines:
                return list(lines.keys())[-1]
        return None

    def _sum_components(self, components: list) -> float:
        total = 0.0
        for c in components:
            kind = c.get("kind") if isinstance(c, dict) else None
            if kind == "slip_sum":
                total += self.slip_sum(c.get("slip", ""), c.get("box", ""))
            elif kind == "line_ref":
                total += self._compute_line(self._current_form_for_call, str(c.get("line", "")))
            elif kind == "manual_entry":
                # manual entries are picked up via scenario.manual at line level; components are typed slots
                pass
            else:
                # unknown component type
                pass
        return total

    def _eval_formula(self, formula: str, form: str, line_num: str) -> float:
        ns = self._build_namespace(form)
        try:
            v = evaluate(formula, ns)
        except FormulaError as e:
            self.warnings.append(f"formula error on {form}.{line_num}: {e} ({formula!r})")
            return 0
        except Exception as e:
            self.warnings.append(f"unexpected error on {form}.{line_num}: {type(e).__name__}: {e}")
            return 0
        if v is None:
            return 0
        try:
            return float(v)
        except (TypeError, ValueError):
            return 0

    def _build_namespace(self, current_form: str) -> dict:
        # closures so inner lookups know the current form
        def _line(*args):
            if len(args) == 1:
                return self._compute_line(current_form, str(args[0]))
            elif len(args) == 2:
                return self._compute_line(str(args[0]), str(args[1]))
            return 0

        def _sum_section(section_name: str) -> float:
            """Sum all lines on the current form whose `section` matches.

            Skips the calling line itself (cycle avoidance). Lines that should
            NOT contribute to a section sum (subtotals, etc.) must be tagged
            with a different `section` value via the form declarative.
            """
            form_def = self.engine.forms.get(current_form, {})
            current_line = self._stack[-1][1] if self._stack else None
            total = 0.0
            for ln, info in form_def.get("lines", {}).items():
                if info.get("section") != section_name:
                    continue
                if ln == current_line:
                    continue
                total += self._compute_line(current_form, ln)
            return total

        def _sum_lines(line_list) -> float:
            """Sum the given list of line numbers (current form)."""
            total = 0.0
            for ln in line_list or []:
                total += self._compute_line(current_form, str(ln))
            return total

        def _sum_form_lines(form_name: str, line_list) -> float:
            total = 0.0
            for ln in line_list or []:
                total += self._compute_line(str(form_name), str(ln))
            return total

        def _filing(key: str, default=0):
            """Read a value from scenario.filing (default 0 if missing or non-numeric)."""
            v = (self.scenario.filing or {}).get(key)
            if v is None:
                return default
            try:
                return float(v)
            except (TypeError, ValueError):
                return v

        def _state(key: str, default=0):
            """Read an opening balance from scenario.state_in (multi-year carryover)."""
            v = (self.scenario.state_in or {}).get(key)
            if v is None:
                return default
            try:
                return float(v)
            except (TypeError, ValueError):
                return v

        return {
            "line": _line,
            "filing": _filing,
            "state": _state,
            "slip_sum": self.slip_sum,
            "indexed": self.indexed,
            "rates": _AttrDict(self.engine.rates) if isinstance(self.engine.rates, dict) else self.engine.rates,
            "apply_brackets": apply_brackets,
            "non_neg": non_neg,
            "phase_out": phase_out,
            "if_else": if_else,
            "sum_section": _sum_section,
            "sum_lines": _sum_lines,
            "sum_form_lines": _sum_form_lines,
            "min": min, "max": max, "abs": abs, "round": round,
            "compute_via": lambda name, *a, **k: 0,  # placeholder
        }


# ---------- trace evaluator (extends ComputedReturn) ----------

def _explain_eligibility(predicate: dict, scenario: Scenario) -> list[str]:
    """Return a human-readable list explaining each eligibility clause's status.

    Examples: ["Province = ON  ✓", "Age ≥ 65  ✗ (you are 30)"]
    """
    out: list[str] = []
    f = scenario.filing or {}
    if not isinstance(predicate, dict):
        return out
    for key in ("all_of", "any_of", "not"):
        if key in predicate:
            label = {"all_of": "ALL of", "any_of": "ANY of", "not": "NOT"}[key]
            out.append(f"{label}:")
            sub = predicate[key]
            if key == "not":
                for line in _explain_eligibility(sub, scenario):
                    out.append("  " + line)
            else:
                for p in sub:
                    for line in _explain_eligibility(p, scenario):
                        out.append("  " + line)
    for key, val in predicate.items():
        if key in ("all_of", "any_of", "not"):
            continue
        if key == "age_at_least":
            actual = f.get("age", 0) or 0
            ok = actual >= val
            out.append(f"Age ≥ {val}  {'✓' if ok else '✗'} (you are {actual})")
        elif key == "age_at_most":
            actual = f.get("age", 9999) or 9999
            ok = actual <= val
            out.append(f"Age ≤ {val}  {'✓' if ok else '✗'} (you are {actual})")
        elif key == "marital_status_in":
            actual = f.get("marital_status", "")
            ok = actual in val
            out.append(f"Marital status ∈ {val}  {'✓' if ok else '✗'} (you are '{actual}')")
        elif key == "province":
            ok = scenario.province == val
            out.append(f"Province = {val}  {'✓' if ok else '✗'} (you are {scenario.province})")
        elif key == "province_in":
            ok = scenario.province in val
            out.append(f"Province ∈ {val}  {'✓' if ok else '✗'} (you are {scenario.province})")
        else:
            actual = f.get(key)
            if isinstance(val, bool):
                ok = bool(actual) == val
                out.append(f"{key} = {val}  {'✓' if ok else '✗'} (you have {bool(actual)})")
            else:
                ok = actual == val
                out.append(f"{key} = {val!r}  {'✓' if ok else '✗'} (you have {actual!r})")
    return out


def _trace_line(self: ComputedReturn, form: str, line_num: str,
                _trace_stack: Optional[list] = None) -> TraceNode:
    """Build a TraceNode tree for the given line. Reuses the engine's
    formula evaluator with a recording namespace.
    """
    if _trace_stack is None:
        _trace_stack = []

    # case-insensitive form resolution
    if form not in self.engine.forms and form.upper() in self.engine.forms:
        form = form.upper()
    form_lines = (self.engine.forms.get(form) or {}).get("lines", {})
    line_def = form_lines.get(str(line_num)) or {}
    source = line_def.get("source") or {}

    node = TraceNode(
        form=form,
        line=str(line_num),
        title=line_def.get("title", ""),
        kind=source.get("kind", "scaffold") if line_def else "unknown",
        formula=source.get("formula", "") or "",
        comment=source.get("comment", "") or "",
        legal_basis=line_def.get("legal_basis"),
        eligibility=line_def.get("eligibility"),
    )

    if not line_def:
        node.note = f"Unknown line: {form}.{line_num}"
        node.value = 0
        return node

    # Cycle detection
    key = (form, str(line_num))
    if key in _trace_stack:
        node.kind = "cycle"
        node.note = "Cycle detected — value would loop back through itself"
        node.value = 0
        return node

    # Eligibility check first
    if node.eligibility:
        node.eligibility_passed = self._check_eligibility(node.eligibility)
        node.eligibility_reasons = _explain_eligibility(node.eligibility, self.scenario)
        if not node.eligibility_passed:
            node.value = 0
            node.note = "Not eligible (see eligibility check)."
            return node

    # Manual override always wins
    manual = self.scenario.manual.get(form, {}).get(str(line_num))
    if manual is not None:
        try:
            node.value = float(manual)
        except (TypeError, ValueError):
            node.value = 0
        node.note = f"Manual override (user entered ${node.value:,.2f})"
        node.kind = "manual"
        return node

    kind = node.kind

    if kind in ("scaffold", "manual_entry"):
        node.value = float(self.scenario.manual.get(form, {}).get(str(line_num), 0) or 0)
        if node.value == 0:
            node.note = "User-entry field — no value entered."
        return node

    if kind == "info_only":
        node.value = 0
        node.note = "Information-only line (not numeric)."
        return node

    if kind == "slip_sum":
        slip = source.get("slip", "")
        box = source.get("box", "")
        node.value = self.slip_sum(slip, box)
        node.slip_calls.append({"type": slip, "box": str(box), "value": node.value})
        return node

    if kind == "rate_lookup":
        resolved = source.get("resolved") or {}
        v = resolved.get("primary_value", resolved.get("value"))
        node.value = float(v) if v is not None else 0
        alias = source.get("alias") or resolved.get("alias", "")
        node.note = f"Rate-table lookup for {alias!r} → ${node.value:,.2f}" if alias else f"Rate-table lookup → ${node.value:,.2f}"
        return node

    if kind == "from_form":
        other_form = source.get("form", "")
        if other_form == "Form_428":
            other_form = f"FORM_428_{(self.scenario.province or 'ON').upper()}"
        elif other_form == "Form_479":
            other_form = f"FORM_479_{(self.scenario.province or 'ON').upper()}"
        if other_form not in self.engine.forms and other_form.upper() in self.engine.forms:
            other_form = other_form.upper()
        feeds = self._find_feeding_line(other_form, form, str(line_num))
        if feeds:
            child = _trace_line(self, other_form, feeds, _trace_stack + [key])
            node.inputs.append(child)
            node.value = child.value
            node.note = f"Pulled from {other_form}.{feeds}"
        else:
            node.value = 0
            node.note = f"Refers to {other_form}, no feeding line found"
        return node

    if kind == "computed":
        formula = source.get("formula") or ""
        if not formula:
            # components fallback — just compute the regular way
            node.value = float(self._compute_line(form, str(line_num)) or 0)
            node.note = "Component sum (trace not detailed for components)"
            return node

        # Build a tracing namespace and evaluate the formula
        ns = _build_trace_namespace(self, form, node, _trace_stack + [key])
        prev_form = self._current_form_for_call
        self._current_form_for_call = form
        try:
            v = evaluate(formula, ns)
            try:
                node.value = float(v) if v is not None else 0
            except (TypeError, ValueError):
                node.value = 0
        except FormulaError as e:
            node.note = f"Formula error: {e}"
            node.value = 0
        except Exception as e:
            node.note = f"Unexpected error: {type(e).__name__}: {e}"
            node.value = 0
        finally:
            self._current_form_for_call = prev_form
        return node

    # unknown kind — fallback to direct compute
    node.value = float(self._compute_line(form, str(line_num)) or 0)
    return node


def _build_trace_namespace(self: ComputedReturn, current_form: str,
                            parent_node: TraceNode, stack: list) -> dict:
    """Namespace that records every call into parent_node."""

    def _line(*args):
        if len(args) == 1:
            f, n = current_form, str(args[0])
        elif len(args) == 2:
            f, n = str(args[0]), str(args[1])
        else:
            return 0
        child = _trace_line(self, f, n, stack)
        parent_node.inputs.append(child)
        return child.value

    def _filing(key: str, default=0):
        v = (self.scenario.filing or {}).get(key)
        if v is None:
            v = default
        try:
            num = float(v)
            parent_node.filing_calls.append({"key": key, "value": num})
            return num
        except (TypeError, ValueError):
            parent_node.filing_calls.append({"key": key, "value": v})
            return v

    def _state(key: str, default=0):
        v = (self.scenario.state_in or {}).get(key)
        if v is None:
            v = default
        try:
            num = float(v)
            parent_node.state_calls.append({"key": key, "value": num})
            return num
        except (TypeError, ValueError):
            parent_node.state_calls.append({"key": key, "value": v})
            return v

    def _slip_sum(slip_type, box):
        total = self.slip_sum(slip_type, box)
        parent_node.slip_calls.append({"type": str(slip_type), "box": str(box), "value": total})
        return total

    def _indexed(alias):
        v = self.indexed(alias)
        parent_node.indexed_calls.append({"alias": str(alias), "value": v})
        return v

    def _sum_section(section_name: str) -> float:
        form_def = self.engine.forms.get(current_form, {})
        current_line = parent_node.line
        total = 0.0
        for ln, info in form_def.get("lines", {}).items():
            if info.get("section") != section_name:
                continue
            if ln == current_line:
                continue
            child = _trace_line(self, current_form, ln, stack)
            parent_node.inputs.append(child)
            total += child.value
        return total

    def _sum_lines(line_list) -> float:
        total = 0.0
        for ln in line_list or []:
            child = _trace_line(self, current_form, str(ln), stack)
            parent_node.inputs.append(child)
            total += child.value
        return total

    def _sum_form_lines(form_name, line_list) -> float:
        total = 0.0
        for ln in line_list or []:
            child = _trace_line(self, str(form_name), str(ln), stack)
            parent_node.inputs.append(child)
            total += child.value
        return total

    return {
        "line": _line,
        "filing": _filing,
        "state": _state,
        "slip_sum": _slip_sum,
        "indexed": _indexed,
        "rates": _AttrDict(self.engine.rates) if isinstance(self.engine.rates, dict) else self.engine.rates,
        "apply_brackets": apply_brackets,
        "non_neg": non_neg,
        "phase_out": phase_out,
        "if_else": if_else,
        "sum_section": _sum_section,
        "sum_lines": _sum_lines,
        "sum_form_lines": _sum_form_lines,
        "min": min, "max": max, "abs": abs, "round": round,
        "compute_via": lambda name, *a, **k: 0,
    }


# Attach trace() as a public method on ComputedReturn
def _trace_method(self: ComputedReturn, form: str, line_num) -> TraceNode:
    """Public API: return a TraceNode tree explaining how form.line was computed.

    >>> result = engine.compute(scenario)
    >>> node = result.trace("FORM_428_ON", "on_ben_oeptc")
    >>> node.value         # 1111.81
    >>> node.formula       # "non_neg(line('on_oeptc_subtotal') - line('on_oeptc_phaseout'))"
    >>> node.inputs[0].title  # "OEPTC subtotal..."
    """
    return _trace_line(self, str(form), str(line_num))


ComputedReturn.trace = _trace_method


# ---------- convenience wrapper ----------

def compute_return(year: int, scenario: dict) -> ComputedReturn:
    eng = Engine(year=year)
    return eng.compute(scenario)
