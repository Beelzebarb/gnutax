"""Platform-specific window-chrome tweaks.

On Windows, uses the DWM API to force the app's title bar to dark/light to
match our internal theme. Without this, the title bar follows Windows' system
theme regardless of which theme the user picked inside GNUTax.

DWMWA_USE_IMMERSIVE_DARK_MODE constants:
  - Windows 10 build 19041+ (1909):     attribute 20
  - Windows 10 build 17763 (1809):      attribute 19  (older fallback)
  - Windows 11:                          attribute 20

Cross-platform-safe: no-op on macOS / Linux. macOS title bar follows
system appearance automatically; for a fully unified look there we'd need
NSWindow titlebarAppearsTransparent or a frameless custom title bar — left
for later.
"""
from __future__ import annotations

import sys
from typing import Iterable

from PySide6.QtWidgets import QWidget


def apply_dark_titlebar(window: QWidget, dark: bool) -> bool:
    """Force the OS-rendered title bar to dark/light mode.

    Returns True on success, False otherwise. Failures are non-fatal.
    """
    if not sys.platform.startswith("win"):
        return False
    if not window.isWindow():
        return False
    try:
        import ctypes
        from ctypes import wintypes

        # Make sure the native handle exists
        hwnd = int(window.winId())
        if hwnd == 0:
            return False
        dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
        DwmSetWindowAttribute = dwmapi.DwmSetWindowAttribute
        DwmSetWindowAttribute.argtypes = [
            wintypes.HWND, wintypes.DWORD,
            ctypes.c_void_p, wintypes.DWORD,
        ]
        DwmSetWindowAttribute.restype = ctypes.c_long  # HRESULT

        value = ctypes.c_int(1 if dark else 0)
        # Try the modern attribute (Win10 1909+, Win11)
        rv = DwmSetWindowAttribute(
            hwnd, 20, ctypes.byref(value), ctypes.sizeof(value)
        )
        if rv != 0:
            # Fall back to the 1809-era attribute number
            rv = DwmSetWindowAttribute(
                hwnd, 19, ctypes.byref(value), ctypes.sizeof(value)
            )
        return rv == 0
    except Exception:
        return False


def apply_dark_titlebar_to_all(windows: Iterable[QWidget], dark: bool) -> None:
    """Convenience wrapper — apply to every top-level + every MDI subwindow."""
    for w in windows:
        apply_dark_titlebar(w, dark)
        # Force a redraw so the title bar repaints immediately
        try:
            w.update()
            # On some Windows builds the title bar doesn't repaint until the
            # window's visible state changes. Hide-then-show forces it.
            if w.isVisible():
                w.hide()
                w.show()
        except Exception:
            pass


def is_windows_11() -> bool:
    """Best-effort detection — Windows 11 reports as build >= 22000."""
    if not sys.platform.startswith("win"):
        return False
    try:
        import platform
        return int(platform.version().split(".")[-1]) >= 22000
    except Exception:
        return False
