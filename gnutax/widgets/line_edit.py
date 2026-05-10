"""TaxLineEdit — a QLineEdit bound to a single (form, line) on a ReturnDoc.

Two modes per line:
  - 'manual': user enters a value; writes to ReturnDoc.set_manual()
  - 'computed': read-only display of doc.line(form, n); refreshes on doc.computed signal

A line can flip between modes when the user toggles "override" — the GUI shows
a small toggle button (handled at the form-section level).

The widget formats values as currency on blur. Empty input → no manual override.
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtGui import QDoubleValidator
from PySide6.QtWidgets import QLineEdit, QWidget


class TaxLineEdit(QLineEdit):
    """Money-typed input. Currency-formatted on blur, raw float on focus."""

    edited_value = Signal(float)  # emits the float user committed (on editingFinished)

    def __init__(self,
                 doc,
                 form: str,
                 line_num,
                 manual: bool = False,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc
        self.form = form
        self.line_num = str(line_num)
        self._manual = manual
        self._raw_value: float = 0.0
        self._refreshing = False

        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.setMaximumWidth(160)
        v = QDoubleValidator(-1e12, 1e12, 2, self)
        v.setNotation(QDoubleValidator.Notation.StandardNotation)
        self.setValidator(v)

        # debounce: edits accumulate for 200ms before triggering recompute
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(200)
        self._debounce.timeout.connect(self._commit)

        self.textEdited.connect(lambda _t: self._debounce.start())
        self.editingFinished.connect(self._commit)
        self.doc.computed.connect(self._refresh)

        self._set_mode(manual)
        self._refresh()

    # ---------- mode ----------

    @property
    def is_manual(self) -> bool:
        return self._manual

    def set_manual_mode(self, manual: bool) -> None:
        if manual == self._manual:
            return
        self._set_mode(manual)
        if not manual:
            # user removed override — clear the manual entry on the doc
            self.doc.set_manual(self.form, self.line_num, None)
        self._refresh()

    def _set_mode(self, manual: bool) -> None:
        self._manual = manual
        self.setReadOnly(not manual)
        # signal to QSS via dynamic property
        self.setProperty("computed", not manual)
        self.style().unpolish(self)
        self.style().polish(self)

    # ---------- refresh / commit ----------

    def _refresh(self) -> None:
        if self._refreshing:
            return
        self._refreshing = True
        try:
            if self._manual:
                manual_val = self.doc.manual_value(self.form, self.line_num)
                if manual_val is None or manual_val == "":
                    if not self.hasFocus():
                        self.setText("")
                else:
                    self._raw_value = float(manual_val)
                    if not self.hasFocus():
                        self.setText(self._format(self._raw_value))
            else:
                v = self.doc.line(self.form, self.line_num)
                self._raw_value = v
                self.setText(self._format(v))
        finally:
            self._refreshing = False

    def _commit(self) -> None:
        self._debounce.stop()
        if not self._manual:
            return
        text = self.text().strip().replace(",", "").replace("$", "")
        if text == "":
            self.doc.set_manual(self.form, self.line_num, None)
            self._raw_value = 0.0
            self.edited_value.emit(0.0)
            return
        try:
            v = float(text)
        except ValueError:
            return
        if v != self._raw_value:
            self._raw_value = v
            self.doc.set_manual(self.form, self.line_num, v)
            self.edited_value.emit(v)

    # ---------- focus / format ----------

    def focusInEvent(self, ev):
        # show raw float for editing
        if self._manual and self._raw_value != 0.0:
            self.setText(f"{self._raw_value:.2f}")
        super().focusInEvent(ev)

    def focusOutEvent(self, ev):
        self._commit()
        # re-format on blur
        self.setText(self._format(self._raw_value))
        super().focusOutEvent(ev)

    @staticmethod
    def _format(v: float) -> str:
        if v is None:
            return ""
        if v == 0:
            return ""
        return f"${v:,.2f}"

    # ---------- explainer ----------

    def attach_explainer_button(self, layout) -> None:
        """Convenience: append a 🔍 ExplainButton to the given layout, bound
        to this widget's (form, line). Returns the button."""
        from .explain_button import ExplainButton
        btn = ExplainButton(self.doc, self.form, self.line_num)
        layout.addWidget(btn)
        return btn

    def contextMenuEvent(self, ev):
        """Right-click on any tax line offers a 'Show math' action — works
        even when no explicit ExplainButton was added by the parent layout.
        """
        from PySide6.QtWidgets import QMenu
        menu = QMenu(self)
        act = menu.addAction("🔍  Show calculation && legal authority")
        act.triggered.connect(self._open_explainer)
        menu.exec(ev.globalPos())

    def _open_explainer(self):
        from .explain_button import LineExplainerDialog
        dlg = LineExplainerDialog(self.doc, self.form, self.line_num,
                                   parent=self.window())
        dlg.show()
