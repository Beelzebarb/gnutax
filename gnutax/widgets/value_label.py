"""ExplainableValueLabel — a money-display label bound to (form, line).

Auto-refreshes when the engine recomputes. Click anywhere on the label OR
right-click for a context menu — both open the LineExplainerDialog.

Drop-in replacement for read-only QLabels showing computed amounts:

    # Before:
    amount = QLabel("$0.00")
    self._labels[(form, line)] = amount
    # ... later: amount.setText(f"${doc.line(form, line):,.2f}")

    # After:
    amount = ExplainableValueLabel(doc, form, line)
    # — auto-refresh is built in; click → see calculation tree
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor, QMouseEvent
from PySide6.QtWidgets import QLabel, QMenu, QWidget


def _money(v: float) -> str:
    if v is None:
        return "$0.00"
    if v < 0:
        return f"−${abs(v):,.2f}"
    return f"${v:,.2f}"


class ExplainableValueLabel(QLabel):
    """Read-only money display that auto-updates and exposes the explainer."""

    def __init__(self,
                 doc,
                 form: str,
                 line_num,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc
        self.form = str(form)
        self.line_num = str(line_num)

        self.setText("$0.00")
        self.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.setMinimumWidth(120)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(
            f"Click for the calculation breakdown — formula, inputs, "
            f"and legal authority for {self.form}.{self.line_num}."
        )

        # Subtle hover hint via dynamic property — themable via QSS
        self.setProperty("explainable", True)

        try:
            self.doc.computed.connect(self._refresh)
        except Exception:
            pass
        self._refresh()

    def _refresh(self):
        try:
            v = self.doc.line(self.form, self.line_num)
        except Exception:
            v = 0
        self.setText(_money(v))

    # ---------- click + right-click handlers ----------

    def mousePressEvent(self, ev: QMouseEvent):
        if ev.button() == Qt.MouseButton.LeftButton:
            self._open_explainer()
            ev.accept()
            return
        super().mousePressEvent(ev)

    def contextMenuEvent(self, ev):
        menu = QMenu(self)
        act = menu.addAction("🔍  Show calculation && legal authority")
        act.triggered.connect(self._open_explainer)
        menu.exec(ev.globalPos())

    def _open_explainer(self):
        from .explain_button import LineExplainerDialog
        dlg = LineExplainerDialog(self.doc, self.form, self.line_num,
                                   parent=self.window())
        dlg.show()
