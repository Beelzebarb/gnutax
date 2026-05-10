"""Wizard final page."""
from __future__ import annotations

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWizardPage


class DonePage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("All done")
        self.setSubTitle("Your forms are ready.")

        layout = QVBoxLayout(self)
        msg = QLabel(
            "<p style='font-size:11pt;'>Great job. Your filled CRA PDFs are saved "
            "in the <b>filled-returns</b> folder under your user data directory.</p>"
            "<p>From here you can:</p>"
            "<ul>"
            "<li>Open the PDFs in any reader to review and adjust before submission.</li>"
            "<li><b>File via CRA My Account</b> — log in, go to <i>Tax returns</i> → "
            "<i>Submit documents</i>, and upload the filled PDFs.</li>"
            "<li><b>Mail them in</b> — print and send to your local CRA tax centre.</li>"
            "<li>Use <b>File → Save</b> in the main window to keep the return as a "
            "<b>.gnutax</b> file you can revise later.</li>"
            "</ul>"
            "<p style='color:#8b919e; font-size:9pt;'>GNUTax fills your forms but doesn't "
            "transmit them — direct NETFILE submission uses an encrypted wire protocol "
            "that requires CRA software certification (a multi-year vendor process). "
            "Once we're certified, that step becomes one more click.</p>"
        )
        msg.setWordWrap(True)
        layout.addWidget(msg)
        layout.addStretch(1)
