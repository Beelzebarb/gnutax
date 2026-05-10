"""SummaryPanel — at-a-glance refund / balance / key totals.

Always-on dashboard that updates whenever the doc recomputes.
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFormLayout, QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..widgets.value_label import ExplainableValueLabel


class SummaryPanel(QWidget):
    """Refund / balance / key totals."""

    KEY_LINES = [
        ("Total income",          "T1", "15000"),
        ("Net income",            "T1", "23600"),
        ("Taxable income",        "T1", "26000"),
        ("Federal tax (basic)",   "T1", "40400"),
        ("Federal credits @ rate", "T1", "33800"),
        ("Net federal tax",       "T1", "42000"),
        ("Provincial tax",        "T1", "42800"),
        ("Total payable",         "T1", "43500"),
        ("Total credits",         "T1", "48200"),
    ]

    def __init__(self, doc, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc
        self._labels: dict[tuple[str, str], QLabel] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(8)

        # Status chip — hidden until there's a real refund or balance
        self._chip = QLabel("")
        self._chip.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self._chip.setMaximumWidth(140)
        self._chip.setVisible(False)
        layout.addWidget(self._chip)

        # The big number
        self._headline = QLabel("$0.00")
        self._headline.setStyleSheet(
            "font-size: 32pt; font-weight: 700; "
            "color: #ffffff; padding: 4px 0 0 0; letter-spacing: -0.5px;")
        layout.addWidget(self._headline)

        self._headline_sub = QLabel("2025 · ON")
        self._headline_sub.setStyleSheet("font-size: 10pt; color: #8b919e; padding-bottom: 6px;")
        layout.addWidget(self._headline_sub)

        # Separator
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #2a2d35; margin: 6px 0;")
        layout.addWidget(sep)

        # Detail grid — muted labels, bright values (use objectNames so app QSS applies cleanly)
        grid_form = QFormLayout()
        grid_form.setHorizontalSpacing(24)
        grid_form.setVerticalSpacing(10)
        grid_form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        for label, form, line_num in self.KEY_LINES:
            lbl = QLabel(label)
            lbl.setObjectName("summaryLabel")
            # ExplainableValueLabel: click for calculation tree, auto-refresh
            v = ExplainableValueLabel(self.doc, form, line_num)
            v.setObjectName("summaryValue")
            self._labels[(form, line_num)] = v
            grid_form.addRow(lbl, v)
        layout.addLayout(grid_form)
        layout.addStretch(1)

        self.doc.computed.connect(self._refresh)
        self.doc.filing_changed.connect(self._refresh)
        self._refresh()

    def _refresh(self):
        # Detail-grid values auto-refresh themselves (ExplainableValueLabel).
        # We still drive the headline + chip from here.

        refund = self.doc.line("T1", "48400")
        balance = self.doc.line("T1", "48500")
        if refund > 0:
            self._chip.setVisible(True)
            self._chip.setText("REFUND")
            self._chip.setStyleSheet(
                "background-color: #0f3024; color: #34d399; "
                "font-size: 9pt; font-weight: 700; "
                "padding: 4px 10px; border-radius: 10px; "
                "letter-spacing: 0.6px;")
            self._headline.setText(f"${refund:,.2f}")
            self._headline.setStyleSheet(
                "font-size: 32pt; font-weight: 700; "
                "color: #34d399; padding: 4px 0 0 0; letter-spacing: -0.5px;")
        elif balance > 0:
            self._chip.setVisible(True)
            self._chip.setText("BALANCE OWING")
            self._chip.setStyleSheet(
                "background-color: #311217; color: #f87171; "
                "font-size: 9pt; font-weight: 700; "
                "padding: 4px 10px; border-radius: 10px; "
                "letter-spacing: 0.6px;")
            self._headline.setText(f"${balance:,.2f}")
            self._headline.setStyleSheet(
                "font-size: 32pt; font-weight: 700; "
                "color: #f87171; padding: 4px 0 0 0; letter-spacing: -0.5px;")
        else:
            self._chip.setVisible(False)
            self._headline.setText("$0.00")
            self._headline.setStyleSheet(
                "font-size: 32pt; font-weight: 700; "
                "color: #ffffff; padding: 4px 0 0 0; letter-spacing: -0.5px;")

        self._headline_sub.setText(f"{self.doc.state.year}  ·  {self.doc.state.province}")
