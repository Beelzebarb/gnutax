"""SlipFormDialog — labeled per-slip-type form.

Replaces the old "type a box number, type an amount" UX with a proper labeled
form that knows every box on each CRA slip type. Common boxes are visible
by default; rare ones unlock via "Show all boxes".

Usage:
    dlg = SlipFormDialog("T4", parent=self)
    if dlg.exec() == QDialog.Accepted:
        slip_dict = dlg.result_slip()       # {"type": "T4", "boxes": {...}}
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QDoubleValidator
from PySide6.QtWidgets import (QAbstractSpinBox, QCheckBox, QDialog,
                                QDialogButtonBox, QFormLayout, QFrame,
                                QHBoxLayout, QLabel, QLineEdit, QPushButton,
                                QScrollArea, QSpinBox, QToolButton,
                                QVBoxLayout, QWidget)

from ..core.slip_schemas import SLIP_TITLES, schema_for


class _MoneyEdit(QLineEdit):
    """QLineEdit that takes money input and returns a float on blur."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        v = QDoubleValidator(-1e12, 1e12, 2, self)
        v.setNotation(QDoubleValidator.Notation.StandardNotation)
        self.setValidator(v)
        self.setMaximumWidth(180)
        self.setPlaceholderText("$0.00")

    def value(self) -> float | None:
        text = self.text().strip().replace(",", "").replace("$", "")
        if text == "":
            return None
        try:
            return float(text)
        except ValueError:
            return None

    def setValue(self, v) -> None:
        if v is None or v == "" or v == 0:
            self.setText("")
        else:
            self.setText(f"{float(v):,.2f}")

    def focusOutEvent(self, ev):
        v = self.value()
        if v is not None:
            self.setText(f"{v:,.2f}")
        super().focusOutEvent(ev)


class SlipFormDialog(QDialog):
    """Type-aware slip editor.

    Args:
      slip_type:  e.g. "T4". The schema defines what boxes appear.
      slip:       optional dict to pre-populate. Format: {"type": "T4", "boxes": {...}}
    """

    def __init__(self, slip_type: str, slip: Optional[dict] = None,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.slip_type = slip_type
        self._existing = slip or {"type": slip_type, "boxes": {}}
        self._editors: dict[str, QWidget] = {}    # box_code → editor widget

        title = SLIP_TITLES.get(slip_type, f"{slip_type} slip")
        self.setWindowTitle(f"Add {slip_type} slip" if not slip else f"Edit {slip_type} slip")
        self.setMinimumWidth(560)
        self.resize(640, 620)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 18)
        outer.setSpacing(10)

        # Header
        head = QLabel(title)
        head.setObjectName("sectionTitle")
        outer.addWidget(head)

        sub = QLabel(f"Enter the boxes shown on your {slip_type} slip — leave any unused boxes blank.")
        sub.setStyleSheet("color: #8b919e; font-size: 9.5pt;")
        outer.addWidget(sub)

        # Show-all toggle
        self.show_all = QCheckBox("Show all boxes (including rare ones)")
        self.show_all.setChecked(False)
        self.show_all.toggled.connect(self._refresh_visibility)
        outer.addWidget(self.show_all)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #2a2d35; max-height: 1px;")
        outer.addWidget(sep)

        # Scrollable form area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        self._form_layout = QFormLayout(body)
        self._form_layout.setHorizontalSpacing(20)
        self._form_layout.setVerticalSpacing(8)
        self._form_layout.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

        self._populate()
        self._build_other_boxes_section()
        self._load_existing()

        # Buttons
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                              QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Save).setText(
            "Save slip" if slip else "Add slip")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        outer.addWidget(bb)

    def _populate(self):
        schema = schema_for(self.slip_type)
        self._row_widgets: list[tuple[QWidget, QWidget, bool]] = []   # (label, editor, common)
        # Custom (user-added) box rows. Each entry: (box_code, label, editor, remove_btn)
        self._custom_rows: list[tuple[str, QWidget, _MoneyEdit, QToolButton]] = []
        # Container for custom box rows — added dynamically below schema fields
        self._custom_container: Optional[QWidget] = None
        self._custom_form: Optional[QFormLayout] = None
        for entry in schema:
            box = entry["box"]
            label_text = f"<b>Box {box}</b>  ·  {entry['label']}"
            label = QLabel(label_text)
            label.setWordWrap(True)
            label.setMinimumWidth(280)
            if entry.get("hint"):
                label.setToolTip(entry["hint"])

            kind = entry.get("type", "money")
            if kind == "int":
                ed = QSpinBox()
                ed.setRange(0, 9999)
                ed.setMaximumWidth(120)
                ed.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
            elif kind in ("string", "code"):
                ed = QLineEdit()
                ed.setMaximumWidth(180)
                ed.setPlaceholderText("—")
            else:  # money (default)
                ed = _MoneyEdit()

            self._editors[box] = ed
            self._form_layout.addRow(label, ed)
            self._row_widgets.append((label, ed, entry.get("common", False)))

        if not schema:
            # Unknown slip type — fallback to a free-form note
            note = QLabel(
                f"<p style='color:#aab0ba;'>No schema for slip type <b>{self.slip_type}</b>. "
                f"Use the generic editor instead.</p>")
            note.setWordWrap(True)
            self._form_layout.addRow(note)

        self._refresh_visibility()

    def _refresh_visibility(self):
        show_all = self.show_all.isChecked()
        for label, editor, common in self._row_widgets:
            visible = common or show_all
            label.setVisible(visible)
            editor.setVisible(visible)

    # ---------------- Custom-box section ----------------

    def _build_other_boxes_section(self):
        """Build the 'Other boxes — add anything not above' section that lets
        users quickly tack on box 40, box 70, etc. without expanding 'Show all'."""
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #2a2d35; max-height: 1px; margin-top: 8px; margin-bottom: 4px;")
        self._form_layout.addRow(sep)

        header = QLabel("Other boxes")
        header.setStyleSheet("color: #c9ccd2; font-weight: 600; padding-top: 4px;")
        self._form_layout.addRow(header)

        sub = QLabel("Use this for any box not listed above (e.g. Box 40 \"Other taxable allowances\").")
        sub.setStyleSheet("color: #8b919e; font-size: 9pt; padding-bottom: 4px;")
        sub.setWordWrap(True)
        self._form_layout.addRow(sub)

        # Container that holds custom-box rows (box-code label + value editor + remove button)
        self._custom_container = QWidget()
        self._custom_form = QFormLayout(self._custom_container)
        self._custom_form.setHorizontalSpacing(20)
        self._custom_form.setVerticalSpacing(6)
        self._custom_form.setContentsMargins(0, 0, 0, 0)
        self._custom_form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self._form_layout.addRow(self._custom_container)

        # Inline "add box" widget — type box code, type value, hit + or Enter
        adder = QWidget()
        adder_layout = QHBoxLayout(adder)
        adder_layout.setContentsMargins(0, 4, 0, 0)
        adder_layout.setSpacing(8)

        adder_layout.addWidget(QLabel("Box"))
        self._adder_box = QLineEdit()
        self._adder_box.setMaximumWidth(70)
        self._adder_box.setPlaceholderText("e.g. 40")
        adder_layout.addWidget(self._adder_box)

        adder_layout.addWidget(QLabel("Amount"))
        self._adder_value = _MoneyEdit()
        self._adder_value.setMaximumWidth(160)
        adder_layout.addWidget(self._adder_value)

        add_btn = QPushButton("+ Add")
        add_btn.setMaximumWidth(80)
        add_btn.clicked.connect(self._add_custom_from_inputs)
        adder_layout.addWidget(add_btn)

        adder_layout.addStretch(1)
        self._form_layout.addRow(adder)

        # Hitting Enter in either field also commits
        self._adder_value.returnPressed.connect(self._add_custom_from_inputs)
        self._adder_box.returnPressed.connect(self._add_custom_from_inputs)

    def _add_custom_from_inputs(self):
        box = self._adder_box.text().strip().upper()
        if not box:
            return
        # Don't allow duplicating a schema box — those have proper labels
        for entry in schema_for(self.slip_type):
            if entry["box"].upper() == box:
                # Tell the user, but flip the relevant editor visible + populate
                ed = self._editors.get(entry["box"])
                if ed is not None:
                    if not entry.get("common", False):
                        self.show_all.setChecked(True)
                    if isinstance(ed, _MoneyEdit):
                        v = self._adder_value.value()
                        if v is not None:
                            ed.setValue(v)
                    self._adder_box.clear()
                    self._adder_value.clear()
                    return
        v = self._adder_value.value()
        self._add_custom_box(box, v)
        self._adder_box.clear()
        self._adder_value.clear()
        self._adder_box.setFocus()

    def _add_custom_box(self, box: str, value):
        """Add a row for `box` to the Other-boxes section. If a row already
        exists for that box, just update the value."""
        # Already there? Update.
        for code, _label, ed, _btn in self._custom_rows:
            if code == box:
                if value is not None:
                    ed.setValue(value)
                return
        label_widget = QLabel(f"<b>Box {box}</b>")
        label_widget.setMinimumWidth(280)

        row = QWidget()
        row_l = QHBoxLayout(row)
        row_l.setContentsMargins(0, 0, 0, 0)
        row_l.setSpacing(6)

        ed = _MoneyEdit()
        if value is not None:
            ed.setValue(value)
        row_l.addWidget(ed)

        rm_btn = QToolButton()
        rm_btn.setText("✕")
        rm_btn.setToolTip(f"Remove box {box}")
        rm_btn.setFixedSize(24, 24)
        row_l.addWidget(rm_btn)

        self._custom_form.addRow(label_widget, row)
        self._custom_rows.append((box, label_widget, ed, rm_btn))
        rm_btn.clicked.connect(lambda _checked=False, b=box: self._remove_custom_box(b))

    def _remove_custom_box(self, box: str):
        for i, (code, label, ed, btn) in enumerate(self._custom_rows):
            if code == box:
                # Find and remove the row from the layout
                # QFormLayout takes the label and field separately
                self._custom_form.removeRow(label)
                del self._custom_rows[i]
                return

    def _load_existing(self):
        boxes = (self._existing.get("boxes") or {})
        had_uncommon = False
        schema_codes = {e["box"] for e in schema_for(self.slip_type)}
        for box, val in boxes.items():
            ed = self._editors.get(box)
            if ed is None:
                # Unknown box — surface it in the Other-boxes section
                if box not in schema_codes:
                    self._add_custom_box(box, val if isinstance(val, (int, float)) else None)
                continue
            if isinstance(ed, _MoneyEdit):
                ed.setValue(val)
            elif isinstance(ed, QSpinBox):
                try:
                    ed.setValue(int(val))
                except (ValueError, TypeError):
                    pass
            elif isinstance(ed, QLineEdit):
                ed.setText(str(val) if val is not None else "")
            # If a non-common box has a value, expose all boxes on open
            for entry in schema_for(self.slip_type):
                if entry["box"] == box and not entry.get("common", False):
                    had_uncommon = True
                    break
        if had_uncommon:
            self.show_all.setChecked(True)

    def result_slip(self) -> dict:
        boxes: dict[str, float | str | int] = {}
        # Schema-defined boxes
        for entry in schema_for(self.slip_type):
            box = entry["box"]
            ed = self._editors.get(box)
            if ed is None:
                continue
            if isinstance(ed, _MoneyEdit):
                v = ed.value()
                if v is not None and v != 0:
                    boxes[box] = v
            elif isinstance(ed, QSpinBox):
                v = ed.value()
                if v != 0:
                    boxes[box] = v
            elif isinstance(ed, QLineEdit):
                t = ed.text().strip()
                if t:
                    boxes[box] = t
        # User-added custom boxes (Other boxes section)
        for box, _label, ed, _btn in self._custom_rows:
            v = ed.value()
            if v is not None and v != 0:
                boxes[box] = v
        # Also commit any pending value typed in the inline adder but not
        # confirmed (so the user doesn't lose data if they hit Save first)
        if hasattr(self, "_adder_box"):
            pending_box = self._adder_box.text().strip().upper()
            pending_val = self._adder_value.value()
            if pending_box and pending_val:
                boxes[pending_box] = pending_val
        return {"type": self.slip_type, "boxes": boxes}
