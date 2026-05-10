"""Snapping MDI — QMdiSubWindow subclass that snaps to viewport edges and to
neighbouring subwindow edges during drag and resize.

Approach:
- Override moveEvent / resizeEvent to detect drag-induced geometry changes.
- Compute snap candidates: MDI viewport edges (top/left/right/bottom) plus
  every sibling subwindow's edges (so two windows snap together edge-to-edge).
- If the proposed edge is within SNAP_THRESHOLD pixels of any candidate,
  the proposed geometry is adjusted to align exactly. Re-emits a corrected
  move/resize. Guard flag prevents recursion (corrected move would re-trigger
  moveEvent otherwise).
- Holding Alt during drag temporarily disables snapping (escape hatch).

Snapping happens during the drag (not just on release) so the user gets
visual feedback. To avoid jitter at the boundary, snapping uses hysteresis:
once snapped, you have to move > SNAP_RELEASE pixels to break free.

Cross-platform: pure-Qt — no platform-specific hooks. Tested on Windows;
relies on Qt's built-in QMdiSubWindow drag handling working consistently
across Windows / macOS / Linux (which it does for built-in title-bar drag).
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt, Signal
from PySide6.QtGui import QIcon, QKeyEvent
from PySide6.QtWidgets import QApplication, QMdiArea, QMdiSubWindow, QWidget


SNAP_THRESHOLD = 10   # px — within this, edge snaps
SNAP_RELEASE = 18     # px — must move further to break a snap
RESIZE_BORDER = 8     # px — mouse within this of an edge engages resize


class SnappingMdiSubWindow(QMdiSubWindow):
    """MDI subwindow — frameless, with snap-on-move and edge-drag-resize.

    We use FramelessWindowHint so we can draw a custom dark title bar that
    matches the theme (no platform-native chrome). To restore resize, we
    detect mouse proximity to the four edges + four corners and translate
    drags into geometry updates.
    """

    snapped = Signal(QRect)
    EDGES = ("L", "R", "T", "B", "TL", "TR", "BL", "BR")

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._adjusting = False
        self._snap_lock_left = False
        self._snap_lock_right = False
        self._snap_lock_top = False
        self._snap_lock_bottom = False

        # Resize state
        self._resize_edge: Optional[str] = None     # which edge user is dragging
        self._resize_start_geom: Optional[QRect] = None
        self._resize_start_global: Optional[QPoint] = None

        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.setMouseTracking(True)
        self.setWindowIcon(QIcon())

    # ------- snap math -------

    def _snap_targets_x(self) -> list[int]:
        """X-coordinate candidates that our left or right edge should snap to."""
        targets: list[int] = []
        area = self._mdi_area()
        if area is None:
            return targets
        viewport = area.viewport()
        if viewport is None:
            return targets
        targets.append(0)                       # left of viewport
        targets.append(viewport.width())        # right of viewport
        for sib in self._siblings():
            g = sib.geometry()
            targets.append(g.left())
            targets.append(g.right() + 1)
        return targets

    def _snap_targets_y(self) -> list[int]:
        targets: list[int] = []
        area = self._mdi_area()
        if area is None:
            return targets
        viewport = area.viewport()
        if viewport is None:
            return targets
        targets.append(0)
        targets.append(viewport.height())
        for sib in self._siblings():
            g = sib.geometry()
            targets.append(g.top())
            targets.append(g.bottom() + 1)
        return targets

    def _siblings(self) -> list[QMdiSubWindow]:
        area = self._mdi_area()
        if area is None:
            return []
        return [s for s in area.subWindowList() if s is not self and s.isVisible()]

    def _mdi_area(self) -> Optional[QMdiArea]:
        # mdiArea() returns the parent QMdiArea owning this subwindow.
        return self.mdiArea()

    @staticmethod
    def _snap_value(current: int, targets: list[int], threshold: int) -> Optional[int]:
        """Return the snap target if `current` is within threshold of one, else None."""
        if not targets:
            return None
        nearest = min(targets, key=lambda t: abs(t - current))
        if abs(nearest - current) <= threshold:
            return nearest
        return None

    @staticmethod
    def _snap_disabled() -> bool:
        """User can hold Alt to temporarily bypass snapping during a drag."""
        return bool(QApplication.keyboardModifiers() & Qt.KeyboardModifier.AltModifier)

    # ------- event hooks -------

    def moveEvent(self, event):
        super().moveEvent(event)
        if self._adjusting:
            return
        if self._snap_disabled():
            return
        new_pos = self.pos()
        size = self.size()
        x_targets = self._snap_targets_x()
        y_targets = self._snap_targets_y()

        new_x = new_pos.x()
        new_y = new_pos.y()
        # threshold differs depending on whether we're already snapped
        thr_l = SNAP_RELEASE if self._snap_lock_left else SNAP_THRESHOLD
        thr_r = SNAP_RELEASE if self._snap_lock_right else SNAP_THRESHOLD
        thr_t = SNAP_RELEASE if self._snap_lock_top else SNAP_THRESHOLD
        thr_b = SNAP_RELEASE if self._snap_lock_bottom else SNAP_THRESHOLD

        # left edge
        snap_x = self._snap_value(new_x, x_targets, thr_l)
        # right edge
        right_edge = new_x + size.width()
        snap_right = self._snap_value(right_edge, x_targets, thr_r)
        # top edge
        snap_y = self._snap_value(new_y, y_targets, thr_t)
        # bottom edge
        bottom_edge = new_y + size.height()
        snap_bottom = self._snap_value(bottom_edge, y_targets, thr_b)

        # Prefer left-edge snap over right-edge snap (avoid simultaneous resize).
        adj_x = new_x
        self._snap_lock_left = self._snap_lock_right = False
        if snap_x is not None:
            adj_x = snap_x
            self._snap_lock_left = True
        elif snap_right is not None:
            adj_x = snap_right - size.width()
            self._snap_lock_right = True

        adj_y = new_y
        self._snap_lock_top = self._snap_lock_bottom = False
        if snap_y is not None:
            adj_y = snap_y
            self._snap_lock_top = True
        elif snap_bottom is not None:
            adj_y = snap_bottom - size.height()
            self._snap_lock_bottom = True

        if adj_x != new_x or adj_y != new_y:
            self._adjusting = True
            self.move(adj_x, adj_y)
            self._adjusting = False
            self.snapped.emit(self.geometry())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._adjusting:
            return
        if self._snap_disabled():
            return
        # Snap right & bottom edges of the resize.
        pos = self.pos()
        size = self.size()
        x_targets = self._snap_targets_x()
        y_targets = self._snap_targets_y()
        right_edge = pos.x() + size.width()
        bottom_edge = pos.y() + size.height()
        snap_right = self._snap_value(right_edge, x_targets, SNAP_THRESHOLD)
        snap_bottom = self._snap_value(bottom_edge, y_targets, SNAP_THRESHOLD)

        new_w = size.width()
        new_h = size.height()
        if snap_right is not None:
            new_w = snap_right - pos.x()
        if snap_bottom is not None:
            new_h = snap_bottom - pos.y()
        if new_w != size.width() or new_h != size.height():
            self._adjusting = True
            self.resize(max(80, new_w), max(60, new_h))
            self._adjusting = False
            self.snapped.emit(self.geometry())

    def keyPressEvent(self, event: QKeyEvent):
        if (event.modifiers() & Qt.KeyboardModifier.ControlModifier) and event.key() == Qt.Key.Key_W:
            self.close()
            return
        super().keyPressEvent(event)

    # ------- resize-edge detection -------

    def _edge_at(self, local_pos: QPoint) -> Optional[str]:
        """Which edge/corner is `local_pos` (in subwindow coords) within RESIZE_BORDER of?"""
        x, y = local_pos.x(), local_pos.y()
        w, h = self.width(), self.height()
        on_l = x <= RESIZE_BORDER
        on_r = x >= w - RESIZE_BORDER
        on_t = y <= RESIZE_BORDER
        on_b = y >= h - RESIZE_BORDER
        if on_l and on_t: return "TL"
        if on_r and on_t: return "TR"
        if on_l and on_b: return "BL"
        if on_r and on_b: return "BR"
        if on_l: return "L"
        if on_r: return "R"
        if on_t: return "T"
        if on_b: return "B"
        return None

    @staticmethod
    def _cursor_for(edge: Optional[str]):
        if edge in ("L", "R"):  return Qt.CursorShape.SizeHorCursor
        if edge in ("T", "B"):  return Qt.CursorShape.SizeVerCursor
        if edge in ("TL", "BR"): return Qt.CursorShape.SizeFDiagCursor
        if edge in ("TR", "BL"): return Qt.CursorShape.SizeBDiagCursor
        return Qt.CursorShape.ArrowCursor

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            edge = self._edge_at(event.position().toPoint())
            if edge is not None:
                self._resize_edge = edge
                self._resize_start_geom = QRect(self.geometry())
                self._resize_start_global = event.globalPosition().toPoint()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        # During an active resize-drag, geometry is driven by mouse delta
        if self._resize_edge is not None and self._resize_start_geom is not None:
            delta = event.globalPosition().toPoint() - self._resize_start_global
            g = QRect(self._resize_start_geom)
            min_w, min_h = 200, 120
            if "L" in self._resize_edge:
                new_x = g.x() + delta.x()
                new_w = g.width() - delta.x()
                if new_w >= min_w:
                    g.setX(new_x); g.setWidth(new_w)
            if "R" in self._resize_edge:
                new_w = g.width() + delta.x()
                if new_w >= min_w:
                    g.setWidth(new_w)
            if "T" in self._resize_edge:
                new_y = g.y() + delta.y()
                new_h = g.height() - delta.y()
                if new_h >= min_h:
                    g.setY(new_y); g.setHeight(new_h)
            if "B" in self._resize_edge:
                new_h = g.height() + delta.y()
                if new_h >= min_h:
                    g.setHeight(new_h)
            self._adjusting = True
            self.setGeometry(g)
            self._adjusting = False
            event.accept()
            return
        # Otherwise: hover-based cursor change so users see the resize affordance
        edge = self._edge_at(event.position().toPoint())
        self.setCursor(self._cursor_for(edge))
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._resize_edge is not None and event.button() == Qt.MouseButton.LeftButton:
            self._resize_edge = None
            self._resize_start_geom = None
            self._resize_start_global = None
            self.setCursor(Qt.CursorShape.ArrowCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event):
        if self._resize_edge is None:
            self.setCursor(Qt.CursorShape.ArrowCursor)
        super().leaveEvent(event)

    # ------- event filter on content widget -------
    # Without this, the content widget eats all mouse events and our edge
    # detection never fires. We install a filter on EVERY descendant when
    # setWidget is called, mapping qualifying edge-zone events into our
    # resize machinery. We also hook childEvent so widgets created/added
    # later (e.g. when panels rebuild themselves) also get filtered.

    def setWidget(self, widget):
        super().setWidget(widget)
        if widget is not None:
            self._install_filter_recursive(widget)

    def _install_filter_recursive(self, widget: QWidget) -> None:
        """Install event filter + enable mouse tracking on widget and all
        descendants. Idempotent — safe to call repeatedly on the same tree."""
        widget.installEventFilter(self)
        widget.setMouseTracking(True)
        for child in widget.findChildren(QWidget):
            child.installEventFilter(self)
            child.setMouseTracking(True)

    def childEvent(self, event):
        # When a child widget is added at any point in the lifetime of the
        # subwindow, install the filter on it + its descendants so the
        # edge-resize keeps working as panels rebuild themselves.
        super().childEvent(event)
        if event.type() == QEvent.Type.ChildAdded:
            child = event.child()
            if isinstance(child, QWidget):
                # Use a 0-ms timer so the child has a chance to be fully
                # constructed before we walk its descendants.
                from PySide6.QtCore import QTimer
                QTimer.singleShot(
                    0, lambda c=child: self._install_filter_recursive(c)
                    if c is not None else None)

    def eventFilter(self, obj, event):
        et = event.type()
        # Map content-widget mouse events into subwindow coords; if they fall
        # within the resize-border ring, hijack them.
        if et == QEvent.Type.MouseMove:
            global_pt = event.globalPosition().toPoint()
            local = self.mapFromGlobal(global_pt)
            if self._resize_edge is not None:
                # Active drag — drive resize directly
                self._handle_resize_drag(global_pt)
                return True
            edge = self._edge_at(local)
            if edge is not None:
                # Set cursor on the actual hovered widget so it's visible
                # (setting on self/subwindow won't override the child's cursor)
                if isinstance(obj, QWidget):
                    obj.setCursor(self._cursor_for(edge))
                self.setCursor(self._cursor_for(edge))
                return False   # let the event propagate
            else:
                # Reset cursor when leaving the edge ring
                if isinstance(obj, QWidget) and obj.cursor().shape() != Qt.CursorShape.ArrowCursor:
                    obj.unsetCursor()
        elif et == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:
                global_pt = event.globalPosition().toPoint()
                local = self.mapFromGlobal(global_pt)
                edge = self._edge_at(local)
                if edge is not None:
                    self._resize_edge = edge
                    self._resize_start_geom = QRect(self.geometry())
                    self._resize_start_global = global_pt
                    return True
        elif et == QEvent.Type.MouseButtonRelease:
            if self._resize_edge is not None:
                self._resize_edge = None
                self._resize_start_geom = None
                self._resize_start_global = None
                self.setCursor(Qt.CursorShape.ArrowCursor)
                if isinstance(obj, QWidget):
                    obj.unsetCursor()
                return True
        return super().eventFilter(obj, event)

    def _handle_resize_drag(self, global_pt: QPoint) -> None:
        if self._resize_start_geom is None or self._resize_start_global is None:
            return
        delta = global_pt - self._resize_start_global
        g = QRect(self._resize_start_geom)
        min_w, min_h = 200, 120
        if "L" in self._resize_edge:
            new_x = g.x() + delta.x()
            new_w = g.width() - delta.x()
            if new_w >= min_w:
                g.setX(new_x); g.setWidth(new_w)
        if "R" in self._resize_edge:
            new_w = g.width() + delta.x()
            if new_w >= min_w:
                g.setWidth(new_w)
        if "T" in self._resize_edge:
            new_y = g.y() + delta.y()
            new_h = g.height() - delta.y()
            if new_h >= min_h:
                g.setY(new_y); g.setHeight(new_h)
        if "B" in self._resize_edge:
            new_h = g.height() + delta.y()
            if new_h >= min_h:
                g.setHeight(new_h)
        self._adjusting = True
        self.setGeometry(g)
        self._adjusting = False


class SnappingMdiArea(QMdiArea):
    """QMdiArea pre-configured for the snapping subwindow workflow."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setActivationOrder(QMdiArea.WindowOrder.StackingOrder)
        self.setOption(QMdiArea.AreaOption.DontMaximizeSubWindowOnActivation, True)
        # User can switch to tabbed view via View menu; default is sub-window.
        self.setViewMode(QMdiArea.ViewMode.SubWindowView)

    def add_form(self, widget: QWidget, title: str, geometry: Optional[QRect] = None) -> SnappingMdiSubWindow:
        """Wrap a content widget in a SnappingMdiSubWindow + custom title bar."""
        from PySide6.QtWidgets import QVBoxLayout
        from .widgets.title_bar import CustomTitleBar
        sub = SnappingMdiSubWindow()
        # Suppress the platform-native title bar — we draw our own
        sub.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)

        container = QWidget()
        container.setObjectName("subWindowFrame")
        v = QVBoxLayout(container)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        title_bar = CustomTitleBar(sub, title=title)
        v.addWidget(title_bar)
        v.addWidget(widget, 1)
        sub.setWidget(container)
        sub.setWindowTitle(title)
        sub.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.addSubWindow(sub)
        if geometry is not None:
            sub.setGeometry(geometry)
        else:
            count = len(self.subWindowList())
            sub.resize(560, 420)
            sub.move(20 + (count - 1) * 26, 20 + (count - 1) * 26)
        sub.show()
        return sub
