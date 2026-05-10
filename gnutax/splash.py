"""Splash screen — entry point for the app.

User picks return type (Personal / Corporate / Trust), then chooses to open
an existing return or start a new one.

Flow:
    SplashScreen (3 buttons) → LauncherDialog (open/new) → either:
        - main MDI window (open existing)
        - wizard for the chosen type (start new)
        - main MDI window after wizard finishes
"""
from __future__ import annotations

from enum import Enum
from typing import Optional

from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont, QIcon, QPainter, QPixmap, QColor, QPen, QPolygonF
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QSizePolicy,
                                QSpacerItem, QVBoxLayout, QWidget,
                                QDialog, QDialogButtonBox, QMainWindow,
                                QGraphicsDropShadowEffect)


class ReturnType(str, Enum):
    PERSONAL = "personal"
    CORPORATE = "corporate"
    TRUST = "trust"


# -----------------------------------------------------------------------
# Iconography — drawn programmatically to avoid bundling images
# -----------------------------------------------------------------------

def _make_icon_pixmap(kind: str, size: int = 96, color: str = "#cdd6f4") -> QPixmap:
    """Render a simple icon for splash buttons.

    kind: 'person', 'building', 'vault'
    """
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color))
    pen.setWidth(3)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    if kind == "person":
        # Head: circle
        head_r = size * 0.18
        head_cx = size / 2
        head_cy = size * 0.30
        p.drawEllipse(QPointF(head_cx, head_cy), head_r, head_r)
        # Body: shoulders/torso
        torso_top_y = head_cy + head_r + 4
        torso_w = size * 0.6
        torso_x = (size - torso_w) / 2
        torso_h = size * 0.5
        # Use a U-shape for shoulders
        path_pts = [
            QPointF(torso_x, size * 0.92),
            QPointF(torso_x, torso_top_y + torso_h * 0.3),
            QPointF(torso_x + torso_w * 0.15, torso_top_y),
            QPointF(torso_x + torso_w * 0.85, torso_top_y),
            QPointF(torso_x + torso_w, torso_top_y + torso_h * 0.3),
            QPointF(torso_x + torso_w, size * 0.92),
        ]
        for i in range(len(path_pts) - 1):
            p.drawLine(path_pts[i], path_pts[i + 1])
    elif kind == "building":
        # Office building: rectangular outline + windows grid
        margin = size * 0.12
        b_x = margin
        b_y = size * 0.20
        b_w = size - margin * 2
        b_h = size * 0.70
        p.drawRect(QRectF(b_x, b_y, b_w, b_h))
        # Roof line
        p.drawLine(QPointF(b_x, b_y), QPointF(b_x + b_w, b_y))
        # Windows: 4 cols × 5 rows
        win_margin = b_w * 0.10
        gx = b_x + win_margin
        gy = b_y + win_margin
        gw = b_w - win_margin * 2
        gh = b_h - win_margin * 2
        cols, rows = 4, 5
        for c in range(cols):
            for r in range(rows):
                wx = gx + (gw / cols) * c + (gw / cols) * 0.15
                wy = gy + (gh / rows) * r + (gh / rows) * 0.15
                ww = (gw / cols) * 0.65
                wh = (gh / rows) * 0.55
                p.drawRect(QRectF(wx, wy, ww, wh))
        # Door at bottom-center
        door_w = b_w * 0.18
        door_h = b_h * 0.18
        door_x = b_x + b_w / 2 - door_w / 2
        door_y = b_y + b_h - door_h
        p.drawRect(QRectF(door_x, door_y, door_w, door_h))
    elif kind == "vault":
        # Bank vault: outer square + circle dial in center
        margin = size * 0.10
        v_x = margin
        v_y = margin
        v_w = size - margin * 2
        p.drawRect(QRectF(v_x, v_y, v_w, v_w))
        # Inner circle (dial)
        cx = size / 2
        cy = size / 2
        r = v_w * 0.32
        p.drawEllipse(QPointF(cx, cy), r, r)
        # Spokes (4 lines)
        for angle in (0, 45, 90, 135):
            import math
            dx = r * math.cos(math.radians(angle))
            dy = r * math.sin(math.radians(angle))
            p.drawLine(QPointF(cx - dx, cy - dy), QPointF(cx + dx, cy + dy))
        # Center pin
        p.setBrush(QColor(color))
        p.drawEllipse(QPointF(cx, cy), 4, 4)
        p.setBrush(Qt.BrushStyle.NoBrush)
        # Hinge pegs (4 corners)
        for hx, hy in ((v_x + 8, v_y + 8),
                        (v_x + v_w - 8, v_y + 8),
                        (v_x + 8, v_y + v_w - 8),
                        (v_x + v_w - 8, v_y + v_w - 8)):
            p.setBrush(QColor(color))
            p.drawEllipse(QPointF(hx, hy), 2, 2)
        p.setBrush(Qt.BrushStyle.NoBrush)

    p.end()
    return pm


# -----------------------------------------------------------------------
# Splash screen
# -----------------------------------------------------------------------

class _BigChoiceButton(QPushButton):
    """Tall button with icon on top + label below."""

    def __init__(self, label: str, icon_kind: str, parent=None):
        super().__init__(parent)
        self.setText(label)
        self.setIcon(QIcon(_make_icon_pixmap(icon_kind, 96)))
        self.setIconSize(QSize(96, 96))
        self.setMinimumSize(220, 240)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        # Stack icon above text (Qt puts icon on left by default — flip)
        self.setStyleSheet("""
            QPushButton {
                background-color: #2a2d35;
                color: #cdd6f4;
                border: 1px solid #3a3d44;
                border-radius: 14px;
                padding: 18px 14px;
                font-size: 15pt;
                font-weight: 600;
                text-align: center;
            }
            QPushButton:hover {
                background-color: #34373f;
                border: 1px solid #4a4d54;
            }
            QPushButton:pressed {
                background-color: #2a2d35;
            }
        """)
        # Custom layout via QSS isn't enough — override paintEvent or use a proxy
        # widget. Simpler: use vertical orientation by overriding sizePolicy.

    def paintEvent(self, event):
        # Custom paint: icon on top, text below
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Background + border via stylesheet — Qt handles those
        # We paint icon and text manually centered/stacked
        from PySide6.QtWidgets import QStyle, QStyleOption
        opt = QStyleOption()
        opt.initFrom(self)
        # Draw the styled background using QSS rules
        from PySide6.QtWidgets import QStyleOptionButton
        btn_opt = QStyleOptionButton()
        btn_opt.initFrom(self)
        btn_opt.text = ""  # we draw text ourselves
        btn_opt.icon = QIcon()  # we draw icon ourselves
        self.style().drawControl(QStyle.ControlElement.CE_PushButton, btn_opt, painter, self)

        # Layout icon + text
        rect = self.rect()
        icon_size = 96
        icon_y = rect.top() + 24
        icon_x = (rect.width() - icon_size) // 2
        icon_pm = self.icon().pixmap(QSize(icon_size, icon_size))
        painter.drawPixmap(icon_x, icon_y, icon_pm)

        # Text
        text_rect = rect.adjusted(8, icon_y + icon_size + 12, -8, -16)
        painter.setPen(QColor("#cdd6f4"))
        font = QFont(self.font())
        font.setPointSize(15)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, self.text())
        painter.end()


class SplashScreen(QDialog):
    """First window the user sees. Picks return type.

    Emits `selection_made(ReturnType)` when a button is clicked.
    """

    selection_made = Signal(str)  # value from ReturnType

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("GNUTax")
        self.setMinimumSize(720, 520)
        self.setModal(True)
        self.setStyleSheet("""
            QDialog {
                background-color: #1a1c20;
            }
            QLabel#splashTitle {
                color: #e8eaee;
                font-size: 32pt;
                font-weight: 700;
                letter-spacing: -1px;
            }
            QLabel#splashSubtitle {
                color: #8b919e;
                font-size: 12pt;
            }
            QLabel#splashFooter {
                color: #5a5f6a;
                font-size: 9pt;
            }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(40, 40, 40, 30)
        outer.setSpacing(20)

        # Title
        title = QLabel("GNUTax")
        title.setObjectName("splashTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(title)

        sub = QLabel("Free Canadian tax software")
        sub.setObjectName("splashSubtitle")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(sub)

        outer.addItem(QSpacerItem(0, 30, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))

        # 3 big buttons
        prompt = QLabel("What kind of tax return are you preparing?")
        prompt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        prompt.setStyleSheet("color: #aab1bd; font-size: 13pt; padding-bottom: 8px;")
        outer.addWidget(prompt)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(20)
        btn_row.addStretch(1)

        self.btn_personal = _BigChoiceButton("Personal\n(T1)", "person")
        self.btn_personal.clicked.connect(lambda: self._select(ReturnType.PERSONAL))
        btn_row.addWidget(self.btn_personal)

        self.btn_corporate = _BigChoiceButton("Corporate\n(T2)", "building")
        self.btn_corporate.clicked.connect(lambda: self._select(ReturnType.CORPORATE))
        btn_row.addWidget(self.btn_corporate)

        self.btn_trust = _BigChoiceButton("Trust\n(T3)", "vault")
        self.btn_trust.clicked.connect(lambda: self._select(ReturnType.TRUST))
        btn_row.addWidget(self.btn_trust)

        btn_row.addStretch(1)
        outer.addLayout(btn_row)

        outer.addStretch(1)

        # Footer
        footer = QLabel("v0.1 · LGPL · Built with PySide6")
        footer.setObjectName("splashFooter")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(footer)

        self._selected: Optional[ReturnType] = None

    @property
    def selected_type(self) -> Optional[ReturnType]:
        return self._selected

    def _select(self, rtype: ReturnType):
        self._selected = rtype
        self.selection_made.emit(rtype.value)
        self.accept()


# -----------------------------------------------------------------------
# Open / New launcher dialog
# -----------------------------------------------------------------------

class LauncherDialog(QDialog):
    """After user picks return type, asks: open existing or start new.

    Result accessed via `choice` ('open' / 'new' / None for cancel).
    """

    def __init__(self, return_type: str, parent=None):
        super().__init__(parent)
        self.return_type = return_type
        nice_name = {"personal": "Personal", "corporate": "Corporate", "trust": "Trust"}.get(return_type, return_type)
        self.setWindowTitle(f"GNUTax — {nice_name}")
        self.setMinimumSize(520, 280)
        self.setModal(True)
        self.setStyleSheet("""
            QDialog { background-color: #1a1c20; }
            QLabel#launcherTitle {
                color: #e8eaee; font-size: 18pt; font-weight: 600;
            }
            QLabel#launcherSub {
                color: #8b919e; font-size: 11pt;
            }
            QPushButton {
                background-color: #2a2d35; color: #cdd6f4;
                border: 1px solid #3a3d44; border-radius: 10px;
                padding: 18px 22px; font-size: 12pt; font-weight: 500;
                text-align: center;
            }
            QPushButton:hover {
                background-color: #34373f; border: 1px solid #4a4d54;
            }
            QPushButton#primary {
                background-color: #34373f; border: 1px solid #5a5d64;
            }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(36, 28, 36, 24)
        outer.setSpacing(14)

        title = QLabel(f"{nice_name} return")
        title.setObjectName("launcherTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(title)

        sub = QLabel("Would you like to open an existing return or start a new one?")
        sub.setObjectName("launcherSub")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setWordWrap(True)
        outer.addWidget(sub)

        outer.addItem(QSpacerItem(0, 14, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))

        btns = QHBoxLayout()
        btns.setSpacing(14)

        self.btn_open = QPushButton("Open previous return")
        self.btn_open.setMinimumHeight(80)
        self.btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open.clicked.connect(self._on_open)
        btns.addWidget(self.btn_open, 1)

        self.btn_new = QPushButton("Start a new return")
        self.btn_new.setObjectName("primary")
        self.btn_new.setMinimumHeight(80)
        self.btn_new.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_new.clicked.connect(self._on_new)
        btns.addWidget(self.btn_new, 1)

        outer.addLayout(btns)
        outer.addStretch(1)

        self._choice: Optional[str] = None

    @property
    def choice(self) -> Optional[str]:
        return self._choice

    def _on_open(self):
        self._choice = "open"
        self.accept()

    def _on_new(self):
        self._choice = "new"
        self.accept()
