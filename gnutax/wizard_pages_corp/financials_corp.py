"""Corporate wizard — Financial statement entry (Sch 125 + Sch 1 inputs)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QDoubleValidator
from PySide6.QtWidgets import (QFormLayout, QLabel, QLineEdit, QVBoxLayout,
                                QWizardPage, QFrame)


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


class FinancialsCorpPage(QWizardPage):
    """Plain-English financial-statement entry. Maps to Sch 125 + Sch 1 lines.

    Simple mode asks "How much did the business make in revenue?"
    Advanced mode would show GIFI codes (8000-8089 etc.) — handled by mode toggle.
    """

    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Business income and expenses")
        self.setSubTitle("Plain numbers from your books — we'll handle the tax math.")

        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        intro = QLabel(
            "<p style='font-size:11pt; line-height:1.5;'>"
            "Enter what came in and what went out for the tax year. We map these "
            "to Schedule 125 (income statement) and add tax-only adjustments via "
            "Schedule 1.</p>"
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        # ---- REVENUE ----
        rev_header = QLabel("Revenue (what came in)")
        rev_header.setStyleSheet("font-weight: 600; color: #aab1bd; padding-top: 6px;")
        layout.addWidget(rev_header)

        rev_form = QFormLayout()
        rev_form.setHorizontalSpacing(20)
        rev_form.setVerticalSpacing(8)

        self._sch125_fields = {}
        for key, label, simple_q in [
            ("sales_revenue", "Sales/services revenue", "Sales of products or services"),
            ("other_operating_revenue", "Other operating revenue", "Other revenue from operations"),
            ("non_operating_revenue", "Investment / interest income", "Interest, dividends, other passive income"),
        ]:
            edit = money_edit(self._get_sch125(key))
            edit.editingFinished.connect(
                lambda k=key, e=edit: self._set_sch125(k, e.text()))
            self._sch125_fields[key] = edit
            rev_form.addRow(simple_q + ":", edit)

        layout.addLayout(rev_form)

        # ---- EXPENSES ----
        exp_header = QLabel("Expenses (what went out)")
        exp_header.setStyleSheet("font-weight: 600; color: #aab1bd; padding-top: 12px;")
        layout.addWidget(exp_header)

        exp_form = QFormLayout()
        exp_form.setHorizontalSpacing(20)
        exp_form.setVerticalSpacing(8)

        for key, label, simple_q in [
            ("cogs_materials", "Cost of materials sold", "Cost of goods/materials used"),
            ("cogs_labour", "Production labour", "Wages directly tied to production"),
            ("salaries_wages", "Office/admin salaries", "Office and administrative wages"),
            ("rent_occupancy", "Rent / occupancy", "Rent or occupancy costs"),
            ("amortization_depreciation", "Depreciation per books", "Depreciation/amortization (we replace with tax CCA later)"),
            ("interest_expense", "Interest expense", "Interest paid on loans/debt"),
            ("professional_fees", "Professional fees", "Accounting, legal, consulting fees"),
            ("meals_entertainment_total", "Meals & entertainment", "Meals & entertainment (50% deductible)"),
            ("charitable_donations_per_books", "Charitable donations", "Donations made (Schedule 2)"),
            ("other_opex", "Other operating expenses", "Anything else"),
        ]:
            edit = money_edit(self._get_sch125(key))
            edit.editingFinished.connect(
                lambda k=key, e=edit: self._set_sch125(k, e.text()))
            self._sch125_fields[key] = edit
            exp_form.addRow(simple_q + ":", edit)

        layout.addLayout(exp_form)

        # ---- Sch 1 quick adjustments ----
        sch1_header = QLabel("Tax-only adjustments")
        sch1_header.setStyleSheet("font-weight: 600; color: #aab1bd; padding-top: 12px;")
        layout.addWidget(sch1_header)

        sch1_form = QFormLayout()
        sch1_form.setHorizontalSpacing(20)
        sch1_form.setVerticalSpacing(8)

        # Provision for taxes (always a Sch 1 add-back)
        self._sch1_tax_prov = money_edit(self._get_sch1("addback_provision_for_taxes"))
        self._sch1_tax_prov.editingFinished.connect(
            lambda: self._set_sch1("addback_provision_for_taxes", self._sch1_tax_prov.text()))
        sch1_form.addRow("Income tax expense per books:", self._sch1_tax_prov)

        layout.addLayout(sch1_form)
        layout.addStretch(1)

    # Helpers
    def _get_sch125(self, key: str) -> float:
        return float((self.doc.state.manual.get("T2_SCHEDULE_125", {}) or {}).get(key, 0) or 0)

    def _set_sch125(self, key: str, text: str):
        text = (text or "").strip().replace(",", "").replace("$", "")
        if text == "":
            self.doc.set_manual("T2_SCHEDULE_125", key, None)
        else:
            try:
                self.doc.set_manual("T2_SCHEDULE_125", key, float(text))
            except ValueError:
                pass

    def _get_sch1(self, key: str) -> float:
        return float((self.doc.state.manual.get("T2_SCHEDULE_1", {}) or {}).get(key, 0) or 0)

    def _set_sch1(self, key: str, text: str):
        text = (text or "").strip().replace(",", "").replace("$", "")
        if text == "":
            self.doc.set_manual("T2_SCHEDULE_1", key, None)
        else:
            try:
                self.doc.set_manual("T2_SCHEDULE_1", key, float(text))
            except ValueError:
                pass
