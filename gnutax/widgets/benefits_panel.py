"""Province-aware refundable-benefits panel.

Reads the user's selected province and shows:
  1. Eligibility checkboxes (paid rent? lived in LTC? senior? etc.)
  2. INPUTS — a few simple questions ("How much rent did you pay?")
  3. COMPUTED — the engine's calculated benefit amount, read-only, green.

The user never has to leave GNUTax to "use CRA's online calculator" — every
provincial refundable benefit is computed inline by the engine.

Used by:
  - the wizard's "Provincial benefits" page
  - the MDI workspace as a dockable subwindow
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QDoubleValidator, QIntValidator
from PySide6.QtWidgets import (QCheckBox, QFormLayout, QFrame, QLabel,
                                QLineEdit, QScrollArea, QVBoxLayout, QWidget)

from ..core.benefits_schemas import (FILING_FLAGS, PROV_NOTES,
                                       PROVINCE_COMPUTED, PROVINCE_INPUTS,
                                       benefit_form_code, required_flags_for)
from .value_label import ExplainableValueLabel


def _money(v: float) -> str:
    if v is None or v == 0:
        return "$0.00"
    return f"${v:,.2f}"


class _MoneyInput(QLineEdit):
    """Simple money input bound to a doc filing flag."""

    def __init__(self, doc, filing_key: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc
        self.filing_key = filing_key
        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.setMaximumWidth(160)
        v = QDoubleValidator(0, 1e12, 2, self)
        v.setNotation(QDoubleValidator.Notation.StandardNotation)
        self.setValidator(v)
        self.setPlaceholderText("$0.00")

        cur = doc.state.filing.get(filing_key)
        if cur is not None and cur != "":
            try:
                self.setText(f"${float(cur):,.2f}")
            except Exception:
                self.setText(str(cur))

        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(250)
        self._debounce.timeout.connect(self._commit)

        self.textEdited.connect(lambda _t: self._debounce.start())
        self.editingFinished.connect(self._commit)

    def focusInEvent(self, ev):
        cur = self.doc.state.filing.get(self.filing_key)
        if cur is not None and cur != "":
            try:
                self.setText(f"{float(cur):.2f}")
            except Exception:
                pass
        super().focusInEvent(ev)

    def focusOutEvent(self, ev):
        self._commit()
        cur = self.doc.state.filing.get(self.filing_key)
        if cur:
            try:
                self.setText(f"${float(cur):,.2f}")
            except Exception:
                pass
        super().focusOutEvent(ev)

    def _commit(self):
        self._debounce.stop()
        text = self.text().strip().replace(",", "").replace("$", "")
        if text == "":
            self.doc.set_filing(self.filing_key, None)
            return
        try:
            v = float(text)
        except ValueError:
            return
        if self.doc.state.filing.get(self.filing_key) != v:
            self.doc.set_filing(self.filing_key, v)


class _IntInput(QLineEdit):
    """Integer input bound to a doc filing flag."""

    def __init__(self, doc, filing_key: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc
        self.filing_key = filing_key
        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.setMaximumWidth(80)
        self.setValidator(QIntValidator(0, 99, self))
        self.setPlaceholderText("0")

        cur = doc.state.filing.get(filing_key)
        if cur is not None and cur != "":
            self.setText(str(cur))

        self.editingFinished.connect(self._commit)

    def _commit(self):
        text = self.text().strip()
        if text == "":
            self.doc.set_filing(self.filing_key, None)
            return
        try:
            v = int(text)
        except ValueError:
            return
        if self.doc.state.filing.get(self.filing_key) != v:
            self.doc.set_filing(self.filing_key, v)


class BenefitsPanel(QWidget):
    """Refundable benefits — what to claim for the user's province.

    Inputs are user-entered (drives the engine), computed amounts are
    displayed read-only with the value the engine derived.
    """

    def __init__(self, doc, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 18)
        outer.setSpacing(10)

        self._title = QLabel("Provincial benefits")
        self._title.setObjectName("sectionTitle")
        outer.addWidget(self._title)

        self._sub = QLabel("")
        self._sub.setStyleSheet("color: #aab0ba; font-size: 9.5pt;")
        self._sub.setWordWrap(True)
        outer.addWidget(self._sub)

        # Scrollable body
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._body = QWidget()
        self._body_layout = QVBoxLayout(self._body)
        self._body_layout.setContentsMargins(0, 6, 0, 0)
        self._body_layout.setSpacing(12)
        scroll.setWidget(self._body)
        outer.addWidget(scroll, 1)

        # Reactivity
        self.doc.filing_changed.connect(self._maybe_rebuild)
        self.doc.computed.connect(self._refresh_computed)
        self._cached_province: Optional[str] = None

        # Track widgets we need to update on recompute / visibility changes
        self._computed_rows: list[tuple[QLabel, QLabel, str, str | None]] = []
        self._input_rows: list[tuple[QWidget, QWidget, str | None]] = []

        self._build()

    # ------------- build -------------

    def _maybe_rebuild(self):
        if self.doc.state.province != self._cached_province:
            self._build()

    def _build(self):
        # Clear body
        self._computed_rows = []
        self._input_rows = []
        while self._body_layout.count():
            item = self._body_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

        prov = self.doc.state.province
        self._cached_province = prov
        prov_label, prov_note = PROV_NOTES.get(prov, (prov, ""))
        self._title.setText(prov_label)
        self._sub.setText(prov_note)

        inputs = PROVINCE_INPUTS.get(prov, [])
        computed = PROVINCE_COMPUTED.get(prov, [])
        flags = required_flags_for(prov)

        # === Eligibility flags section ===
        if flags:
            flags_label = QLabel("A few quick questions")
            flags_label.setStyleSheet(
                "color: #c9ccd2; font-size: 10pt; font-weight: 600; padding-top: 4px;")
            self._body_layout.addWidget(flags_label)
            for flag in flags:
                cb = QCheckBox(flag.label)
                cb.setChecked(bool(self.doc.state.filing.get(flag.flag_key)))
                if flag.hint:
                    cb.setToolTip(flag.hint)
                cb.toggled.connect(
                    lambda b, k=flag.flag_key: self.doc.set_filing(k, b))
                cb.toggled.connect(lambda _b: self._refresh_visibility())
                self._body_layout.addWidget(cb)
            self._body_layout.addWidget(self._sep())

        # === Inputs section ===
        if inputs:
            in_label = QLabel("Tell us about your year")
            in_label.setStyleSheet(
                "color: #c9ccd2; font-size: 10pt; font-weight: 600; padding-top: 4px;")
            self._body_layout.addWidget(in_label)

            in_form = QFormLayout()
            in_form.setHorizontalSpacing(20)
            in_form.setVerticalSpacing(8)
            in_form.setLabelAlignment(
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

            for f in inputs:
                lbl = QLabel(f.label)
                lbl.setWordWrap(True)
                lbl.setMinimumWidth(280)
                if f.hint:
                    lbl.setToolTip(f.hint)

                if f.kind == "boolean":
                    editor: QWidget = QCheckBox()
                    cb = editor  # for closure clarity
                    cb.setChecked(bool(self.doc.state.filing.get(f.filing_key)))
                    cb.toggled.connect(
                        lambda b, k=f.filing_key: self.doc.set_filing(k, b))
                elif f.kind == "int":
                    editor = _IntInput(self.doc, f.filing_key)
                else:
                    editor = _MoneyInput(self.doc, f.filing_key)

                in_form.addRow(lbl, editor)
                self._input_rows.append((lbl, editor, f.optional_flag))

            in_widget = QWidget()
            in_widget.setLayout(in_form)
            self._body_layout.addWidget(in_widget)
            self._body_layout.addWidget(self._sep())

        # === Computed section ===
        if computed:
            out_label = QLabel("Your benefits — auto-calculated")
            out_label.setStyleSheet(
                "color: #c9ccd2; font-size: 10pt; font-weight: 600; padding-top: 4px;")
            self._body_layout.addWidget(out_label)

            hint = QLabel(
                "<i style='color:#8b919e; font-size:9pt;'>"
                "These are computed from your inputs above plus your income from "
                "the rest of your return — no online calculator needed.</i>")
            hint.setWordWrap(True)
            self._body_layout.addWidget(hint)

            out_form = QFormLayout()
            out_form.setHorizontalSpacing(20)
            out_form.setVerticalSpacing(6)
            out_form.setLabelAlignment(
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

            form_code = benefit_form_code(prov)
            for c in computed:
                lbl = QLabel(c.label)
                lbl.setWordWrap(True)
                lbl.setMinimumWidth(280)
                if c.hint:
                    lbl.setToolTip(c.hint)

                # Clickable money display with built-in explainer access.
                amount = ExplainableValueLabel(self.doc, form_code, c.engine_line)
                amount.setStyleSheet(
                    "color: #5cb85c; font-weight: 600; font-size: 10.5pt; "
                    "padding: 2px 8px;")

                out_form.addRow(lbl, amount)
                self._computed_rows.append(
                    (lbl, amount, c.engine_line, c.optional_flag))

            out_widget = QWidget()
            out_widget.setLayout(out_form)
            self._body_layout.addWidget(out_widget)

        # No-benefits-for-this-province fallback
        if not inputs and not computed:
            note = QLabel(
                "<p style='color:#aab0ba;'>No provincial-level refundable benefits "
                f"to claim for <b>{prov}</b> in this version. Federal credits and "
                "deductions are unaffected.</p>")
            note.setWordWrap(True)
            self._body_layout.addWidget(note)

        self._body_layout.addStretch(1)
        self._refresh_visibility()
        self._refresh_computed()

    def _sep(self) -> QFrame:
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #2a2d35; margin: 6px 0;")
        return sep

    # ------------- live refresh -------------

    def _refresh_visibility(self):
        """Hide rows whose optional_flag isn't set on the doc."""
        for label, editor, flag_key in self._input_rows:
            visible = self._flag_truthy(flag_key)
            label.setVisible(visible)
            editor.setVisible(visible)
        for label, amount, _line, flag_key in self._computed_rows:
            visible = self._flag_truthy(flag_key)
            label.setVisible(visible)
            amount.setVisible(visible)

    def _flag_truthy(self, flag_key: str | None) -> bool:
        if flag_key is None:
            return True
        v = self.doc.state.filing.get(flag_key)
        # int flags like num_dependants_under_18 count as truthy if > 0
        if isinstance(v, (int, float)):
            return v > 0
        return bool(v)

    def _refresh_computed(self):
        """The ExplainableValueLabel widgets auto-refresh on doc.computed,
        so this is now a no-op kept for backwards-compat with any caller."""
        return
