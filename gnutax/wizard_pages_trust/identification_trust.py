"""Trust wizard — Identification page."""
from __future__ import annotations

from PySide6.QtWidgets import (QFormLayout, QLabel, QLineEdit, QVBoxLayout,
                                QWizardPage)


class IdentificationTrustPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Trust identification")
        self.setSubTitle("Trust name, account number, and trustee mailing address.")

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setHorizontalSpacing(20)
        form.setVerticalSpacing(10)

        self.name = QLineEdit()
        self.name.setText(doc.state.filing.get("trust_name", ""))
        self.name.editingFinished.connect(
            lambda: doc.set_filing("trust_name", self.name.text().strip()))
        form.addRow("Trust name:", self.name)

        self.account_no = QLineEdit()
        self.account_no.setText(doc.state.filing.get("trust_account_number", ""))
        self.account_no.setPlaceholderText("T########")
        self.account_no.editingFinished.connect(
            lambda: doc.set_filing("trust_account_number", self.account_no.text().strip()))
        form.addRow("Trust account number:", self.account_no)

        self.year_end = QLineEdit()
        self.year_end.setText(doc.state.filing.get("trust_year_end", ""))
        self.year_end.setPlaceholderText("YYYY-MM-DD")
        self.year_end.editingFinished.connect(
            lambda: doc.set_filing("trust_year_end", self.year_end.text().strip()))
        form.addRow("Trust year-end:", self.year_end)

        layout.addLayout(form)

        # Trustee/contact
        contact_label = QLabel("Trustee contact (mailing address required)")
        contact_label.setStyleSheet("font-weight: 600; padding-top: 12px;")
        layout.addWidget(contact_label)

        contact_form = QFormLayout()
        contact_form.setHorizontalSpacing(20)
        contact_form.setVerticalSpacing(10)

        self.trustee_name = QLineEdit()
        self.trustee_name.setText(doc.state.filing.get("trustee_name", ""))
        self.trustee_name.editingFinished.connect(
            lambda: doc.set_filing("trustee_name", self.trustee_name.text().strip()))
        contact_form.addRow("Trustee name:", self.trustee_name)

        self.street = QLineEdit()
        self.street.setText(doc.state.filing.get("address_street", ""))
        self.street.editingFinished.connect(
            lambda: doc.set_filing("address_street", self.street.text().strip()))
        contact_form.addRow("Street address:", self.street)

        self.city = QLineEdit()
        self.city.setText(doc.state.filing.get("address_city", ""))
        self.city.editingFinished.connect(
            lambda: doc.set_filing("address_city", self.city.text().strip()))
        contact_form.addRow("City:", self.city)

        self.postal = QLineEdit()
        self.postal.setText(doc.state.filing.get("address_postal", ""))
        self.postal.setPlaceholderText("A1A 1A1")
        self.postal.setMaxLength(7)
        self.postal.editingFinished.connect(
            lambda: doc.set_filing("address_postal", self.postal.text().strip().upper()))
        contact_form.addRow("Postal code:", self.postal)

        layout.addLayout(contact_form)
        layout.addStretch(1)

    def validatePage(self) -> bool:
        required = ["address_street", "address_city", "address_postal"]
        missing = [k for k in required if not (self.doc.state.filing.get(k) or "").strip()]
        if missing:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self, "Address required",
                "A complete mailing address is required to file a T3 return."
            )
            return False
        return True
