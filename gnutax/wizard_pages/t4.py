"""Wizard page 3: T4 employment slips."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QListWidget,
                                QPushButton, QVBoxLayout, QWizardPage)

from ..widgets.slip_form_dialog import SlipFormDialog
from ..widgets.slips_panel import SlipsPanel


class T4Page(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.setTitle("Employment slips (T4)")
        self.setSubTitle("Add a T4 for each employer who paid you in this tax year.")

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        intro = QLabel(
            "<p>Click <b>+ Add T4</b> for each employer's slip. The form will show every "
            "T4 box with its proper label — fill what's on your slip and skip the rest.</p>"
            "<p style='color:#8b919e;'>Other slip types (T5, T4A, T3, etc.) are on the "
            "next page.</p>"
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        button_row = QHBoxLayout()
        add_btn = QPushButton("+ Add T4")
        add_btn.setToolTip("T4 — Statement of Remuneration Paid")
        add_btn.clicked.connect(self._add_t4)
        button_row.addWidget(add_btn)

        edit_btn = QPushButton("Edit")
        edit_btn.setProperty("secondary", "true")
        edit_btn.clicked.connect(self._edit)
        button_row.addWidget(edit_btn)

        del_btn = QPushButton("Remove")
        del_btn.setProperty("secondary", "true")
        del_btn.clicked.connect(self._remove)
        button_row.addWidget(del_btn)

        button_row.addStretch(1)
        layout.addLayout(button_row)

        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda _i: self._edit())
        layout.addWidget(self.list, 1)

        self.doc.slips_changed.connect(self._refresh)
        self._refresh()

    def _refresh(self):
        self.list.clear()
        for i, slip in enumerate(self.doc.state.slips):
            if slip.get("type") != "T4":
                continue
            summary = SlipsPanel._summary_for(slip)
            self.list.addItem(f"[{i}]  T4  ·  {summary}")

    def _add_t4(self):
        dlg = SlipFormDialog("T4", parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.doc.add_slip(dlg.result_slip())

    def _selected_index(self) -> int | None:
        sel = self.list.currentItem()
        if sel is None:
            return None
        text = sel.text()
        try:
            # "[N]  T4  ·  ..."
            return int(text.split("]")[0].lstrip("["))
        except (ValueError, IndexError):
            return None

    def _edit(self):
        idx = self._selected_index()
        if idx is None or idx >= len(self.doc.state.slips):
            return
        slip = self.doc.state.slips[idx]
        dlg = SlipFormDialog(slip.get("type", "T4"), slip=slip, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.doc.update_slip(idx, dlg.result_slip())

    def _remove(self):
        idx = self._selected_index()
        if idx is None:
            return
        self.doc.remove_slip(idx)
