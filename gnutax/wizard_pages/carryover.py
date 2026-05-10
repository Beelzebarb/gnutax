"""Wizard page: prior-year balances (multi-year carryover state).

Optional. If a filer skips this page (first time using GNUTax), all
balances default to $0 and the engine treats this as a fresh start.

The most efficient flow is to load a prior-year .gnutax file — that
reads the saved return, runs it through the engine to compute closing
balances, and seeds them into this year's state_in.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWizardPage

from ..widgets.carryover_panel import CarryoverPanel


class CarryoverPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Prior-year balances")
        self.setSubTitle(
            "Optional — enter what was on last year's NOA, or load a prior-year "
            ".gnutax file. Skip if this is your first GNUTax return."
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        self.panel = CarryoverPanel(doc)
        layout.addWidget(self.panel, 1)

        footer = QLabel(
            "These balances drive RRSP room, loss carryforward, HBP repayments, "
            "and other multi-year amounts. After you finish your return, GNUTax "
            "saves the closing balances so next year's return picks them up "
            "automatically."
        )
        footer.setWordWrap(True)
        footer.setStyleSheet("color: #888; font-size: 11px;")
        layout.addWidget(footer)
