"""Wizard page 4: Other slips (T5, T4A, T3, etc.) with type-specific buttons."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QInputDialog, QLabel,
                                QListWidget, QPushButton, QVBoxLayout,
                                QWizardPage)

from ..core.slip_schemas import SLIP_TITLES, slip_types
from ..widgets.slip_form_dialog import SlipFormDialog
from ..widgets.slips_panel import SlipsPanel


# Common slip types — get dedicated buttons. T4 has its own page.
QUICK_BUTTONS = ["T5", "T4A", "T4A(OAS)", "T4A(P)", "T4E"]


class OtherSlipsPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Other income slips")
        self.setSubTitle("T5 (investments), T4A (pension/other), T4A(OAS), T4A(P), T4E, T3 — skip if you don't have any.")

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        intro = QLabel(
            "<p>Pick a slip type below — the dialog will show its known boxes with "
            "proper labels. Each box will say things like <i>Box 25 — Taxable amount of "
            "eligible dividends</i> instead of just \"25\".</p>"
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        # Quick-add row
        quick_row = QHBoxLayout()
        quick_row.setSpacing(8)
        for t in QUICK_BUTTONS:
            btn = QPushButton(f"+ {t}")
            btn.setToolTip(SLIP_TITLES.get(t, t))
            btn.clicked.connect(lambda _checked=False, st=t: self._add_typed(st))
            quick_row.addWidget(btn)
        more = QPushButton("+ Other…")
        more.setProperty("secondary", "true")
        more.setToolTip("T4FHSA, T4RIF, T4RSP, T5008, T5013, T2202, T5007, RC62, NR4, T3")
        more.clicked.connect(self._add_other)
        quick_row.addWidget(more)
        quick_row.addStretch(1)
        layout.addLayout(quick_row)

        # Edit / remove
        ops_row = QHBoxLayout()
        ops_row.setSpacing(8)
        edit_btn = QPushButton("Edit")
        edit_btn.setProperty("secondary", "true")
        edit_btn.clicked.connect(self._edit)
        del_btn = QPushButton("Remove")
        del_btn.setProperty("secondary", "true")
        del_btn.clicked.connect(self._remove)
        ops_row.addWidget(edit_btn)
        ops_row.addWidget(del_btn)
        ops_row.addStretch(1)
        layout.addLayout(ops_row)

        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda _i: self._edit())
        layout.addWidget(self.list, 1)

        self.doc.slips_changed.connect(self._refresh)
        self._refresh()

    def _refresh(self):
        self.list.clear()
        for i, slip in enumerate(self.doc.state.slips):
            stype = slip.get("type", "?")
            if stype == "T4":
                continue   # those live on the previous page
            summary = SlipsPanel._summary_for(slip)
            self.list.addItem(f"[{i}]  {stype:10s}  ·  {summary}")

    def _add_typed(self, slip_type: str):
        dlg = SlipFormDialog(slip_type, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.doc.add_slip(dlg.result_slip())

    def _add_other(self):
        ts = [t for t in slip_types() if t not in QUICK_BUTTONS and t != "T4"]
        labels = [f"{t}  ·  {SLIP_TITLES.get(t, t)}" for t in ts]
        choice, ok = QInputDialog.getItem(
            self, "Pick slip type", "Which slip do you want to add?",
            labels, current=0, editable=False)
        if not ok:
            return
        slip_type = choice.split("  ·  ")[0]
        self._add_typed(slip_type)

    def _selected_index(self) -> int | None:
        sel = self.list.currentItem()
        if sel is None:
            return None
        try:
            return int(sel.text().split("]")[0].lstrip("["))
        except (ValueError, IndexError):
            return None

    def _edit(self):
        idx = self._selected_index()
        if idx is None or idx >= len(self.doc.state.slips):
            return
        slip = self.doc.state.slips[idx]
        dlg = SlipFormDialog(slip.get("type", "T5"), slip=slip, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.doc.update_slip(idx, dlg.result_slip())

    def _remove(self):
        idx = self._selected_index()
        if idx is None:
            return
        self.doc.remove_slip(idx)
