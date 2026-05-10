"""Wizard page: optional supplementary forms + filing-flag toggles.

Houses everything that's NOT a slip and NOT in the main income/credit pages:

  - Schedule 2 spouse credit transfers (5 transferable amounts)
  - T1A loss carryback request
  - T90 Indian Act exempt income
  - YT432 Yukon First Nations tax
  - T2209 federal foreign tax credit (per-country, up to 5)
  - HBP / LLP repayment fields
  - Filing-flag toggles: claim_eligible_dependant_instead, personal_credit_proration,
    is_yt_first_nations + rates

All sections are collapsible; default is collapsed so the page stays uncluttered
for the 95% of filers who don't need any of this.
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QDoubleValidator
from PySide6.QtWidgets import (
    QCheckBox, QFormLayout, QFrame, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QScrollArea, QVBoxLayout, QWidget, QWizardPage,
)


def money_edit(initial: float = 0.0) -> QLineEdit:
    e = QLineEdit()
    e.setMaximumWidth(180)
    e.setAlignment(Qt.AlignmentFlag.AlignRight)
    e.setPlaceholderText("$0.00")
    v = QDoubleValidator(-1e12, 1e12, 2, e)
    v.setNotation(QDoubleValidator.Notation.StandardNotation)
    e.setValidator(v)
    if initial:
        e.setText(f"{initial:.2f}")
    return e


def pct_edit(initial: float = 0.0) -> QLineEdit:
    e = QLineEdit()
    e.setMaximumWidth(80)
    e.setAlignment(Qt.AlignmentFlag.AlignRight)
    e.setPlaceholderText("0.00")
    v = QDoubleValidator(0.0, 1.0, 4, e)
    v.setNotation(QDoubleValidator.Notation.StandardNotation)
    e.setValidator(v)
    if initial:
        e.setText(f"{initial:.4f}")
    return e


def hint_label(text: str) -> QLabel:
    l = QLabel(text)
    l.setWordWrap(True)
    l.setStyleSheet("color: #777; font-size: 10px; padding-top: 2px;")
    return l


class OtherFormsPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Optional supplementary forms")
        self.setSubTitle(
            "Skip if none of these apply. Each section drives a specific CRA form."
        )

        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 6, 8, 6)
        outer.setSpacing(8)

        # Scrollable body so all sections fit on small windows
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setSpacing(12)

        body_layout.addWidget(self._build_filing_flags())
        body_layout.addWidget(self._build_hbp_llp())
        body_layout.addWidget(self._build_schedule_2())
        body_layout.addWidget(self._build_t1a())
        body_layout.addWidget(self._build_t90())
        body_layout.addWidget(self._build_yt432())
        body_layout.addWidget(self._build_t2209())
        body_layout.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

    # ------------------------------------------------------------------
    # Filing-flag toggles
    # ------------------------------------------------------------------
    def _build_filing_flags(self) -> QGroupBox:
        box = QGroupBox("Filing flags")
        form = QFormLayout(box)
        form.setVerticalSpacing(8)

        # claim_eligible_dependant_instead
        chk_dep_instead = QCheckBox("Claim eligible-dependant amount instead of spouse amount (line 30400)")
        chk_dep_instead.setChecked(bool(self.doc.state.filing.get("claim_eligible_dependant_instead")))
        chk_dep_instead.toggled.connect(
            lambda v: self.doc.set_filing("claim_eligible_dependant_instead", bool(v)))
        form.addRow(chk_dep_instead)
        form.addRow(hint_label(
            "ITA s.118(1)(b). Married/common-law filers may claim the eligible-dependant "
            "amount in place of the spouse credit when the dependant is more advantageous."
        ))

        # personal_credit_proration
        prorate_row = QHBoxLayout()
        prorate_edit = money_edit(self.doc.state.filing.get("personal_credit_proration", 1.0) * 1)
        prorate_edit.setText(str(self.doc.state.filing.get("personal_credit_proration", "")))
        prorate_edit.setMaximumWidth(80)
        prorate_edit.setPlaceholderText("1.0")
        prorate_edit.editingFinished.connect(
            lambda: self._set_float_filing("personal_credit_proration", prorate_edit.text(), default=None))
        prorate_row.addWidget(prorate_edit)
        prorate_row.addWidget(hint_label(
            "Newcomer / emigrant / bankruptcy: enter days resident ÷ 365 "
            "(e.g. 0.504 for July 1 arrival). Leave blank for full year."
        ), 1)
        form.addRow("Personal credit proration:", prorate_row)

        # YT First Nations
        chk_yt_fn = QCheckBox("Yukon First Nations citizen on settlement land")
        chk_yt_fn.setChecked(bool(self.doc.state.filing.get("is_yt_first_nations")))
        chk_yt_fn.toggled.connect(
            lambda v: self.doc.set_filing("is_yt_first_nations", bool(v)))
        form.addRow(chk_yt_fn)
        yt_row = QHBoxLayout()
        yt_abate = pct_edit(self.doc.state.filing.get("yt_fn_abatement_rate", 0.75))
        yt_abate.editingFinished.connect(
            lambda: self._set_float_filing("yt_fn_abatement_rate", yt_abate.text(), default=0.75))
        yt_credit = pct_edit(self.doc.state.filing.get("yt_fn_credit_rate", 0.95))
        yt_credit.editingFinished.connect(
            lambda: self._set_float_filing("yt_fn_credit_rate", yt_credit.text(), default=0.95))
        yt_row.addWidget(QLabel("Federal abatement rate:"))
        yt_row.addWidget(yt_abate)
        yt_row.addWidget(QLabel("YT credit rate:"))
        yt_row.addWidget(yt_credit)
        yt_row.addStretch(1)
        form.addRow("FN rates:", yt_row)
        form.addRow(hint_label("Negotiated per First Nation. Defaults: 0.75 / 0.95."))

        return box

    # ------------------------------------------------------------------
    # HBP / LLP
    # ------------------------------------------------------------------
    def _build_hbp_llp(self) -> QGroupBox:
        box = QGroupBox("Home Buyers' Plan / Lifelong Learning Plan repayments")
        form = QFormLayout(box)
        form.setVerticalSpacing(6)
        for key, label in [
            ("hbp_required_repayment", "HBP required repayment this year"),
            ("hbp_designated_this_year", "HBP designated this year (Sch 7)"),
            ("llp_required_repayment", "LLP required repayment this year"),
            ("llp_designated_this_year", "LLP designated this year"),
        ]:
            e = money_edit(self.doc.state.filing.get(key, 0))
            e.editingFinished.connect(
                lambda k=key, ed=e: self._set_float_filing(k, ed.text(), default=0))
            form.addRow(label + ":", e)
        form.addRow(hint_label(
            "If you didn't make the required repayment, the shortfall is included in income (line 12900)."
        ))
        return box

    # ------------------------------------------------------------------
    # Schedule 2 — spouse credit transfers
    # ------------------------------------------------------------------
    def _build_schedule_2(self) -> QGroupBox:
        box = QGroupBox("Schedule 2 — amounts transferred from spouse")
        form = QFormLayout(box)
        form.setVerticalSpacing(6)
        for key, label, hint in [
            ("spouse_age_amount_transfer", "Age amount transfer", "Spouse 65+ unused age credit."),
            ("spouse_pension_amount_transfer", "Pension income amount transfer", "Up to $2,000."),
            ("spouse_disability_amount_transfer", "Disability amount transfer", "If spouse has T2201 on file."),
            ("spouse_caregiver_infirm_transfer", "Caregiver-infirm transfer", "When spouse is dependent due to infirmity."),
            ("spouse_tuition_transfer", "Tuition transfer", "Capped at $5,000 per spouse per year."),
        ]:
            e = money_edit(self.doc.state.filing.get(key, 0))
            e.editingFinished.connect(
                lambda k=key, ed=e: self._set_float_filing(k, ed.text(), default=0))
            form.addRow(label + ":", e)
            form.addRow(hint_label(hint))
        return box

    # ------------------------------------------------------------------
    # T1A loss carryback
    # ------------------------------------------------------------------
    def _build_t1a(self) -> QGroupBox:
        box = QGroupBox("T1A — Request for Loss Carryback")
        form = QFormLayout(box)
        form.setVerticalSpacing(6)
        # T1A is mostly manual entries; we drive via doc.set_manual('T1A', ln)
        rows = [
            ("capital_loss_carryback_year_minus_1", "Capital loss → prior year"),
            ("capital_loss_carryback_year_minus_2", "Capital loss → year minus 2"),
            ("capital_loss_carryback_year_minus_3", "Capital loss → year minus 3"),
            ("noncap_loss_carryback_year_minus_1", "Non-capital loss → prior year"),
            ("noncap_loss_carryback_year_minus_2", "Non-capital loss → year minus 2"),
            ("noncap_loss_carryback_year_minus_3", "Non-capital loss → year minus 3"),
            ("farm_loss_carryback_year_minus_1", "Restricted farm loss → prior year"),
        ]
        for ln, label in rows:
            current = self.doc.manual_value("T1A", ln)
            e = money_edit(float(current) if current else 0)
            e.editingFinished.connect(
                lambda lname=ln, ed=e: self._set_manual_money("T1A", lname, ed.text()))
            form.addRow(label + ":", e)
        form.addRow(hint_label(
            "ITA s.111(1). Triggers CRA reassessment of prior years; doesn't change current return."
        ))
        return box

    # ------------------------------------------------------------------
    # T90 Indian Act exempt income
    # ------------------------------------------------------------------
    def _build_t90(self) -> QGroupBox:
        box = QGroupBox("T90 — Income exempt under the Indian Act")
        form = QFormLayout(box)
        form.setVerticalSpacing(6)
        rows = [
            ("exempt_employment_income", "Exempt employment income"),
            ("exempt_self_employment_income", "Exempt self-employment income"),
            ("exempt_pension_other", "Exempt pension and other income"),
        ]
        for ln, label in rows:
            current = self.doc.manual_value("T90", ln)
            e = money_edit(float(current) if current else 0)
            e.editingFinished.connect(
                lambda lname=ln, ed=e: self._set_manual_money("T90", lname, ed.text()))
            form.addRow(label + ":", e)
        form.addRow(hint_label(
            "ITA s.81(1)(a) + Indian Act s.87. Used for CWB / GST credit eligibility (not taxed)."
        ))
        return box

    # ------------------------------------------------------------------
    # YT432
    # ------------------------------------------------------------------
    def _build_yt432(self) -> QGroupBox:
        box = QGroupBox("YT432 — Yukon First Nations tax (read-only display)")
        form = QFormLayout(box)
        info = QLabel(
            "Computed automatically when the 'Yukon First Nations citizen' filing flag is on. "
            "See the Filing flags section above."
        )
        info.setWordWrap(True)
        info.setStyleSheet("color: #888; font-size: 10pt;")
        form.addRow(info)
        return box

    # ------------------------------------------------------------------
    # T2209 — Federal Foreign Tax Credits (5 country slots)
    # ------------------------------------------------------------------
    def _build_t2209(self) -> QGroupBox:
        box = QGroupBox("T2209 — Federal Foreign Tax Credits (up to 5 countries)")
        form = QFormLayout(box)
        form.setVerticalSpacing(6)
        for i in range(1, 6):
            inc_e = money_edit(self.doc.state.filing.get(f"foreign_income_country_{i}", 0))
            inc_e.editingFinished.connect(
                lambda idx=i, ed=inc_e: self._set_float_filing(
                    f"foreign_income_country_{idx}", ed.text(), default=0))
            tax_e = money_edit(self.doc.state.filing.get(f"foreign_tax_country_{i}", 0))
            tax_e.editingFinished.connect(
                lambda idx=i, ed=tax_e: self._set_float_filing(
                    f"foreign_tax_country_{idx}", ed.text(), default=0))
            biz_chk = QCheckBox("Business income")
            biz_chk.setChecked(bool(self.doc.state.filing.get(f"foreign_business_country_{i}")))
            biz_chk.toggled.connect(
                lambda v, idx=i: self.doc.set_filing(f"foreign_business_country_{idx}", bool(v)))
            row = QHBoxLayout()
            row.addWidget(QLabel("Income:"))
            row.addWidget(inc_e)
            row.addWidget(QLabel("Tax paid:"))
            row.addWidget(tax_e)
            row.addWidget(biz_chk)
            row.addStretch(1)
            wrapper = QWidget()
            wrapper.setLayout(row)
            form.addRow(f"Country {i}:", wrapper)
        form.addRow(hint_label(
            "ITA s.126. Non-business excess is use-it-or-lose-it; business excess carries 10 yrs."
        ))
        return box

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _set_float_filing(self, key: str, text: str, default=0):
        text = (text or "").strip()
        if text == "":
            self.doc.set_filing(key, default if default is not None else 0)
            return
        try:
            self.doc.set_filing(key, float(text))
        except ValueError:
            pass

    def _set_manual_money(self, form: str, line_num: str, text: str):
        text = (text or "").strip()
        if text == "":
            self.doc.set_manual(form, line_num, None)
            return
        try:
            self.doc.set_manual(form, line_num, float(text))
        except ValueError:
            pass
