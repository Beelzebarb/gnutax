"""FilingInfoPanel — basic filer info: year, province, marital status, age, etc."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractSpinBox, QCheckBox, QComboBox,
                                QFormLayout, QSpinBox, QVBoxLayout, QWidget,
                                QLabel)


def _no_arrows(spin: QSpinBox) -> QSpinBox:
    """Suppress the up/down arrow buttons on a spinbox — typing is faster."""
    spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
    return spin


PROVINCES = ["ON", "BC", "AB", "QC", "MB", "SK", "NS", "NB", "NL", "PE", "YT", "NT", "NU"]
MARITAL = ["single", "married", "common_law", "separated", "divorced", "widowed"]


class FilingInfoPanel(QWidget):
    """Top-of-return filer info. Drives jurisdiction → form bundle."""

    def __init__(self, doc, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 18)
        outer.setSpacing(10)

        title = QLabel("Filer information")
        title.setObjectName("sectionTitle")
        outer.addWidget(title)

        sub = QLabel("Year, jurisdiction, and personal status")
        sub.setStyleSheet("color: #6b7180; font-size: 9pt; padding-bottom: 4px;")
        outer.addWidget(sub)

        form = QFormLayout()
        form.setHorizontalSpacing(24)
        form.setVerticalSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        outer.addLayout(form)

        self.year_spin = _no_arrows(QSpinBox())
        self.year_spin.setRange(2018, 2027)
        self.year_spin.setValue(self.doc.state.year)
        self.year_spin.valueChanged.connect(self.doc.set_year)
        form.addRow("Tax year", self.year_spin)

        self.prov_combo = QComboBox()
        self.prov_combo.addItems(PROVINCES)
        idx = PROVINCES.index(self.doc.state.province) if self.doc.state.province in PROVINCES else 0
        self.prov_combo.setCurrentIndex(idx)
        self.prov_combo.currentTextChanged.connect(self.doc.set_province)
        form.addRow("Province (Dec 31)", self.prov_combo)

        self.marital_combo = QComboBox()
        self.marital_combo.addItems(MARITAL)
        cur_marital = self.doc.state.filing.get("marital_status", "single")
        if cur_marital in MARITAL:
            self.marital_combo.setCurrentText(cur_marital)
        self.marital_combo.currentTextChanged.connect(
            lambda v: self.doc.set_filing("marital_status", v))
        form.addRow("Marital status", self.marital_combo)

        self.age_spin = _no_arrows(QSpinBox())
        self.age_spin.setRange(0, 120)
        self.age_spin.setValue(int(self.doc.state.filing.get("age", 30)))
        self.age_spin.valueChanged.connect(lambda v: self.doc.set_filing("age", v))
        form.addRow("Age (Dec 31)", self.age_spin)

        self.spouse_income_spin = _no_arrows(QSpinBox())
        self.spouse_income_spin.setRange(0, 1_000_000)
        self.spouse_income_spin.setSingleStep(1000)
        self.spouse_income_spin.setPrefix("$ ")
        self.spouse_income_spin.setValue(int(self.doc.state.filing.get("spouse_net_income", 0)))
        self.spouse_income_spin.valueChanged.connect(
            lambda v: self.doc.set_filing("spouse_net_income", v))
        form.addRow("Spouse net income", self.spouse_income_spin)

        # Key boolean flags
        self.dtc_check = QCheckBox("Filer holds Disability Tax Credit certificate (T2201)")
        self.dtc_check.setChecked(bool(self.doc.state.filing.get("has_dtc_certificate")))
        self.dtc_check.toggled.connect(
            lambda b: self.doc.set_filing("has_dtc_certificate", b))
        outer.addWidget(self.dtc_check)

        self.elig_dep_check = QCheckBox("Has eligible dependant (line 30400)")
        self.elig_dep_check.setChecked(bool(self.doc.state.filing.get("has_eligible_dependant")))
        self.elig_dep_check.toggled.connect(
            lambda b: self.doc.set_filing("has_eligible_dependant", b))
        outer.addWidget(self.elig_dep_check)

        self.kids_spin = _no_arrows(QSpinBox())
        self.kids_spin.setRange(0, 20)
        self.kids_spin.setValue(int(self.doc.state.filing.get("num_dependants_under_18", 0)))
        self.kids_spin.valueChanged.connect(
            lambda v: self.doc.set_filing("num_dependants_under_18", v))
        form.addRow("Dependants under 18", self.kids_spin)

        outer.addStretch(1)

        self.doc.filing_changed.connect(self._sync_from_doc)

    def _sync_from_doc(self):
        # Block signals to avoid loops
        self.year_spin.blockSignals(True)
        self.year_spin.setValue(self.doc.state.year)
        self.year_spin.blockSignals(False)

        self.prov_combo.blockSignals(True)
        if self.doc.state.province in PROVINCES:
            self.prov_combo.setCurrentText(self.doc.state.province)
        self.prov_combo.blockSignals(False)
