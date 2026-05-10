"""Corporate wizard — Review page (final tax payable)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QFormLayout, QFrame, QLabel, QVBoxLayout,
                                QWizardPage)


KEY_LINES = [
    ("Net income for tax purposes",      "T2", "300"),
    ("Taxable income",                    "T2", "360"),
    ("Small business deduction",          "T2", "430"),
    ("Federal abatement",                 "T2", "608"),
    ("Federal Part I tax",                "T2", "700"),
    ("Provincial tax",                    "T2", "720"),
    ("Total tax payable",                 "T2", "770"),
    ("Total payments + credits",          "T2", "780"),
]


class ReviewCorpPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Review — Corporate tax")
        self.setSubTitle("Final tax position computed by the engine.")

        self._labels = {}

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        self._headline = QLabel("$0.00")
        self._headline.setStyleSheet(
            "font-size: 36pt; font-weight: 700; color: #ffffff; "
            "padding: 6px 0; letter-spacing: -0.5px;")
        layout.addWidget(self._headline)

        self._sub = QLabel("")
        self._sub.setStyleSheet("font-size: 10pt; color: #8b919e;")
        layout.addWidget(self._sub)

        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #2a2d35; margin: 8px 0;")
        layout.addWidget(sep)

        form = QFormLayout()
        form.setHorizontalSpacing(28)
        form.setVerticalSpacing(10)
        for label, form_code, line in KEY_LINES:
            lbl = QLabel(label)
            v = QLabel("$0.00")
            v.setAlignment(Qt.AlignmentFlag.AlignRight)
            v.setMinimumWidth(160)
            self._labels[(form_code, line)] = v
            form.addRow(lbl, v)
        layout.addLayout(form)
        layout.addStretch(1)

        self.doc.computed.connect(self._refresh)
        self.doc.filing_changed.connect(self._refresh)

    def initializePage(self):
        self._refresh()

    def _refresh(self):
        for (f, l), label in self._labels.items():
            label.setText(f"${self.doc.line(f, l):,.2f}")
        refund = self.doc.line("T2", "784")
        balance = self.doc.line("T2", "788")
        if refund > 0:
            self._headline.setText(f"${refund:,.2f}")
            self._headline.setStyleSheet(
                "font-size: 36pt; font-weight: 700; color: #34d399; "
                "padding: 6px 0; letter-spacing: -0.5px;")
            self._sub.setText("Refund expected from CRA.")
        elif balance > 0:
            self._headline.setText(f"${balance:,.2f}")
            self._headline.setStyleSheet(
                "font-size: 36pt; font-weight: 700; color: #f87171; "
                "padding: 6px 0; letter-spacing: -0.5px;")
            self._sub.setText("Balance owing — payable to CRA.")
        else:
            self._headline.setText("$0.00")
            self._sub.setText("Nothing owed, no refund.")
