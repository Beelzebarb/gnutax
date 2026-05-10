"""Wizard page 2: Personal info."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractSpinBox, QCheckBox, QComboBox,
                                QFormLayout, QLabel, QLineEdit, QSpinBox,
                                QVBoxLayout, QWizardPage)


def _bare(spin: QSpinBox) -> QSpinBox:
    spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
    return spin

MARITAL = ["single", "married", "common_law", "separated", "divorced", "widowed"]


class PersonalPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Personal information")
        self.setSubTitle("Your name, status, and key flags. We use these to gate the right credits.")

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setHorizontalSpacing(20)
        form.setVerticalSpacing(10)

        self.first = QLineEdit()
        self.first.setText(doc.state.filing.get("first_name", ""))
        self.first.editingFinished.connect(
            lambda: doc.set_filing("first_name", self.first.text().strip()))
        form.addRow("First name:", self.first)

        self.last = QLineEdit()
        self.last.setText(doc.state.filing.get("last_name", ""))
        self.last.editingFinished.connect(
            lambda: doc.set_filing("last_name", self.last.text().strip()))
        form.addRow("Last name:", self.last)

        self.sin = QLineEdit()
        self.sin.setText(doc.state.filing.get("sin", ""))
        self.sin.setMaxLength(11)
        self.sin.setPlaceholderText("123 456 789")
        self.sin.editingFinished.connect(
            lambda: doc.set_filing("sin", self.sin.text().strip()))
        form.addRow("SIN:", self.sin)

        self.dob = QLineEdit()
        self.dob.setText(doc.state.filing.get("dob", ""))
        self.dob.setPlaceholderText("YYYY-MM-DD")
        self.dob.editingFinished.connect(
            lambda: doc.set_filing("dob", self.dob.text().strip()))
        form.addRow("Date of birth:", self.dob)

        self.age = _bare(QSpinBox())
        self.age.setRange(0, 120)
        self.age.setValue(int(doc.state.filing.get("age", 30)))
        self.age.valueChanged.connect(lambda v: doc.set_filing("age", v))
        form.addRow("Age (Dec 31):", self.age)

        self.marital = QComboBox()
        self.marital.addItems(MARITAL)
        cur = doc.state.filing.get("marital_status", "single")
        if cur in MARITAL:
            self.marital.setCurrentText(cur)
        self.marital.currentTextChanged.connect(
            lambda v: doc.set_filing("marital_status", v))
        form.addRow("Marital status:", self.marital)

        self.spouse_inc = _bare(QSpinBox())
        self.spouse_inc.setRange(0, 1_000_000)
        self.spouse_inc.setSingleStep(1000)
        self.spouse_inc.setPrefix("$ ")
        self.spouse_inc.setValue(int(doc.state.filing.get("spouse_net_income", 0)))
        self.spouse_inc.valueChanged.connect(
            lambda v: doc.set_filing("spouse_net_income", v))
        form.addRow("Spouse net income:", self.spouse_inc)

        self.kids = _bare(QSpinBox())
        self.kids.setRange(0, 20)
        self.kids.setValue(int(doc.state.filing.get("num_dependants_under_18", 0)))
        self.kids.valueChanged.connect(
            lambda v: doc.set_filing("num_dependants_under_18", v))
        form.addRow("Dependants under 18:", self.kids)

        layout.addLayout(form)

        # Address — required for any T1 submission
        addr_label = QLabel("Mailing address (required to submit a return)")
        addr_label.setStyleSheet("font-weight: 600; padding-top: 12px;")
        layout.addWidget(addr_label)

        addr_form = QFormLayout()
        addr_form.setHorizontalSpacing(20)
        addr_form.setVerticalSpacing(10)

        self.street = QLineEdit()
        self.street.setText(doc.state.filing.get("address_street", ""))
        self.street.editingFinished.connect(
            lambda: doc.set_filing("address_street", self.street.text().strip()))
        addr_form.addRow("Street address:", self.street)

        self.apt = QLineEdit()
        self.apt.setText(doc.state.filing.get("address_apt", ""))
        self.apt.setPlaceholderText("Apt/Unit (optional)")
        self.apt.editingFinished.connect(
            lambda: doc.set_filing("address_apt", self.apt.text().strip()))
        addr_form.addRow("Apt / unit:", self.apt)

        self.city = QLineEdit()
        self.city.setText(doc.state.filing.get("address_city", ""))
        self.city.editingFinished.connect(
            lambda: doc.set_filing("address_city", self.city.text().strip()))
        addr_form.addRow("City:", self.city)

        self.postal = QLineEdit()
        self.postal.setText(doc.state.filing.get("address_postal", ""))
        self.postal.setPlaceholderText("A1A 1A1")
        self.postal.setMaxLength(7)
        self.postal.editingFinished.connect(
            lambda: doc.set_filing("address_postal", self.postal.text().strip().upper()))
        addr_form.addRow("Postal code:", self.postal)

        self.phone = QLineEdit()
        self.phone.setText(doc.state.filing.get("phone_number", ""))
        self.phone.setPlaceholderText("(555) 123-4567 (optional)")
        self.phone.editingFinished.connect(
            lambda: doc.set_filing("phone_number", self.phone.text().strip()))
        addr_form.addRow("Phone:", self.phone)

        layout.addLayout(addr_form)

        # Flag checkboxes — labels switch between simple/advanced based on doc.state.ui
        flags_label = QLabel("Does any of this apply to you?")
        flags_label.setStyleSheet("font-weight: 600; padding-top: 12px;")
        layout.addWidget(flags_label)

        # Build flag checkboxes — text gets refreshed on mode change
        self.dtc = QCheckBox()
        self.dtc.setChecked(bool(doc.state.filing.get("has_dtc_certificate")))
        self.dtc.toggled.connect(lambda b: doc.set_filing("has_dtc_certificate", b))
        layout.addWidget(self.dtc)

        self.elig_dep = QCheckBox()
        self.elig_dep.setChecked(bool(doc.state.filing.get("has_eligible_dependant")))
        self.elig_dep.toggled.connect(lambda b: doc.set_filing("has_eligible_dependant", b))
        layout.addWidget(self.elig_dep)

        self.dtc_dep = QCheckBox()
        self.dtc_dep.setChecked(bool(doc.state.filing.get("has_dtc_dependant")))
        self.dtc_dep.toggled.connect(lambda b: doc.set_filing("has_dtc_dependant", b))
        layout.addWidget(self.dtc_dep)

        # Apply initial labels (and listen for mode changes via wizard signal)
        self.refresh_mode(doc.state.ui.get("wizard_mode", "simple"))

        layout.addStretch(1)

    def refresh_mode(self, mode: str):
        """Re-label inputs when wizard simple/advanced mode changes."""
        def lbl(simple_text, advanced_text):
            return advanced_text if mode == "advanced" else simple_text
        self.dtc.setText(lbl(
            "I have a Disability Tax Credit certificate from CRA",
            "Disability Tax Credit certificate (T2201) — line 31600"))
        self.elig_dep.setText(lbl(
            "I'm a single parent or caregiver claiming a dependant amount",
            "Eligible dependant amount — line 30400"))
        self.dtc_dep.setText(lbl(
            "Someone I care for has a Disability Tax Credit certificate",
            "DTC-eligible dependant transfer — line 31800"))

    def initializePage(self):
        # Connect to wizard's mode_changed signal once
        if not hasattr(self, "_mode_signal_wired"):
            self._mode_signal_wired = True
            wiz = self.wizard()
            if wiz is not None and hasattr(wiz, "mode_changed"):
                wiz.mode_changed.connect(self.refresh_mode)
        # Apply current mode in case it changed while away
        self.refresh_mode(self.doc.state.ui.get("wizard_mode", "simple"))

    def validatePage(self) -> bool:
        """Block advance if address is incomplete."""
        required = ["address_street", "address_city", "address_postal"]
        missing = [k.replace("address_", "") for k in required
                   if not (self.doc.state.filing.get(k) or "").strip()]
        if missing:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self, "Address required",
                f"A complete mailing address is required to file a tax return. "
                f"Please fill in: {', '.join(missing)}."
            )
            return False
        return True
