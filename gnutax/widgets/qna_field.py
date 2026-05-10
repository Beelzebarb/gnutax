"""QnaField — a plain-English question + hint + input row.

Used by the deductions/credits wizard sub-pages so non-accountants don't
have to decode line numbers. In Simple mode the user sees:

    Did you contribute to an RRSP this year?
    Includes contributions in the first 60 days of next year.
    [ Amount $ ____________________________ ]

In Advanced mode the same field shows:

    RRSP deduction — line 20800
    Includes contributions in the first 60 days of next year.
    [ Amount $ ____________________________ ]

Each field binds to a single (form, line) on the doc as a manual entry.
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout,
                                QWidget)

from .line_edit import TaxLineEdit


class QnaField(QWidget):
    """One question with a money input. Switches labels on mode change."""

    def __init__(self,
                 doc,
                 form: str,
                 line_num: str,
                 simple_question: str,
                 advanced_label: str,
                 hint: str = "",
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc
        self.form = form
        self.line_num = line_num
        self.simple_question = simple_question
        self.advanced_label = advanced_label
        self.hint_text = hint

        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                            QSizePolicy.Policy.Preferred)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 6, 0, 6)
        outer.setSpacing(4)

        self._question = QLabel()
        self._question.setWordWrap(True)
        self._question.setStyleSheet(
            "color: #cdd6f4; font-size: 10.5pt; font-weight: 500;")
        outer.addWidget(self._question)

        if hint:
            self._hint = QLabel(hint)
            self._hint.setWordWrap(True)
            self._hint.setStyleSheet(
                "color: #8b919e; font-size: 9pt; padding-bottom: 2px;")
            outer.addWidget(self._hint)
        else:
            self._hint = None

        # Input row: "Amount" label + money field
        input_row = QHBoxLayout()
        input_row.setSpacing(10)
        amount_label = QLabel("Amount:")
        amount_label.setStyleSheet("color: #aab1bd; font-size: 9.5pt;")
        amount_label.setFixedWidth(70)
        input_row.addWidget(amount_label)

        self.edit = TaxLineEdit(doc, form, line_num, manual=True)
        self.edit.setPlaceholderText("$0.00 — leave blank if not applicable")
        self.edit.setMinimumWidth(220)
        input_row.addWidget(self.edit)

        # "Show math" button — visible at all times so the explainer is
        # discoverable. Was previously gated on advanced mode but that hid
        # the feature from anyone who didn't know to flip the toggle first.
        from .explain_button import ExplainButton
        self._explain_btn = ExplainButton(doc, form, line_num)
        input_row.addWidget(self._explain_btn)
        input_row.addStretch(1)

        outer.addLayout(input_row)

        # Apply initial label
        self._apply_mode("simple")

    # ----- mode switching -----

    def refresh_mode(self, mode: str):
        self._apply_mode(mode)

    def _apply_mode(self, mode: str):
        if mode == "advanced":
            self._question.setText(self.advanced_label)
        else:
            self._question.setText(self.simple_question)
        # explain button is always visible — see __init__ comment
