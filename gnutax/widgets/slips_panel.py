"""SlipsPanel — type-aware slip add / edit / remove with proper labels.

Replaces the old "type a box code" UX. Quick-add buttons launch the right
labeled SlipFormDialog directly. The "More…" button covers rarer slip types.
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QInputDialog, QLabel,
                                QListWidget, QPushButton, QVBoxLayout, QWidget)

from ..core.slip_schemas import SLIP_TITLES, slip_types

from .slip_form_dialog import SlipFormDialog


# Most-common slip types get dedicated quick-add buttons.
# QC residents also get RL-1/RL-2/RL-3 quick-add (the provincial relevés).
QUICK_ADD = ["T4", "T4A", "T5"]
QUICK_ADD_QC = ["RL-1", "RL-2", "RL-3"]


class SlipsPanel(QWidget):
    """Slip list with quick-add buttons + edit / remove, bound to a ReturnDoc."""

    def __init__(self, doc, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)

        title = QLabel("Slips")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        sub = QLabel("Each tax slip you receive — paste the boxes from the issuer's slip.")
        sub.setStyleSheet("color: #8b919e; font-size: 9pt; padding-bottom: 4px;")
        layout.addWidget(sub)

        # Quick-add row
        quick_row = QHBoxLayout()
        quick_row.setSpacing(8)
        is_qc = (getattr(self.doc.state, "province", "") or "").upper() == "QC"
        types_to_show = list(QUICK_ADD) + (QUICK_ADD_QC if is_qc else [])
        self._quick_buttons: list[QPushButton] = []
        for slip_type in types_to_show:
            btn = QPushButton(f"+ {slip_type}")
            btn.setToolTip(SLIP_TITLES.get(slip_type, slip_type))
            btn.clicked.connect(lambda _checked=False, t=slip_type: self._add_typed(t))
            self._quick_buttons.append(btn)
            quick_row.addWidget(btn)
        more_btn = QPushButton("+ Other slip…")
        more_btn.setProperty("secondary", "true")
        more_btn.clicked.connect(self._add_other)
        quick_row.addWidget(more_btn)
        quick_row.addStretch(1)
        self._quick_row = quick_row
        layout.addLayout(quick_row)
        # Re-render quick-add row if province changes mid-session
        self.doc.filing_changed.connect(self._refresh_quick_add)

        # Edit / remove row (operates on selection)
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

    # ------------------ helpers ------------------

    @staticmethod
    def _summary_for(slip: dict) -> str:
        boxes = slip.get("boxes") or {}
        # Show the most informative box per slip type
        prefer = {
            "T4":       ("14", "Employment"),
            "T4A":      ("016", "Pension"),
            "T4A(OAS)": ("18",  "OAS"),
            "T4A(P)":   ("20",  "CPP/QPP"),
            "T4E":      ("14",  "EI"),
            "T4FHSA":   ("20",  "FHSA"),
            "T4RIF":    ("16",  "RRIF"),
            "T4RSP":    ("22",  "RRSP"),
            "T5":       ("13",  "Interest"),
            "T5008":    ("21",  "Proceeds"),
            "T5013":    ("104", "LP business"),
            "T2202":    ("A",   "Tuition"),
            "T5007":    ("10",  "WCB"),
            "RC62":     ("10",  "UCCB"),
            "NR4":      ("16",  "Gross"),
            "T3":       ("21",  "Cap gains"),
        }
        slip_type = slip.get("type", "?")
        primary_box, primary_label = prefer.get(slip_type, ("", ""))
        if primary_box and primary_box in boxes:
            v = boxes[primary_box]
            try:
                vstr = f"${float(v):,.2f}"
            except (TypeError, ValueError):
                vstr = str(v)
            return f"{primary_label} {vstr}"
        # Fallback: show all boxes compactly
        parts = []
        for k, v in list(boxes.items())[:3]:
            try:
                parts.append(f"{k}={float(v):,.0f}")
            except (TypeError, ValueError):
                parts.append(f"{k}={v}")
        return ", ".join(parts)

    def _refresh(self):
        self.list.clear()
        for i, slip in enumerate(self.doc.state.slips):
            stype = slip.get("type", "?")
            summary = self._summary_for(slip)
            self.list.addItem(f"[{i}]  {stype:10s}  ·  {summary}")

    def _refresh_quick_add(self):
        """Re-show RL-1/2/3 buttons when province changes to/from QC."""
        is_qc = (getattr(self.doc.state, "province", "") or "").upper() == "QC"
        # Determine current button labels (without the "+ ")
        existing = {b.text().lstrip("+ ").strip() for b in self._quick_buttons}
        wanted = set(QUICK_ADD) | (set(QUICK_ADD_QC) if is_qc else set())
        if existing == wanted:
            return
        # Remove all existing quick buttons (keep "Other slip…" + stretch — those
        # were added after the loop in __init__)
        for btn in list(self._quick_buttons):
            self._quick_row.removeWidget(btn)
            btn.deleteLater()
        self._quick_buttons = []
        # Re-add in correct order, inserting before the existing "+ Other" button
        types_to_show = list(QUICK_ADD) + (QUICK_ADD_QC if is_qc else [])
        for idx, slip_type in enumerate(types_to_show):
            btn = QPushButton(f"+ {slip_type}")
            btn.setToolTip(SLIP_TITLES.get(slip_type, slip_type))
            btn.clicked.connect(lambda _checked=False, t=slip_type: self._add_typed(t))
            self._quick_row.insertWidget(idx, btn)
            self._quick_buttons.append(btn)

    # ------------------ add / edit / remove ------------------

    def _add_typed(self, slip_type: str):
        dlg = SlipFormDialog(slip_type, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.doc.add_slip(dlg.result_slip())

    def _add_other(self):
        types = slip_types()
        # Don't show the quick-add ones in this menu
        types = [t for t in types if t not in QUICK_ADD]
        labels = [f"{t}  ·  {SLIP_TITLES.get(t, t)}" for t in types]
        choice, ok = QInputDialog.getItem(
            self, "Choose slip type", "Pick the slip you want to add:", labels,
            current=0, editable=False)
        if not ok:
            return
        slip_type = choice.split("  ·  ")[0]
        self._add_typed(slip_type)

    def _edit(self):
        row = self.list.currentRow()
        if row < 0 or row >= len(self.doc.state.slips):
            return
        slip = self.doc.state.slips[row]
        slip_type = slip.get("type", "T4")
        dlg = SlipFormDialog(slip_type, slip=slip, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.doc.update_slip(row, dlg.result_slip())

    def _remove(self):
        row = self.list.currentRow()
        if row < 0 or row >= len(self.doc.state.slips):
            return
        self.doc.remove_slip(row)
