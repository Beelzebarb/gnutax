"""Corporate wizard — Identification page (corp name, BN, address, type)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QLabel,
                                QLineEdit, QVBoxLayout, QWizardPage)

CORP_TYPES = ["CCPC", "PUBLIC", "OTHER", "NON_RESIDENT", "PSB", "CREDIT_UNION"]


class IdentificationCorpPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Corporation identification")
        self.setSubTitle("Who is filing? Address is required for any T2 submission.")

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setHorizontalSpacing(20)
        form.setVerticalSpacing(10)

        self.name = QLineEdit()
        self.name.setText(doc.state.filing.get("corporation_name", ""))
        self.name.editingFinished.connect(
            lambda: doc.set_filing("corporation_name", self.name.text().strip()))
        form.addRow("Corporation name:", self.name)

        self.bn = QLineEdit()
        self.bn.setText(doc.state.filing.get("business_number", ""))
        self.bn.setPlaceholderText("123456789RC0001")
        self.bn.editingFinished.connect(
            lambda: doc.set_filing("business_number", self.bn.text().strip()))
        form.addRow("Business number (BN):", self.bn)

        self.incorp_date = QLineEdit()
        self.incorp_date.setText(doc.state.filing.get("incorporation_date", ""))
        self.incorp_date.setPlaceholderText("YYYY-MM-DD")
        self.incorp_date.editingFinished.connect(
            lambda: doc.set_filing("incorporation_date", self.incorp_date.text().strip()))
        form.addRow("Date of incorporation:", self.incorp_date)

        self.year_end = QLineEdit()
        self.year_end.setText(doc.state.filing.get("tax_year_end", ""))
        self.year_end.setPlaceholderText("YYYY-MM-DD")
        self.year_end.editingFinished.connect(
            lambda: doc.set_filing("tax_year_end", self.year_end.text().strip()))
        form.addRow("Tax year-end:", self.year_end)

        self.corp_type = QComboBox()
        self.corp_type.addItems(CORP_TYPES)
        cur = doc.state.filing.get("corporation_type", "CCPC")
        if cur in CORP_TYPES:
            self.corp_type.setCurrentText(cur)
        self.corp_type.currentTextChanged.connect(
            lambda v: doc.set_filing("corporation_type", v))
        form.addRow("Corporation type:", self.corp_type)

        layout.addLayout(form)

        # Address (required)
        addr_label = QLabel("Mailing address (required for any T2 submission)")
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

        layout.addLayout(addr_form)

        # Flags
        flags_label = QLabel("Special flags")
        flags_label.setStyleSheet("font-weight: 600; padding-top: 12px;")
        layout.addWidget(flags_label)

        self.psb_check = QCheckBox("This is a personal services business (s.123.5)")
        self.psb_check.setChecked(bool(doc.state.filing.get("is_personal_services_business")))
        self.psb_check.toggled.connect(
            lambda v: doc.set_filing("is_personal_services_business", v))
        layout.addWidget(self.psb_check)

        self.assoc_check = QCheckBox("Has associated corporations (Schedule 23 allocation needed)")
        self.assoc_check.setChecked(bool(doc.state.filing.get("has_associated_corps")))
        self.assoc_check.toggled.connect(
            lambda v: doc.set_filing("has_associated_corps", v))
        layout.addWidget(self.assoc_check)

        layout.addStretch(1)

    def validatePage(self) -> bool:
        # Address is required for submission — block advance if missing
        required = ["address_street", "address_city", "address_postal"]
        missing = [k for k in required if not (self.doc.state.filing.get(k) or "").strip()]
        if missing:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self, "Address required",
                "A complete mailing address is required to file a T2 return. "
                "Please fill in: " + ", ".join(missing).replace("address_", "")
            )
            return False
        return True
