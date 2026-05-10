"""LineExplainerPanel — collapsible breakdown of how a line was computed.

Renders a `TraceNode` from `engine.trace` as:

    OEPTC = $1,111.81
    Authority: ITA s.122.5(2)(c) — Ontario Trillium Benefit
              Taxation Act, 2007 (Ontario) s.101.1
    Eligibility (all of):
      • Province = ON ✓
      • Paid rent or property tax ✓

    How it's computed:
    OEPTC subtotal = $1,413.00
      ├─ Energy component = $292
      │     min($265, 20% × $11,208) bumped to $292 cap
      └─ Property/rent component = $1,121
            min($1,121, max(0, 20% × $11,208))
    Phase-out = $301.19
      2% × ($41,594.50 − $26,535)
    Result: max(0, $1,413 − $301.19) = $1,111.81

A QTreeWidget is used so users can collapse intermediate steps. A details
pane below shows formula text + legal basis + eligibility for the currently
selected node.

Use:
    panel = LineExplainerPanel(doc)
    panel.show_line("FORM_428_ON", "on_ben_oeptc")
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton,
                                QSplitter, QTextBrowser, QTreeWidget,
                                QTreeWidgetItem, QVBoxLayout, QWidget)


def _money(v: float) -> str:
    if v == 0:
        return "$0.00"
    if v < 0:
        return f"−${abs(v):,.2f}"
    return f"${v:,.2f}"


def _kind_badge(kind: str) -> str:
    return {
        "computed": "ƒ",     # function/formula
        "slip_sum": "📄",   # slip
        "rate_lookup": "📊", # rate table
        "from_form": "↪",   # cross-form ref
        "manual": "✎",      # manual override
        "manual_entry": "✎",
        "info_only": "ℹ",
        "scaffold": "·",
        "cycle": "↻",
    }.get(kind, "·")


class LineExplainerPanel(QWidget):
    """Dockable panel that explains how a computed line was derived."""

    def __init__(self, doc, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc = doc
        self._current_form: Optional[str] = None
        self._current_line: Optional[str] = None
        self._node = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 12, 14, 12)
        outer.setSpacing(8)

        # Header
        self._title_label = QLabel("Select a line to see its breakdown")
        title_font = QFont()
        title_font.setPointSize(13)
        title_font.setBold(True)
        self._title_label.setFont(title_font)
        outer.addWidget(self._title_label)

        self._value_label = QLabel("")
        self._value_label.setStyleSheet(
            "color: #5cb85c; font-size: 16pt; font-weight: 700; padding: 0 0 6px 0;")
        outer.addWidget(self._value_label)

        # Splitter: tree on top, details below
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.setHandleWidth(6)

        # ---- Tree of computation steps ----
        self._tree = QTreeWidget()
        self._tree.setHeaderLabels(["Step", "Value", "Formula"])
        self._tree.setColumnWidth(0, 320)
        self._tree.setColumnWidth(1, 120)
        self._tree.setAlternatingRowColors(True)
        self._tree.setUniformRowHeights(False)
        self._tree.setWordWrap(True)
        self._tree.setStyleSheet("""
            QTreeWidget {
                background-color: #1e1f25;
                border: 1px solid #2a2d35;
                border-radius: 6px;
                font-size: 9.5pt;
            }
            QTreeWidget::item {
                padding: 4px 6px;
            }
            QTreeWidget::item:selected {
                background-color: #2a4a6e;
            }
        """)
        self._tree.itemSelectionChanged.connect(self._refresh_details)
        splitter.addWidget(self._tree)

        # ---- Details for selected node ----
        self._details = QTextBrowser()
        self._details.setOpenExternalLinks(True)
        self._details.setStyleSheet("""
            QTextBrowser {
                background-color: #1a1b20;
                border: 1px solid #2a2d35;
                border-radius: 6px;
                padding: 10px;
                font-size: 10pt;
            }
        """)
        splitter.addWidget(self._details)

        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        outer.addWidget(splitter, 1)

        # Footer: refresh button (debug)
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        footer.addStretch(1)
        refresh_btn = QPushButton("Refresh")
        refresh_btn.setStyleSheet("""
            QPushButton { background: transparent; color: #8b919e; border: 1px solid #3a3d44;
                          border-radius: 4px; padding: 4px 12px; font-size: 9pt; }
            QPushButton:hover { background-color: #2a2d35; color: #cdd6f4; }
        """)
        refresh_btn.clicked.connect(self._reload)
        footer.addWidget(refresh_btn)
        outer.addLayout(footer)

        # React to engine recompute
        try:
            self.doc.computed.connect(self._reload)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------

    def show_line(self, form: str, line_num):
        """Switch the panel to explain the given line."""
        self._current_form = str(form)
        self._current_line = str(line_num)
        self._reload()

    # ------------------------------------------------------------------
    # internal
    # ------------------------------------------------------------------

    def _reload(self):
        if not self._current_form or not self._current_line:
            return
        # Engine result + trace
        eng = getattr(self.doc, "engine", None)
        if eng is None:
            self._title_label.setText("(no engine)")
            return
        # Force a compute, then trace
        try:
            self.doc._ensure_computed()
            result = self.doc._cached_result
        except Exception:
            result = None
        if result is None:
            self._title_label.setText("(engine returned no result)")
            return

        try:
            node = result.trace(self._current_form, self._current_line)
        except Exception as e:
            self._title_label.setText(f"Trace error: {e}")
            return

        self._node = node

        # Header
        title = node.title or f"{node.form}.{node.line}"
        self._title_label.setText(title)
        self._value_label.setText(_money(node.value))

        # Tree
        self._tree.clear()
        root_item = self._build_tree_item(node, is_root=True)
        self._tree.addTopLevelItem(root_item)
        self._tree.expandToDepth(2)

        # Default details = root node
        self._tree.setCurrentItem(root_item)

    def _build_tree_item(self, node, is_root: bool = False) -> QTreeWidgetItem:
        badge = _kind_badge(node.kind)
        title = node.title or f"{node.form}.{node.line}"
        if is_root:
            label = f"{badge}  {title}"
        else:
            label = f"{badge}  {title}  ({node.form}.{node.line})"

        formula = node.formula
        if len(formula) > 90:
            formula = formula[:87] + "…"

        item = QTreeWidgetItem([label, _money(node.value), formula])
        # Stash the node on the item for selection-driven details
        item.setData(0, Qt.ItemDataRole.UserRole, node)

        # Right-align the value column
        item.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        # Color hints
        if node.kind == "cycle":
            item.setForeground(0, Qt.GlobalColor.red)
        elif not node.eligibility_passed:
            item.setForeground(0, Qt.GlobalColor.gray)

        # Slip / filing / state / indexed leaf calls as pseudo-children
        for s in node.slip_calls:
            child = QTreeWidgetItem([
                f"  📄  Slip {s['type']}, box {s['box']}",
                _money(s['value']),
                ""
            ])
            child.setForeground(0, Qt.GlobalColor.darkCyan)
            item.addChild(child)
        for f in node.filing_calls:
            v = f['value']
            v_str = f'"{v}"' if isinstance(v, str) else str(v)
            child = QTreeWidgetItem([
                f"  ⌨  filing[{f['key']}]",
                v_str,
                ""
            ])
            child.setForeground(0, Qt.GlobalColor.darkCyan)
            item.addChild(child)
        for st in node.state_calls:
            child = QTreeWidgetItem([
                f"  ↩  state_in[{st['key']}]",
                _money(st['value']) if isinstance(st['value'], (int, float)) else str(st['value']),
                ""
            ])
            child.setForeground(0, Qt.GlobalColor.darkCyan)
            item.addChild(child)
        for idx in node.indexed_calls:
            child = QTreeWidgetItem([
                f"  📊  indexed['{idx['alias']}']",
                _money(idx['value']) if isinstance(idx['value'], (int, float)) else str(idx['value']),
                ""
            ])
            child.setForeground(0, Qt.GlobalColor.darkCyan)
            item.addChild(child)

        # Recursive children (sub-line traces)
        for child_node in node.inputs:
            item.addChild(self._build_tree_item(child_node))

        return item

    def _refresh_details(self):
        items = self._tree.selectedItems()
        if not items:
            self._details.setHtml("")
            return
        node = items[0].data(0, Qt.ItemDataRole.UserRole)
        if node is None:
            self._details.setHtml("<p style='color:#8b919e;'>(leaf — no detail)</p>")
            return
        self._details.setHtml(self._render_details_html(node))

    def _render_details_html(self, node) -> str:
        bits = []
        # Header
        title = node.title or f"{node.form}.{node.line}"
        bits.append(
            f"<h3 style='color:#cdd6f4; margin: 4px 0 8px 0;'>"
            f"{title}</h3>"
        )
        bits.append(
            f"<p style='color:#8b919e; font-size: 9pt; margin: 0 0 12px 0;'>"
            f"{node.form} · line <code>{node.line}</code> · kind: <code>{node.kind}</code></p>"
        )
        bits.append(
            f"<p><span style='color:#5cb85c; font-size: 14pt; font-weight:700;'>"
            f"Value: {_money(node.value)}</span></p>"
        )

        # Plain-English comment
        if node.comment:
            bits.append(
                f"<p style='color:#cdd6f4; padding: 6px 10px; "
                f"background: #25272e; border-left: 3px solid #5cb85c;'>"
                f"<i>{node.comment}</i></p>"
            )

        # Note
        if node.note:
            bits.append(
                f"<p style='color:#e0af68;'>"
                f"<b>Note:</b> {node.note}</p>"
            )

        # Formula
        if node.formula:
            bits.append("<h4 style='color:#aab1bd; margin: 12px 0 4px 0;'>Formula</h4>")
            bits.append(
                f"<pre style='color:#a6e3a1; background:#1a1b20; padding:8px; "
                f"border-radius:4px; font-size: 9pt; white-space: pre-wrap;'>"
                f"{node.formula}</pre>"
            )

        # Eligibility
        if node.eligibility:
            status = "✓ Met" if node.eligibility_passed else "✗ Not met"
            colour = "#5cb85c" if node.eligibility_passed else "#f38ba8"
            bits.append(
                f"<h4 style='color:#aab1bd; margin: 12px 0 4px 0;'>"
                f"Eligibility <span style='color:{colour};'>{status}</span></h4>"
            )
            if node.eligibility_reasons:
                bits.append("<ul style='color:#cdd6f4; margin: 0 0 8px 16px;'>")
                for r in node.eligibility_reasons:
                    bits.append(f"<li>{r}</li>")
                bits.append("</ul>")

        # Legal basis
        if node.legal_basis:
            bits.append("<h4 style='color:#aab1bd; margin: 12px 0 4px 0;'>Legal authority</h4>")
            if isinstance(node.legal_basis, dict):
                primary = node.legal_basis.get("primary", "")
                concept = node.legal_basis.get("concept", "")
                heading = node.legal_basis.get("ita_heading", "")
                path = node.legal_basis.get("ita_part_path", []) or []
                excerpt = node.legal_basis.get("ita_text_excerpt", "")
                additional = node.legal_basis.get("additional", []) or []
                provincial = node.legal_basis.get("provincial", "")
                if primary:
                    bits.append(f"<p><b style='color:#cdd6f4;'>{primary}</b>")
                    if concept:
                        bits.append(f" <span style='color:#aab1bd;'>— {concept}</span>")
                    bits.append("</p>")
                if heading or path:
                    path_str = " › ".join(path) if path else ""
                    bits.append(
                        f"<p style='color:#8b919e; font-size: 9pt;'>"
                        f"{path_str}{' › ' if path_str and heading else ''}{heading}</p>"
                    )
                if excerpt:
                    bits.append(
                        f"<p style='color:#cdd6f4; padding: 8px 12px; "
                        f"background: #1a1b20; border-left: 3px solid #74c7ec; "
                        f"font-style: italic;'>"
                        f"{excerpt}</p>"
                    )
                if additional:
                    bits.append("<p style='color:#aab1bd;'><b>Also see:</b> " +
                                ", ".join(additional) + "</p>")
                if provincial:
                    bits.append(
                        f"<p><b style='color:#cdd6f4;'>Provincial:</b> "
                        f"<span style='color:#aab1bd;'>{provincial}</span></p>"
                    )
            else:
                bits.append(
                    f"<p style='color:#cdd6f4;'><b>{node.legal_basis}</b></p>"
                )
        else:
            bits.append(
                "<p style='color:#8b919e; font-style: italic; margin-top: 8px;'>"
                "Legal authority not yet documented for this line.</p>"
            )

        return "".join(bits)
