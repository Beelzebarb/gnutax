"""Trust wizard — Welcome."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractSpinBox, QComboBox, QFormLayout, QLabel,
                                QSpinBox, QVBoxLayout, QWizardPage)

PROVINCES = ["ON", "BC", "AB", "QC", "MB", "SK", "NS", "NB", "NL", "PE", "YT", "NT", "NU"]

TRUST_TYPES = [
    ("1", "Inter vivos trust"),
    ("2", "Graduated Rate Estate (testamentary, first 36 months)"),
    ("3", "Other testamentary trust"),
    ("4", "Qualified Disability Trust"),
    ("5", "Spousal/common-law partner trust"),
    ("6", "Alter ego / joint partner trust"),
    ("7", "Unit trust"),
    ("8", "Communal organization trust"),
]


class WelcomeTrustPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Welcome — Trust (T3) return")
        self.setSubTitle("Tell us about the trust.")

        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        intro = QLabel(
            "<p style='font-size:11pt; line-height:1.5;'>"
            "We'll walk through the trust's identification, income, allocations "
            "to beneficiaries, and tax. Each trust type has different tax rates: "
            "graduated for GRE/QDT, flat 33% for the rest.</p>"
        )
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
        form.addRow("Province where trust resides:", self.prov_combo)

        self.trust_type = QComboBox()
        for code, label in TRUST_TYPES:
            self.trust_type.addItem(f"{code} — {label}", code)
        cur = str(doc.state.manual.get("T3", {}).get("trust_type", "1"))
        for i in range(self.trust_type.count()):
            if self.trust_type.itemData(i) == cur:
                self.trust_type.setCurrentIndex(i)
                break
        self.trust_type.currentIndexChanged.connect(self._set_trust_type)
        form.addRow("Trust type:", self.trust_type)

        layout.addLayout(form)
        layout.addStretch(1)

    def _set_trust_type(self, idx: int):
        code = self.trust_type.itemData(idx)
        self.doc.set_manual("T3", "trust_type", int(code))
