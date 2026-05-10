"""ExplainButton — a small "🔍 Show math" button + dialog wrapper.

Drop-in for tax-line widgets so users can pop open an explainer for any
computed line. When clicked, instantiates a `LineExplainerDialog` (modal,
resizable) showing the LineExplainerPanel for the bound (form, line).

Use:
    btn = ExplainButton(doc, form="FORM_428_ON", line_num="on_ben_oeptc")
    layout.addWidget(btn)
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (QDialog, QPushButton, QVBoxLayout, QWidget,
                                QHBoxLayout, QLabel)

from .line_explainer import LineExplainerPanel


class LineExplainerDialog(QDialog):
    """Modal-ish dialog that hosts a LineExplainerPanel for one line."""

    def __init__(self, doc, form: str, line_num,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc
        self.setWindowTitle(f"Calculation breakdown — {form}.{line_num}")
        self.setModal(False)   # non-modal: user can keep working
        self.resize(900, 700)

        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        self.panel = LineExplainerPanel(doc, parent=self)
        self.panel.show_line(form, line_num)
        v.addWidget(self.panel, 1)

        # Footer: Close button
        footer = QHBoxLayout()
        footer.setContentsMargins(14, 8, 14, 12)
        hint = QLabel(
            "<i style='color:#8b919e; font-size: 9pt;'>"
            "Tip: every step in the tree is itself a line — click any row "
            "in the breakdown to see why <i>that</i> sub-amount is what it is."
            "</i>")
        hint.setWordWrap(True)
        footer.addWidget(hint, 1)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        close_btn.setStyleSheet("""
            QPushButton { background: #2a4a6e; color: #cdd6f4; border: none;
                          border-radius: 4px; padding: 6px 18px; font-size: 9.5pt; }
            QPushButton:hover { background: #3a6090; }
        """)
        footer.addWidget(close_btn)
        v.addLayout(footer)


class ExplainButton(QPushButton):
    """Tiny 🔍 button that opens the LineExplainerDialog for (form, line)."""

    def __init__(self, doc, form: str, line_num,
                 parent: Optional[QWidget] = None):
        super().__init__("🔍", parent)
        self.doc = doc
        self.form = str(form)
        self.line_num = str(line_num)
        self.setFixedSize(QSize(28, 28))
        self.setToolTip("Show the math: how this number was computed, "
                        "and the legal authority for it.")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6b7280;
                border: 1px solid #3a3d44;
                border-radius: 4px;
                font-size: 11pt;
                padding: 0;
            }
            QPushButton:hover {
                background-color: #2a2d35;
                color: #74c7ec;
                border-color: #74c7ec;
            }
        """)
        self.clicked.connect(self._open_dialog)
        self._dlg: Optional[LineExplainerDialog] = None

    def _open_dialog(self):
        # Re-use the existing dialog if already open (raise + refresh)
        if self._dlg is not None and self._dlg.isVisible():
            self._dlg.panel.show_line(self.form, self.line_num)
            self._dlg.raise_()
            self._dlg.activateWindow()
            return
        self._dlg = LineExplainerDialog(self.doc, self.form, self.line_num,
                                         parent=self.window())
        self._dlg.show()
