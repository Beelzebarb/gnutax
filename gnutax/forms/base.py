"""FormPanel — base widget that renders a form's lines from the dist declarative.

Each concrete form (T1, T2, Schedule_3, etc.) subclasses FormPanel and chooses
which subset of lines to display (default: all lines with `step` ≤ 6 and a
non-info-only source). Custom forms can override layout entirely.

The form panel is the *content* widget; it gets wrapped by SnappingMdiSubWindow
when added to the MDI area.
"""
from __future__ import annotations

from typing import Iterable, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QFormLayout, QFrame, QHBoxLayout, QLabel,
                                QPushButton, QScrollArea, QToolButton,
                                QVBoxLayout, QWidget)

from ..widgets.line_edit import TaxLineEdit


class FormPanel(QWidget):
    """Generic form panel — renders lines from a dist form definition.

    Args:
      doc:        ReturnDoc holding scenario state + engine binding
      form_code:  e.g. 'T1', 'T2', 'SCHEDULE_3'
      title:      display title (defaults to form_code)
      include_lines: optional iterable of line numbers to render (whitelist).
                     If None, render every line that has a non-empty source.
    """

    def __init__(self,
                 doc,
                 form_code: str,
                 title: str = "",
                 include_lines: Optional[Iterable[str]] = None,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc
        self.form_code = form_code
        self._whitelist = set(map(str, include_lines)) if include_lines else None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header strip
        header = QFrame()
        header.setObjectName("formHeader")
        hl = QVBoxLayout(header)
        hl.setContentsMargins(20, 16, 20, 12)
        hl.setSpacing(2)
        title_label = QLabel(title or form_code)
        title_label.setObjectName("sectionTitle")
        hl.addWidget(title_label)
        sub = QLabel(f"Form {form_code} · enter amounts in any line below")
        sub.setStyleSheet("color: #6b7180; font-size: 9pt;")
        hl.addWidget(sub)
        layout.addWidget(header)

        # Scroll area for the form body
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        self._body_layout = QFormLayout(body)
        self._body_layout.setContentsMargins(20, 4, 20, 16)
        self._body_layout.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self._body_layout.setHorizontalSpacing(20)
        self._body_layout.setVerticalSpacing(6)
        scroll.setWidget(body)
        layout.addWidget(scroll, 1)

        self._populate()

    def _populate(self):
        engine = self.doc.engine
        if engine is None:
            self._body_layout.addRow(QLabel("(no engine bound)"))
            return
        form = engine.forms.get(self.form_code) or engine.forms.get(self.form_code.upper())
        if form is None:
            self._body_layout.addRow(QLabel(f"(form {self.form_code!r} not found)"))
            return
        for ln, info in form.get("lines", {}).items():
            if self._whitelist is not None and ln not in self._whitelist:
                continue
            src = info.get("source") or {}
            kind = src.get("kind", "")
            if kind == "info_only":
                continue
            title = info.get("title", "")
            if not title:
                continue
            row = self._build_row(ln, info, kind)
            self._body_layout.addRow(row)

    def _build_row(self, line_num: str, info: dict, kind: str) -> QWidget:
        row = QWidget()
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, 4, 0, 4)
        rl.setSpacing(12)

        # Line label — wraps if narrow; full title on hover.
        full_title = info.get('title', '')
        line_label = QLabel(full_title)
        line_label.setWordWrap(True)
        line_label.setMinimumWidth(220)
        line_label.setToolTip(full_title)
        line_label.setStyleSheet("color: #d6d9e0; font-size: 9.5pt;")
        rl.addWidget(line_label, 1)

        ref = QLabel(f"line {line_num}")
        ref.setObjectName("lineRef")
        ref.setFixedWidth(64)
        ref.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        rl.addWidget(ref)

        is_manual_default = kind in ("manual_entry", "scaffold")

        edit = TaxLineEdit(self.doc, self.form_code, line_num,
                           manual=is_manual_default)
        edit.setFixedWidth(140)
        rl.addWidget(edit)

        # Override toggle for computed lines
        if not is_manual_default:
            tog = QToolButton()
            tog.setCheckable(True)
            tog.setText("⊕")
            tog.setToolTip("Override this computed line with a manual value")
            tog.setFixedSize(24, 24)
            tog.toggled.connect(lambda on, e=edit: e.set_manual_mode(on))
            rl.addWidget(tog)
        return row
