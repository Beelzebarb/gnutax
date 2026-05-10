"""Trust wizard — Income + allocations to beneficiaries."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QDoubleValidator
from PySide6.QtWidgets import (QFormLayout, QLabel, QLineEdit, QVBoxLayout,
                                QWizardPage)


def money_edit(initial: float = 0.0) -> QLineEdit:
    e = QLineEdit()
    e.setMaximumWidth(220)
    e.setAlignment(Qt.AlignmentFlag.AlignRight)
    e.setPlaceholderText("$0.00")
    v = QDoubleValidator(-1e15, 1e15, 2, e)
    v.setNotation(QDoubleValidator.Notation.StandardNotation)
    e.setValidator(v)
    if initial:
        e.setText(f"{initial:.2f}")
    return e


class IncomeTrustPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Trust income and allocations")
        self.setSubTitle("Income earned by the trust + amounts paid/payable to beneficiaries.")

        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        intro = QLabel(
            "<p style='font-size:11pt; line-height:1.5;'>"
            "Income that's <b>allocated</b> to beneficiaries is taxed in their hands "
            "(not the trust). Income <b>retained</b> by the trust is taxed at the "
            "trust level — flat 33% for most trust types, graduated for GREs/QDTs.</p>"
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        # Income
        inc_header = QLabel("Trust income (this year)")
        inc_header.setStyleSheet("font-weight: 600; color: #aab1bd; padding-top: 6px;")
        layout.addWidget(inc_header)

        inc_form = QFormLayout()
        inc_form.setHorizontalSpacing(20)
        inc_form.setVerticalSpacing(8)

        for line, label, q in [
            ("01", "Taxable capital gains",       "Taxable capital gains (50% of net cap gain)"),
            ("02", "Pension income",               "Pension/annuity income"),
            ("03", "Taxable Cdn dividends",        "Dividends from Canadian companies"),
            ("06", "Other investment income",      "Interest income"),
            ("07", "Business income",              "Business income (if active business)"),
            ("08", "Net rental income",            "Net rental income"),
            ("10", "Other income",                 "Other income"),
        ]:
            edit = money_edit(self._get_t3(line))
            edit.editingFinished.connect(
                lambda l=line, e=edit: self._set_t3(l, e.text()))
            inc_form.addRow(q + ":", edit)

        layout.addLayout(inc_form)

        # Allocations
        alloc_header = QLabel("Amounts paid or payable to beneficiaries")
        alloc_header.setStyleSheet("font-weight: 600; color: #aab1bd; padding-top: 12px;")
        layout.addWidget(alloc_header)

        alloc_form = QFormLayout()
        alloc_form.setHorizontalSpacing(20)
        alloc_form.setVerticalSpacing(8)

        for key, q in [
            ("allocated_capital_gains",  "Capital gains allocated to beneficiaries"),
            ("allocated_dividends",      "Dividends allocated to beneficiaries"),
            ("allocated_pension",        "Pension allocated to beneficiaries"),
            ("allocated_other",          "Other income allocated to beneficiaries"),
        ]:
            edit = money_edit(self._get_sch9(key))
            edit.editingFinished.connect(
                lambda k=key, e=edit: self._set_sch9(k, e.text()))
            alloc_form.addRow(q + ":", edit)

        layout.addLayout(alloc_form)
        layout.addStretch(1)

    def _get_t3(self, line: str) -> float:
        return float((self.doc.state.manual.get("T3", {}) or {}).get(line, 0) or 0)

    def _set_t3(self, line: str, text: str):
        text = (text or "").strip().replace(",", "").replace("$", "")
        if text == "":
            self.doc.set_manual("T3", line, None)
        else:
            try:
                self.doc.set_manual("T3", line, float(text))
            except ValueError:
                pass

    def _get_sch9(self, key: str) -> float:
        return float((self.doc.state.manual.get("T3_SCHEDULE_9", {}) or {}).get(key, 0) or 0)

    def _set_sch9(self, key: str, text: str):
        text = (text or "").strip().replace(",", "").replace("$", "")
        if text == "":
            self.doc.set_manual("T3_SCHEDULE_9", key, None)
        else:
            try:
                self.doc.set_manual("T3_SCHEDULE_9", key, float(text))
            except ValueError:
                pass
