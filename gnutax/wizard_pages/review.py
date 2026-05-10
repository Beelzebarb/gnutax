"""Wizard page 7: Review the bottom-line numbers."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QFormLayout, QFrame, QLabel, QVBoxLayout,
                                QWizardPage)


KEY_LINES = [
    ("Total income",         "T1", "15000"),
    ("Net income",           "T1", "23600"),
    ("Taxable income",       "T1", "26000"),
    ("Federal basic tax",    "T1", "40400"),
    ("Federal credits @rate", "T1", "33800"),
    ("Net federal tax",      "T1", "42000"),
    ("Provincial tax",       "T1", "42800"),
    ("Total payable",        "T1", "43500"),
    ("Total tax credits",    "T1", "48200"),
]


class ReviewPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Review")
        self.setSubTitle("Final numbers from the engine — you can go back to revise.")

        self._labels: dict[tuple[str, str], QLabel] = {}

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Big refund/balance headline
        self._chip = QLabel("")
        self._chip.setVisible(False)
        self._chip.setMaximumWidth(150)
        layout.addWidget(self._chip)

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

        grid_form = QFormLayout()
        grid_form.setHorizontalSpacing(28)
        grid_form.setVerticalSpacing(10)
        for label, form, line_num in KEY_LINES:
            lbl = QLabel(label)
            lbl.setObjectName("summaryLabel")
            v = QLabel("$0.00")
            v.setObjectName("summaryValue")
            v.setAlignment(Qt.AlignmentFlag.AlignRight)
            v.setMinimumWidth(140)
            self._labels[(form, line_num)] = v
            grid_form.addRow(lbl, v)
        layout.addLayout(grid_form)

        # ----- Closing balances (next year) -----
        sep2 = QFrame()
        sep2.setFixedHeight(1)
        sep2.setStyleSheet("background-color: #2a2d35; margin: 12px 0 6px 0;")
        layout.addWidget(sep2)

        carry_header = QLabel("Carries to next year")
        carry_header.setStyleSheet(
            "font-size: 10pt; color: #aab1bd; font-weight: 600; "
            "letter-spacing: 0.4px; padding-top: 4px;")
        layout.addWidget(carry_header)

        self._carry_form = QFormLayout()
        self._carry_form.setHorizontalSpacing(28)
        self._carry_form.setVerticalSpacing(6)
        self._carry_labels: dict[str, QLabel] = {}
        # Same key/label list as widgets/carryover_panel.py — kept short here
        carry_rows = [
            ("rrsp_deduction_limit", "RRSP room"),
            ("capital_loss_cf",      "Net capital loss CF"),
            ("noncap_loss_cf",       "Non-capital loss CF"),
            ("tuition_cf_federal",   "Tuition CF (federal)"),
            ("donations_cf",         "Donations CF"),
            ("hbp_balance",          "HBP balance"),
            ("llp_balance",          "LLP balance"),
            ("amt_cf",               "AMT carryover"),
            ("itc_cf",               "ITC carryforward"),
            ("tfsa_room",            "TFSA room"),
            ("fhsa_carryforward",    "FHSA carryforward"),
        ]
        for key, label in carry_rows:
            lbl = QLabel(label)
            lbl.setStyleSheet("color: #8b919e; font-size: 10pt;")
            v = QLabel("$0.00")
            v.setAlignment(Qt.AlignmentFlag.AlignRight)
            v.setMinimumWidth(140)
            v.setStyleSheet("color: #c8cdd6; font-size: 10pt;")
            self._carry_labels[key] = v
            self._carry_form.addRow(lbl, v)
        layout.addLayout(self._carry_form)
        layout.addStretch(1)

        self.doc.computed.connect(self._refresh)
        self.doc.filing_changed.connect(self._refresh)
        self.doc.slips_changed.connect(self._refresh)

    def initializePage(self):
        self._refresh()

    def _refresh(self):
        for (form, ln), label in self._labels.items():
            label.setText(f"${self.doc.line(form, ln):,.2f}")
        # Closing balances
        try:
            closing = self.doc.state_out()
        except Exception:
            closing = {}
        for key, label in self._carry_labels.items():
            v = float(closing.get(key, 0) or 0)
            label.setText(f"${v:,.2f}")
        refund = self.doc.line("T1", "48400")
        balance = self.doc.line("T1", "48500")
        if refund > 0:
            self._chip.setVisible(True)
            self._chip.setText("REFUND")
            self._chip.setStyleSheet(
                "background-color: #0f3024; color: #34d399; "
                "font-size: 9pt; font-weight: 700; padding: 4px 10px; "
                "border-radius: 10px; letter-spacing: 0.6px;")
            self._headline.setText(f"${refund:,.2f}")
            self._headline.setStyleSheet(
                "font-size: 36pt; font-weight: 700; color: #34d399; "
                "padding: 6px 0; letter-spacing: -0.5px;")
            self._sub.setText(f"You'll get this refund from CRA after filing  ·  {self.doc.state.year} {self.doc.state.province}")
        elif balance > 0:
            self._chip.setVisible(True)
            self._chip.setText("BALANCE OWING")
            self._chip.setStyleSheet(
                "background-color: #311217; color: #f87171; "
                "font-size: 9pt; font-weight: 700; padding: 4px 10px; "
                "border-radius: 10px; letter-spacing: 0.6px;")
            self._headline.setText(f"${balance:,.2f}")
            self._headline.setStyleSheet(
                "font-size: 36pt; font-weight: 700; color: #f87171; "
                "padding: 6px 0; letter-spacing: -0.5px;")
            self._sub.setText(f"You'll owe this to CRA — payable by April 30  ·  {self.doc.state.year} {self.doc.state.province}")
        else:
            self._chip.setVisible(False)
            self._headline.setText("$0.00")
            self._sub.setText(f"Nothing owed, no refund  ·  {self.doc.state.year} {self.doc.state.province}")
