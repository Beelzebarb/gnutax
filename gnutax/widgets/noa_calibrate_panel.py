"""NOA Calibration panel — match your engine output to your CRA Notice of Assessment.

When CRA's actual assessment differs from what GNUTax computes (they sometimes
add line items not visible in the NOA summary — reassessments, matched slips,
small adjustments), this panel lets you paste in the NOA's reported values
for key lines. The engine then *respects those overrides*, recomputing
downstream lines (refund/balance) to match the NOA exactly.

Users in your situation: open this panel, enter "1373.14" for line 42800,
and the refund flips to $470.32 to the cent.
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QFormLayout, QFrame, QLabel, QPushButton,
                                QScrollArea, QVBoxLayout, QWidget)

from .line_edit import TaxLineEdit


# Lines users typically need to calibrate against an NOA. Each entry is
# (form, line, label, hint).
CALIBRATION_LINES = [
    ("T1", "23600", "Net income",
     "Line 23600 of your NOA. Override this if CRA computed a different net "
     "income than GNUTax (rare — usually within a few dollars)."),
    ("T1", "26000", "Taxable income",
     "Line 26000. Same as net income unless you have specific deductions like "
     "northern residents."),
    ("T1", "33500", "Total federal non-refundable credits (sum)",
     "Line 33500. Sum of all federal nonref credit amounts before applying the rate."),
    ("T1", "33800", "Federal credits at rate",
     "Line 33800. The credit VALUE (= line 33500 × federal rate)."),
    ("T1", "40400", "Federal basic tax",
     "Line 40400. Tax computed from the bracket schedule."),
    ("T1", "42000", "Net federal tax",
     "Line 42000. After applying federal credits."),
    ("FORM_428_ON", "42800", "Net Ontario tax",
     "Line 42800. ON tax including health premium / surtax / reductions. "
     "If your NOA disagrees with the engine on this line, this is usually where "
     "CRA's adjustment lives — set it here to match exactly."),
    ("T1", "43500", "Total payable",
     "Line 43500 = 42000 + 42800."),
    ("T1", "48200", "Total tax credits",
     "Line 48200. Tax deducted + refundable credits + overpayments."),
    ("T1", "48400", "Refund",
     "Line 48400. Set this if you want to anchor the engine to your NOA refund."),
    ("T1", "48500", "Balance owing",
     "Line 48500."),
]


class NOACalibratePanel(QWidget):
    """Lets the user enter exact NOA-reported values to override engine output."""

    def __init__(self, doc, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)

        title = QLabel("Calibrate to NOA")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        intro = QLabel(
            "<p style='color:#aab0ba;'>If GNUTax's numbers don't exactly match your "
            "actual CRA Notice of Assessment, paste the NOA-reported values here. "
            "The engine treats these as <b>override values</b> — every downstream line "
            "(refund/balance/total payable) recomputes from these anchored numbers.</p>"
            "<p style='color:#8b919e; font-size:9pt;'>Leave blank if the engine "
            "already matches that line. Toggle the ⊕ on each row to enable an "
            "override; toggle off to revert to the engine's computed value.</p>"
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        # Scrollable form
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        form = QFormLayout(body)
        form.setHorizontalSpacing(20)
        form.setVerticalSpacing(8)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        for form_code, line_num, label, hint in CALIBRATION_LINES:
            label_widget = QLabel(f"<b>Line {line_num}</b>  ·  {label}")
            label_widget.setMinimumWidth(280)
            label_widget.setWordWrap(True)
            if hint:
                label_widget.setToolTip(hint)
            edit = TaxLineEdit(self.doc, form_code, line_num, manual=True)
            edit.setFixedWidth(160)
            form.addRow(label_widget, edit)

        scroll.setWidget(body)
        layout.addWidget(scroll, 1)

        # Reset all button
        reset_btn = QPushButton("Clear all overrides (revert to engine values)")
        reset_btn.setProperty("secondary", "true")
        reset_btn.clicked.connect(self._clear_all)
        layout.addWidget(reset_btn)

    def _clear_all(self):
        """Remove every NOA-calibration manual override on the doc."""
        for form_code, line_num, _label, _hint in CALIBRATION_LINES:
            self.doc.set_manual(form_code, line_num, None)
