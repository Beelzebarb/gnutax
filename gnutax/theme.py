"""Theme manager — dark/light QSS + persistent toggle.

Switches the QApplication palette + stylesheet at runtime. Persists user
preference via QSettings. Supports system-default (follows OS dark mode if
detected on Windows/macOS), explicit dark, and explicit light.
"""
from __future__ import annotations

from enum import Enum
from typing import Optional

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QPalette, QColor
from PySide6.QtWidgets import QApplication, QMdiSubWindow, QWidget

from .core.paths import resource
from .platform_chrome import apply_dark_titlebar


class Theme(Enum):
    LIGHT = "light"
    DARK = "dark"
    SYSTEM = "system"


_PALETTE_DARK = {
    "Window":          "#0a0b0d",
    "WindowText":      "#e8e8eb",
    "Base":            "#2a2c31",
    "AlternateBase":   "#181a1d",
    "Text":            "#e8e8eb",
    "Button":          "#3a3d44",
    "ButtonText":      "#ffffff",
    "Highlight":       "#4a4d54",        # grey, no blue
    "HighlightedText": "#ffffff",
    "ToolTipBase":     "#181a1d",
    "ToolTipText":     "#e8e8eb",
    "PlaceholderText": "#6c6f76",
    "Link":            "#aab0ba",        # light grey, no blue
}

_PALETTE_LIGHT = {
    "Window":          "#f5f5f7",
    "WindowText":      "#1a1a1a",
    "Base":            "#ffffff",
    "AlternateBase":   "#f5f5f7",
    "Text":            "#1a1a1a",
    "Button":          "#f0f0f3",
    "ButtonText":      "#1a1a1a",
    "Highlight":       "#2c5d8f",
    "HighlightedText": "#ffffff",
    "ToolTipBase":     "#ffffff",
    "ToolTipText":     "#1a1a1a",
    "PlaceholderText": "#909090",
    "Link":            "#2c5d8f",
}


def _detect_system_dark() -> bool:
    """Heuristic: read the application palette's window-vs-text contrast.

    Qt 6.5+ exposes Qt.ColorScheme via QApplication.styleHints().colorScheme(),
    which is the right answer on Windows + macOS. Linux typically reports
    Unknown — fall back to comparing palette luminance.
    """
    app = QApplication.instance()
    if app is None:
        return False
    try:
        scheme = app.styleHints().colorScheme()
        # Qt.ColorScheme.Dark / Light / Unknown
        if scheme.name == "Dark":
            return True
        if scheme.name == "Light":
            return False
    except (AttributeError, RuntimeError):
        pass
    pal = app.palette()
    bg = pal.color(QPalette.ColorRole.Window)
    luminance = (bg.red() * 299 + bg.green() * 587 + bg.blue() * 114) / 1000
    return luminance < 128


def _build_palette(spec: dict) -> QPalette:
    p = QPalette()
    role_map = {
        "Window":          QPalette.ColorRole.Window,
        "WindowText":      QPalette.ColorRole.WindowText,
        "Base":            QPalette.ColorRole.Base,
        "AlternateBase":   QPalette.ColorRole.AlternateBase,
        "Text":            QPalette.ColorRole.Text,
        "Button":          QPalette.ColorRole.Button,
        "ButtonText":      QPalette.ColorRole.ButtonText,
        "Highlight":       QPalette.ColorRole.Highlight,
        "HighlightedText": QPalette.ColorRole.HighlightedText,
        "ToolTipBase":     QPalette.ColorRole.ToolTipBase,
        "ToolTipText":     QPalette.ColorRole.ToolTipText,
        "PlaceholderText": QPalette.ColorRole.PlaceholderText,
        "Link":            QPalette.ColorRole.Link,
    }
    for name, color in spec.items():
        role = role_map.get(name)
        if role is not None:
            p.setColor(role, QColor(color))
    return p


def _read_qss(name: str) -> str:
    path = resource("themes", f"{name}.qss")
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""
    # Substitute icon paths. Qt QSS `image: url(...)` accepts file paths
    # but they must be absolute. Use forward slashes for cross-platform safety.
    icon_dir = resource("themes", "icons").as_posix()
    return text.replace("{ICON_DIR}", icon_dir)


class ThemeManager:
    """Singleton-ish theme manager bound to a QApplication."""

    SETTINGS_KEY = "ui/theme"

    def __init__(self, app: QApplication):
        self.app = app
        self._current: Optional[Theme] = None
        self._tracked_windows: list[QWidget] = []

    def bind_window(self, window: QWidget) -> None:
        """Track a top-level window so its OS title-bar updates with theme changes."""
        if window not in self._tracked_windows:
            self._tracked_windows.append(window)

    def refresh_chrome(self) -> None:
        """Re-apply OS-level title-bar tint to all tracked windows."""
        dark = self._is_effective_dark()
        for w in self._tracked_windows:
            if w is None:
                continue
            apply_dark_titlebar(w, dark)
            # Top-level main window may host MDI subwindows that are themselves
            # native windows on some platforms — apply to them too.
            for child in w.findChildren(QMdiSubWindow):
                apply_dark_titlebar(child, dark)

    def _is_effective_dark(self) -> bool:
        if self._current is Theme.DARK:
            return True
        if self._current is Theme.LIGHT:
            return False
        return _detect_system_dark()

    def saved_preference(self) -> Theme:
        s = QSettings("GNUTax", "GNUTax")
        v = s.value(self.SETTINGS_KEY, "system")
        try:
            return Theme(v)
        except ValueError:
            return Theme.SYSTEM

    def save_preference(self, theme: Theme) -> None:
        s = QSettings("GNUTax", "GNUTax")
        s.setValue(self.SETTINGS_KEY, theme.value)

    def apply(self, theme: Theme) -> None:
        """Apply the given theme to the application."""
        if theme is Theme.SYSTEM:
            effective = Theme.DARK if _detect_system_dark() else Theme.LIGHT
        else:
            effective = theme

        if effective is Theme.DARK:
            self.app.setPalette(_build_palette(_PALETTE_DARK))
            self.app.setStyleSheet(_read_qss("dark"))
        else:
            self.app.setPalette(_build_palette(_PALETTE_LIGHT))
            self.app.setStyleSheet(_read_qss("light"))
        self._current = theme
        self.save_preference(theme)
        # Re-apply OS-level title-bar tint
        self.refresh_chrome()

    def toggle(self) -> Theme:
        """Cycle: system → light → dark → system."""
        current = self._current or self.saved_preference()
        nxt = {Theme.SYSTEM: Theme.LIGHT,
               Theme.LIGHT:  Theme.DARK,
               Theme.DARK:   Theme.SYSTEM}[current]
        self.apply(nxt)
        return nxt

    @property
    def current(self) -> Optional[Theme]:
        return self._current
