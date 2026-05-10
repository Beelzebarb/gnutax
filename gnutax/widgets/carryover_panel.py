"""CarryoverPanel — UI for entering prior-year carryover balances.

Shows the 11 multi-year balances tracked by T1_CARRYOVER:
  - RRSP deduction limit (from prior NOA)
  - Prior-year earned income (drives 18% RRSP room)
  - Net capital loss CF
  - Non-capital loss CF
  - Tuition CF (federal)
  - Donations CF
  - HBP outstanding balance
  - LLP outstanding balance
  - AMT carryover
  - ITC carryover
  - TFSA contribution room
  - FHSA carryforward

Each balance is one labeled money input. Empty = 0. Writes through to
ReturnDoc.set_state_in() with debouncing.

The panel also shows a button to import balances from a saved .gnutax file
from a prior year (calls ReturnDoc.seed_state_in_from + a one-shot recompute).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtGui import QDoubleValidator
from PySide6.QtWidgets import (
    QFileDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)


# Each entry: (state_in key, display label, helper hint).
CARRYOVER_FIELDS = [
    ("rrsp_deduction_limit", "RRSP deduction limit",
     "From last year's NOA — line A."),
    ("prior_year_earned_income", "Prior-year earned income",
     "Drives this year's 18% RRSP room addition."),
    ("capital_loss_cf", "Net capital loss carryforward",
     "Unused net capital losses from prior years (no expiry)."),
    ("noncap_loss_cf", "Non-capital loss carryforward",
     "Unused non-capital losses from prior years (20-year expiry)."),
    ("tuition_cf_federal", "Federal tuition carryforward",
     "Unused tuition amounts from prior T2202 slips."),
    ("donations_cf", "Donations carryforward",
     "Unclaimed donations from prior years (5-year expiry)."),
    ("hbp_balance", "HBP outstanding balance",
     "Home Buyers' Plan amount yet to repay."),
    ("llp_balance", "LLP outstanding balance",
     "Lifelong Learning Plan amount yet to repay."),
    ("amt_cf", "AMT carryover",
     "Excess AMT paid in prior years (7-year recovery window)."),
    ("itc_cf", "Investment Tax Credit carryforward",
     "Unused ITC from prior years (10-year expiry)."),
    ("tfsa_room", "TFSA contribution room",
     "Tracked for over-contribution warnings only — info-only on T1."),
    ("fhsa_carryforward", "FHSA contribution carryforward",
     "Unused FHSA room (max $8K carryforward)."),
]


class StateInEdit(QLineEdit):
    """Money input bound to a single state_in key on the doc."""

    def __init__(self, doc, key: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc
        self.key = key
        self._raw_value: float = 0.0
        self._refreshing = False
        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.setMaximumWidth(180)
        self.setPlaceholderText("$0.00")
        v = QDoubleValidator(-1e12, 1e12, 2, self)
        v.setNotation(QDoubleValidator.Notation.StandardNotation)
        self.setValidator(v)
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(250)
        self._debounce.timeout.connect(self._commit)
        self.textEdited.connect(lambda _t: self._debounce.start())
        self.editingFinished.connect(self._commit)
        self.doc.filing_changed.connect(self._refresh)
        self._refresh()

    def _refresh(self) -> None:
        if self._refreshing or self.hasFocus():
            return
        v = self.doc.state_in_value(self.key)
        if v is None or v == 0:
            self.setText("")
            self._raw_value = 0.0
        else:
            self._raw_value = float(v)
            self.setText(f"${self._raw_value:,.2f}")

    def _commit(self) -> None:
        self._debounce.stop()
        text = self.text().strip().replace(",", "").replace("$", "")
        if text == "":
            self.doc.set_state_in(self.key, None)
            self._raw_value = 0.0
            return
        try:
            v = float(text)
        except ValueError:
            return
        if v != self._raw_value:
            self._raw_value = v
            self.doc.set_state_in(self.key, v)

    def focusInEvent(self, ev):
        if self._raw_value != 0.0:
            self.setText(f"{self._raw_value:.2f}")
        super().focusInEvent(ev)

    def focusOutEvent(self, ev):
        self._commit()
        if self._raw_value == 0:
            self.setText("")
        else:
            self.setText(f"${self._raw_value:,.2f}")
        super().focusOutEvent(ev)


class CarryoverPanel(QWidget):
    """Stack of 11 carryover-balance inputs + a 'load from prior year' button.

    Designed for the wizard's prior-year page. Compact, scrollable for small
    windows, labeled with one-line helper text per field.
    """

    def __init__(self, doc, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(8)

        # Top row: import button + status
        top = QHBoxLayout()
        self.btn_import = QPushButton("Load from prior-year .gnutax file…")
        self.btn_import.clicked.connect(self._import_prior_year)
        self.btn_clear = QPushButton("Clear all")
        self.btn_clear.clicked.connect(self._clear_all)
        top.addWidget(self.btn_import)
        top.addWidget(self.btn_clear)
        top.addStretch(1)
        outer.addLayout(top)

        hint = QLabel(
            "Enter what was on your last year's Notice of Assessment. "
            "Skip any you don't have — they default to $0."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #888; font-size: 11px;")
        outer.addWidget(hint)

        # Form
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        body_layout = QFormLayout(body)
        body_layout.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        body_layout.setVerticalSpacing(10)
        body_layout.setHorizontalSpacing(16)

        self._edits: dict[str, StateInEdit] = {}
        for key, label, helper in CARRYOVER_FIELDS:
            row = QWidget()
            rl = QVBoxLayout(row)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(2)
            edit = StateInEdit(doc, key)
            self._edits[key] = edit
            rl.addWidget(edit)
            help_label = QLabel(helper)
            help_label.setWordWrap(True)
            help_label.setStyleSheet("color: #777; font-size: 10px;")
            rl.addWidget(help_label)
            body_layout.addRow(label, row)

        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

    # ---------- actions ----------

    def _import_prior_year(self) -> None:
        from ..core.return_doc import ReturnState

        path, _ = QFileDialog.getOpenFileName(
            self, "Open prior-year return", "", "GNUTax returns (*.gnutax *.json)"
        )
        if not path:
            return
        try:
            text = Path(path).read_text(encoding="utf-8")
            prior = ReturnState.from_json(text)
        except Exception as exc:
            QMessageBox.warning(self, "Couldn't read file", str(exc))
            return

        # Compute the prior-year return's closing balances by running it
        # through the engine with its OWN year. We need the engine factory
        # from the current doc.
        try:
            from ..core.return_doc import ReturnDoc
            tmp_doc = ReturnDoc(state=prior, engine_factory=self.doc._engine_factory)
            closing = tmp_doc.state_out()
        except Exception as exc:
            QMessageBox.warning(self, "Couldn't compute prior year", str(exc))
            return

        if not closing:
            QMessageBox.information(
                self, "Nothing to import",
                "The selected file didn't produce any carryover balances."
            )
            return

        # Apply each closing balance to current state_in
        applied = 0
        for k, v in closing.items():
            self.doc.set_state_in(k, v)
            applied += 1

        # Refresh all visible edits
        for edit in self._edits.values():
            edit._refresh()

        QMessageBox.information(
            self, "Imported",
            f"Loaded {applied} closing balances from {Path(path).name}.\n\n"
            f"Prior year: {prior.year}, current: {self.doc.state.year}."
        )

    def _clear_all(self) -> None:
        for key, _, _ in CARRYOVER_FIELDS:
            self.doc.set_state_in(key, None)
        for edit in self._edits.values():
            edit._refresh()
