"""Base class for plain-English question pages.

Subclass `QnaSubPage`, override `questions()` to return a list of
(form, line, simple_question, advanced_label, hint) tuples, and the page
auto-renders + wires mode switching.
"""
from __future__ import annotations

from typing import Iterable

from PySide6.QtWidgets import (QFrame, QLabel, QVBoxLayout, QWidget,
                                QWizardPage)

from ..widgets.qna_field import QnaField


class QnaSubPage(QWizardPage):
    """Wizard page with N plain-English question rows."""

    # Subclasses set these
    SIMPLE_TITLE: str = ""
    SIMPLE_SUBTITLE: str = ""
    ADVANCED_TITLE: str = ""
    ADVANCED_SUBTITLE: str = ""

    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self._fields: list[QnaField] = []
        self._sections_built = False

        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        self._layout = layout

        # Optional intro paragraph
        if self.intro_html():
            intro = QLabel(self.intro_html())
            intro.setWordWrap(True)
            intro.setStyleSheet("color: #aab0ba; font-size: 10pt;")
            layout.addWidget(intro)
            sep = QFrame()
            sep.setFixedHeight(1)
            sep.setStyleSheet("background-color: #2a2d35; margin-top: 4px;")
            layout.addWidget(sep)

        # Question rows
        for q in self.questions():
            form, line, simple_q, advanced_l, hint = q
            field = QnaField(doc, form, line, simple_q, advanced_l, hint)
            self._fields.append(field)
            layout.addWidget(field)

        layout.addStretch(1)

        # Apply initial title/labels in simple mode
        self.refresh_mode(self.doc.state.ui.get("wizard_mode", "simple"))

    # -- override these --

    def questions(self) -> Iterable[tuple[str, str, str, str, str]]:
        return []

    def intro_html(self) -> str:
        return ""

    # -- wizard hooks --

    def initializePage(self):
        if not getattr(self, "_mode_signal_wired", False):
            self._mode_signal_wired = True
            wiz = self.wizard()
            if wiz is not None and hasattr(wiz, "mode_changed"):
                wiz.mode_changed.connect(self.refresh_mode)
        self.refresh_mode(self.doc.state.ui.get("wizard_mode", "simple"))

    def refresh_mode(self, mode: str):
        if mode == "advanced":
            self.setTitle(self.ADVANCED_TITLE or self.SIMPLE_TITLE)
            self.setSubTitle(self.ADVANCED_SUBTITLE or self.SIMPLE_SUBTITLE)
        else:
            self.setTitle(self.SIMPLE_TITLE)
            self.setSubTitle(self.SIMPLE_SUBTITLE)
        for f in self._fields:
            f.refresh_mode(mode)
