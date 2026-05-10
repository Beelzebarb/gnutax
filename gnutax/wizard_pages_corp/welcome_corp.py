"""Corporate wizard — Welcome page."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractSpinBox, QComboBox, QFormLayout,
                                QLabel, QSpinBox, QVBoxLayout, QWizardPage)

PROVINCES = ["ON", "BC", "AB", "QC", "MB", "SK", "NS", "NB", "NL", "PE", "YT", "NT", "NU"]


class WelcomeCorpPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Welcome — Corporate (T2) return")
        self.setSubTitle("Tell us a few basics about the corporation.")

        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        intro = QLabel(
            "<p style='font-size:11pt; line-height:1.5;'>"
            "We'll walk through the corporation's identification, financial "
            "statements, and tax-relevant adjustments. After this, GNUTax "
            "computes federal and provincial tax payable and prepares the T2 form.</p>"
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
        form.addRow("Tax year-end:", self.year_spin)

        self.prov_combo = QComboBox()
        self.prov_combo.addItems(PROVINCES)
        idx = PROVINCES.index(self.doc.state.province) if self.doc.state.province in PROVINCES else 0
        self.prov_combo.setCurrentIndex(idx)
        self.prov_combo.currentTextChanged.connect(self.doc.set_province)
        form.addRow("Province of jurisdiction:", self.prov_combo)

        layout.addLayout(form)

        note = QLabel(
            "<p style='color:#6b7180; font-size:9pt;'>"
            "Quebec corporations file CO-17 with Revenu Québec separately; Alberta "
            "files AT1 with Alberta TRA. We'll handle the federal T2 here.</p>"
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch(1)
