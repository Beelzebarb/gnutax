"""Wizard page: Provincial benefits (jurisdiction-aware).

Shows OTB/OEPTC/NOEC/OSTC for ON, BC479 credits for BC, MB479 for MB, etc.
"""
from __future__ import annotations

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWizardPage

from ..widgets.benefits_panel import BenefitsPanel


class BenefitsPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Provincial benefits")
        self.setSubTitle("Refundable credits for your province — Trillium, BC479, MB479, etc.")

        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        intro = QLabel(
            "<p>These are <b>refundable</b> credits — they're paid to you separately "
            "from your federal tax refund, often monthly the following year. The "
            "fields you see here change based on your province.</p>"
            "<p style='color:#8b919e;'>Just answer a few questions about your year "
            "(rent paid, dependants, etc.) — GNUTax computes every refundable benefit "
            "for you, no online calculator needed.</p>"
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self.panel = BenefitsPanel(doc)
        layout.addWidget(self.panel, 1)
