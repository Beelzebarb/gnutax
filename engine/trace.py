"""Trace evaluator — produce a step-by-step explanation of any computed line.

A `TraceNode` is the result of `ComputedReturn.trace(form, line)`. It captures:
  • the line's title, formula, and final value
  • every sub-line that fed in (recursive — so you get the full call tree)
  • every filing flag, state-in value, slip-sum, and indexed-rate lookup
  • the line's eligibility predicate and whether it passed
  • the legal basis (ITA section / provincial statute) if recorded on the line

Render this tree in the GUI as a collapsible breakdown — users see
*"OEPTC = $1,111.81 because energy ($292) + property ($1,121) − phase-out
($301.19); ITA s.122.5(2)(c); Taxation Act, 2007 (ON) s.101.1"*.

Implementation: we reuse the engine's formula evaluator, but pass it a
namespace where every callable (line, filing, state, slip_sum, indexed,
sum_section, sum_lines, sum_form_lines) records its call into the
currently-active TraceNode. The numeric result is identical to a normal
compute — just wrapped with provenance.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class TraceNode:
    """One step in the calculation breakdown."""

    form: str
    line: str
    title: str = ""
    value: float = 0.0

    # What kind of source produced the value:
    #   'computed' / 'slip_sum' / 'manual' / 'manual_entry' /
    #   'rate_lookup' / 'from_form' / 'info_only' / 'scaffold' / 'cycle'
    kind: str = ""

    # The DSL formula string (computed lines only)
    formula: str = ""

    # The form's own one-line description of what this is
    comment: str = ""

    # Legal authority — dict from form JSON: { primary, ita_heading, ita_text_excerpt, ... }
    # or string like "ITA s.122.5". None if not yet documented.
    legal_basis: Any = None

    # Eligibility predicate dict + whether it passed in this scenario
    eligibility: Optional[dict] = None
    eligibility_passed: bool = True
    eligibility_reasons: list[str] = field(default_factory=list)

    # Recursive children — sub-lines that this line read via line()
    inputs: list["TraceNode"] = field(default_factory=list)

    # Captured leaf calls (slips, filing flags, state, indexed rates)
    slip_calls: list[dict] = field(default_factory=list)
    filing_calls: list[dict] = field(default_factory=list)
    state_calls: list[dict] = field(default_factory=list)
    indexed_calls: list[dict] = field(default_factory=list)

    # Free-form note: "Manual override", "Cycle detected", etc.
    note: str = ""

    # ---- convenience ----

    def all_descendants(self) -> list["TraceNode"]:
        out = []
        for c in self.inputs:
            out.append(c)
            out.extend(c.all_descendants())
        return out

    def to_dict(self) -> dict:
        return {
            "form": self.form,
            "line": self.line,
            "title": self.title,
            "value": self.value,
            "kind": self.kind,
            "formula": self.formula,
            "comment": self.comment,
            "legal_basis": self.legal_basis,
            "eligibility": self.eligibility,
            "eligibility_passed": self.eligibility_passed,
            "eligibility_reasons": self.eligibility_reasons,
            "inputs": [c.to_dict() for c in self.inputs],
            "slip_calls": self.slip_calls,
            "filing_calls": self.filing_calls,
            "state_calls": self.state_calls,
            "indexed_calls": self.indexed_calls,
            "note": self.note,
        }
