"""Custom title bar for MDI subwindows.

Replaces the platform-native QMdiSubWindow title bar with a widget we fully
own — drag-to-move, double-click to maximize, custom min/max/close buttons,
matches the app theme exactly.

Designed to be embedded as the first child of a subwindow's content widget,
with the subwindow's native title bar suppressed via QSS height: 0 trick.
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QStyle,
                                QToolButton, QWidget)


class TitleBarButton(QToolButton):
    """Borderless square button for min/max/close."""

    def __init__(self, glyph: str, danger: bool = False, parent=None):
        super().__init__(parent)
        self.setText(glyph)
        self.setFixedSize(28, 28)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setProperty("danger", "true" if danger else "false")
        self.setProperty("titleBarBtn", "true")


class CustomTitleBar(QWidget):
    """Dark title bar for an MDI subwindow."""

    def __init__(self, subwindow, title: str = "", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.subwindow = subwindow
        self.setObjectName("customTitleBar")
        self.setFixedHeight(32)
        self.setProperty("titleBar", "true")
        self._drag_pos: Optional[QPoint] = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 4, 0)
        layout.setSpacing(0)

        self._title = QLabel(title)
        self._title.setObjectName("titleBarLabel")
        layout.addWidget(self._title, 1)

        self.btn_min = TitleBarButton("–")     # en dash, looks like minimize bar
        self.btn_min.clicked.connect(self._minimize)
        layout.addWidget(self.btn_min)

        self.btn_max = TitleBarButton("□")     # white square (maximize)
        self.btn_max.clicked.connect(self._toggle_max)
        layout.addWidget(self.btn_max)

        self.btn_close = TitleBarButton("✕", danger=True)  # x glyph
        self.btn_close.clicked.connect(self._close)
        layout.addWidget(self.btn_close)

    def setTitle(self, text: str) -> None:
        self._title.setText(text)

    # ----- drag handling: forward to QMdiSubWindow's move logic -----

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            # Coordinates relative to the subwindow itself
            self._drag_pos = event.globalPosition().toPoint() - self.subwindow.pos()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            new_pos = event.globalPosition().toPoint() - self._drag_pos
            # Move the subwindow — its moveEvent handles snapping
            self.subwindow.move(new_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._toggle_max()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    # ----- button actions -----

    def _minimize(self) -> None:
        self.subwindow.showMinimized()

    def _toggle_max(self) -> None:
        if self.subwindow.isMaximized():
            self.subwindow.showNormal()
        else:
            self.subwindow.showMaximized()

    def _close(self) -> None:
        self.subwindow.close()
