"""Wizard page 1: Welcome."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractSpinBox, QComboBox, QFormLayout,
                                QLabel, QSpinBox, QVBoxLayout, QWizardPage)

PROVINCES = ["ON", "BC", "AB", "QC", "MB", "SK", "NS", "NB", "NL", "PE", "YT", "NT", "NU"]


class WelcomePage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Welcome to GNUTax")
        self.setSubTitle("Free Canadian tax software — let's prepare your return.")

        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        intro = QLabel(
            "<p style='font-size:11pt; line-height:1.5;'>"
            "GNUTax walks you through your tax return page by page, then "
            "auto-fills the official CRA forms for you to print or upload "
            "to <b>My Account</b>.</p>"
            "<p style='color:#8b919e; font-size:10pt;'>"
            "Have your slips ready (T4, T5, T4A, etc.) and your last year's "
            "Notice of Assessment.</p>")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        form = QFormLayout()
        form.setHorizontalSpacing(20)
        form.setVerticalSpacing(12)

        self.year_spin = QSpinBox()
        self.year_spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.year_spin.setRange(2018, 2027)
        self.year_spin.setValue(self.doc.state.year)
        self.year_spin.valueChanged.connect(self.doc.set_year)
        form.addRow("Tax year:", self.year_spin)

        self.prov_combo = QComboBox()
        self.prov_combo.addItems(PROVINCES)
        idx = PROVINCES.index(self.doc.state.province) if self.doc.state.province in PROVINCES else 0
        self.prov_combo.setCurrentIndex(idx)
        self.prov_combo.currentTextChanged.connect(self.doc.set_province)
        form.addRow("Province (Dec 31):", self.prov_combo)

        layout.addLayout(form)

        note = QLabel(
            "<p style='color:#6b7180; font-size:9pt;'>"
            "Your tax province is where you lived on December 31 of the tax "
            "year. Quebec residents file separately with Revenu Québec for "
            "the provincial portion.</p>")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch(1)
