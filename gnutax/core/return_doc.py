"""ReturnDoc — the live tax-return document.

Owns:
  - the scenario dict (year, province, filing flags, slips, manual overrides)
  - a cached engine ComputedReturn
  - a dirty-flag mechanism so the GUI can re-run only when inputs change
  - a Qt signal (line_changed) that form widgets subscribe to for refresh

The compute-on-edit cycle:
  user types into a line edit → form widget calls doc.set_manual('T1', '20800', value)
    → doc invalidates cache, schedules a recompute
    → on next access, doc.line('T1', n) returns fresh value
    → after recompute, doc emits computed() signal
    → form widgets refresh their displayed lines

We deliberately avoid synchronous recompute on every keystroke — instead,
edits accumulate and a single recompute fires after a 150ms idle (set via
QTimer.singleShot in the GUI layer) so typing in a tight chain of fields
doesn't stutter.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from PySide6.QtCore import QObject, Signal


@dataclass
class ReturnState:
    """Plain-Python representation of a return — serializable to JSON."""
    year: int = 2025
    province: str = "ON"
    filing: dict[str, Any] = field(default_factory=dict)
    slips: list[dict] = field(default_factory=list)
    manual: dict[str, dict[str, Any]] = field(default_factory=dict)
    # Opening balances from prior year's NOA / saved state. Threaded into the
    # engine via Scenario.state_in. The 11 supported keys match the
    # T1_CARRYOVER form's state_out_key tags.
    state_in: dict[str, Any] = field(default_factory=dict)
    # UI metadata (window positions, last-opened forms) lives here too —
    # round-trips through save/load.
    ui: dict[str, Any] = field(default_factory=dict)

    def to_scenario(self) -> dict:
        """Convert to engine.Scenario.from_dict input format."""
        return {
            "year": self.year,
            "province": self.province,
            "filing": dict(self.filing),
            "slips": [dict(s) for s in self.slips],
            "manual": {k: dict(v) for k, v in self.manual.items()},
            "state_in": dict(self.state_in),
        }

    def to_json(self) -> str:
        return json.dumps({
            "version": 2,
            "year": self.year,
            "province": self.province,
            "filing": self.filing,
            "slips": self.slips,
            "manual": self.manual,
            "state_in": self.state_in,
            "ui": self.ui,
        }, indent=2)

    @classmethod
    def from_json(cls, text: str) -> "ReturnState":
        d = json.loads(text)
        return cls(
            year=d.get("year", 2025),
            province=d.get("province", "ON"),
            filing=d.get("filing", {}) or {},
            slips=d.get("slips", []) or [],
            manual=d.get("manual", {}) or {},
            state_in=d.get("state_in", {}) or {},
            ui=d.get("ui", {}) or {},
        )


class ReturnDoc(QObject):
    """Qt-aware wrapper over ReturnState + engine.

    Signals:
      computed():          a fresh computation finished, displayed values are stale
      filing_changed():    province/year/filing flag changed (forms may need to reload)
      slips_changed():     a slip was added/removed/edited
      manual_changed(form, line):  a manual override changed (specific line)
      file_path_changed(): the saved path / dirty status changed
    """

    computed = Signal()
    filing_changed = Signal()
    slips_changed = Signal()
    manual_changed = Signal(str, str)
    file_path_changed = Signal()

    def __init__(self, state: Optional[ReturnState] = None, engine=None,
                 engine_factory=None):
        super().__init__()
        self.state = state or ReturnState()
        # `engine_factory` is a callable: year -> Engine. When set, the
        # engine is rebuilt automatically when state.year changes (so a
        # 2024 return uses 2024 rates, a 2025 return uses 2025 rates, etc.).
        # `engine` is the already-built starting engine (must match state.year).
        self._engine_factory = engine_factory
        self._engine = engine
        self._cached_result = None
        self._dirty = True
        self._file_path: Optional[Path] = None
        self._modified_since_save = False

    # ---------- engine binding ----------

    @property
    def engine(self):
        # Auto-swap engines when state.year changes so a 2024 return uses
        # 2024 dist + rates, etc. Caches per year so swapping back doesn't
        # re-load the JSON.
        wanted = self.state.year
        if self._engine is not None and getattr(self._engine, "year", None) == wanted:
            return self._engine
        if self._engine_factory is None:
            return self._engine
        # Rebuild for the wanted year
        new_engine = self._engine_factory(wanted)
        if new_engine is not None:
            self._engine = new_engine
            self._dirty = True
            self._cached_result = None
        return self._engine

    def set_engine(self, engine) -> None:
        self._engine = engine
        self._dirty = True

    def set_engine_factory(self, factory) -> None:
        """factory: callable taking year (int), returning Engine."""
        self._engine_factory = factory
        self._dirty = True

    def _ensure_computed(self):
        if not self._dirty and self._cached_result is not None:
            return self._cached_result
        eng = self.engine            # triggers year-aware swap if needed
        if eng is None:
            return None
        self._cached_result = eng.compute(self.state.to_scenario())
        self._dirty = False
        self.computed.emit()
        return self._cached_result

    def line(self, form: str, line_num) -> float:
        """Return the computed value of a form-line (0 if engine unavailable)."""
        r = self._ensure_computed()
        if r is None:
            return 0.0
        try:
            return float(r.line(form, str(line_num)))
        except Exception:
            return 0.0

    def warnings(self) -> list[str]:
        r = self._ensure_computed()
        return list(r.warnings) if r else []

    def invalidate(self) -> None:
        """Mark the cached compute stale; next .line() call will recompute."""
        self._dirty = True
        self._modified_since_save = True

    # ---------- mutators ----------

    def set_year(self, year: int) -> None:
        if self.state.year == year:
            return
        self.state.year = year
        self.invalidate()
        self.filing_changed.emit()
        self.file_path_changed.emit()

    def set_province(self, prov: str) -> None:
        if self.state.province == prov:
            return
        self.state.province = prov
        self.invalidate()
        self.filing_changed.emit()
        self.file_path_changed.emit()

    def set_filing(self, key: str, value: Any) -> None:
        if self.state.filing.get(key) == value:
            return
        self.state.filing[key] = value
        self.invalidate()
        self.filing_changed.emit()
        self.file_path_changed.emit()

    def set_manual(self, form: str, line_num, value: Any) -> None:
        form_key = form
        ln = str(line_num)
        cur = self.state.manual.setdefault(form_key, {})
        if cur.get(ln) == value:
            return
        if value is None or value == "":
            cur.pop(ln, None)
        else:
            cur[ln] = value
        self.invalidate()
        self.manual_changed.emit(form_key, ln)
        self.file_path_changed.emit()

    def manual_value(self, form: str, line_num) -> Any:
        return self.state.manual.get(form, {}).get(str(line_num))

    # ---------- multi-year carryover ----------

    def set_state_in(self, key: str, value: Any) -> None:
        """Set a single opening-balance carryover value."""
        if self.state.state_in.get(key) == value:
            return
        if value is None or value == "":
            self.state.state_in.pop(key, None)
        else:
            self.state.state_in[key] = value
        self.invalidate()
        self.filing_changed.emit()
        self.file_path_changed.emit()

    def state_in_value(self, key: str) -> Any:
        return self.state.state_in.get(key)

    def state_out(self) -> dict[str, Any]:
        """Closing carryover balances — feed these into next year's state_in."""
        r = self._ensure_computed()
        if r is None or not hasattr(r, "state_out"):
            return {}
        try:
            return dict(r.state_out())
        except Exception:
            return {}

    def seed_state_in_from(self, source_state: "ReturnState") -> None:
        """Bulk-seed state_in by computing source_state's state_out and copying it.

        Used when a user opens the wizard for year N and wants to import the
        closing balances from a saved year N-1 return.
        """
        # We don't compute here directly — the caller can compute and pass values,
        # or use the lighter-weight path of just copying state_in keys forward.
        for key, value in (source_state.state_in or {}).items():
            self.state.state_in.setdefault(key, value)
        self.invalidate()
        self.filing_changed.emit()
        self.file_path_changed.emit()

    def add_slip(self, slip: dict) -> None:
        self.state.slips.append(slip)
        self.invalidate()
        self.slips_changed.emit()
        self.file_path_changed.emit()

    def remove_slip(self, index: int) -> None:
        if 0 <= index < len(self.state.slips):
            del self.state.slips[index]
            self.invalidate()
            self.slips_changed.emit()
            self.file_path_changed.emit()

    def update_slip(self, index: int, slip: dict) -> None:
        if 0 <= index < len(self.state.slips):
            self.state.slips[index] = slip
            self.invalidate()
            self.slips_changed.emit()
            self.file_path_changed.emit()

    # ---------- file I/O ----------

    @property
    def file_path(self) -> Optional[Path]:
        return self._file_path

    @property
    def modified(self) -> bool:
        return self._modified_since_save

    def save(self, path: Optional[Path] = None) -> Path:
        target = path or self._file_path
        if target is None:
            raise ValueError("no file path set; pass path= to save()")
        target = Path(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.state.to_json(), encoding="utf-8")
        self._file_path = target
        self._modified_since_save = False
        self.file_path_changed.emit()
        return target

    def load(self, path: Path) -> None:
        path = Path(path)
        self.state = ReturnState.from_json(path.read_text(encoding="utf-8"))
        self._file_path = path
        self._modified_since_save = False
        self.invalidate()
        self.filing_changed.emit()
        self.slips_changed.emit()
        self.file_path_changed.emit()

    def title(self) -> str:
        """Human-readable title for window-title display."""
        if self._file_path:
            return f"{self._file_path.stem} ({self.state.year}, {self.state.province})"
        return f"Untitled return ({self.state.year}, {self.state.province})"
