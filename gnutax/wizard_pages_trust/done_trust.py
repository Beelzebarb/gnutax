"""Trust wizard — Done page."""
from __future__ import annotations

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWizardPage


class DoneTrustPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Done!")
        self.setSubTitle("Your T3 return is ready.")

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        msg = QLabel(
            "<p style='font-size:11pt; line-height:1.6;'>"
            "GNUTax will now open the main workspace where you can:</p>"
            "<ul style='font-size:11pt; line-height:1.6;'>"
            "<li>Review every line of the T3 return</li>"
            "<li>Add schedules (capital gains, CCA, allocations)</li>"
            "<li>Save the return to disk</li>"
            "<li>Auto-fill the official CRA T3 PDF</li>"
            "</ul>"
        )
        msg.setWordWrap(True)
        layout.addWidget(msg)
        layout.addStretch(1)
