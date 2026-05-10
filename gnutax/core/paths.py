"""Cross-platform application data paths.

Resolves user-data, cache, and form-storage directories per OS conventions:
  - Windows: %APPDATA%\\GNUTax (data), %LOCALAPPDATA%\\GNUTax\\Cache (cache)
  - macOS:   ~/Library/Application Support/GNUTax, ~/Library/Caches/GNUTax
  - Linux:   ~/.config/gnutax (XDG_CONFIG_HOME), ~/.cache/gnutax (XDG_CACHE_HOME)

Frozen-binary safe — uses sys.frozen + sys._MEIPASS detection for PyInstaller
and bundle-relative resource resolution for read-only resources (themes, dist).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


APP_NAME = "GNUTax"


def _is_frozen() -> bool:
    """True under any frozen-bundle backend (PyInstaller, Nuitka, etc.)."""
    if getattr(sys, "frozen", False):
        return True
    # Nuitka exposes a top-level __compiled__ attribute on the main module.
    # Best-effort detection — covers Nuitka standalone + onefile builds.
    try:
        import __main__  # noqa
        if hasattr(__main__, "__compiled__"):
            return True
    except Exception:
        pass
    return False


def bundle_root() -> Path:
    """Read-only resource root — where bundled data (data/personal/, lib/rates/, etc.) lives.

    Resolution rules in order:

      1. PyInstaller onefile:    sys._MEIPASS is set to the runtime extraction dir.
      2. Nuitka onefile:         no _MEIPASS; sys.frozen=True; the bundled data is
                                  extracted next to __file__ in a temp dir, NOT next
                                  to sys.executable. Resolve via __file__.
      3. Nuitka standalone:      data sits next to the binary; resolve via __file__
                                  (which lands inside the package dir).
      4. Source run:             project root (parent of gnutax/).

    The previous implementation fell back to `Path(sys.executable).parent` for
    frozen-but-no-MEIPASS, which is wrong for Nuitka onefile (the executable is
    the original onefile binary, not the extraction dir). Resolving through
    __file__ works for every backend EXCEPT PyInstaller onefile, hence the
    explicit _MEIPASS check first.
    """
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)              # PyInstaller onefile
    # Everything else (Nuitka in any mode, source) — paths.py is at
    # gnutax/core/paths.py, so three parents up gives the project / extraction root.
    return Path(__file__).resolve().parent.parent.parent


def user_data_dir() -> Path:
    """Per-user writable data directory (settings, downloaded forms cache index)."""
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        p = Path(base) / APP_NAME
    elif sys.platform == "darwin":
        p = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
        p = Path(base) / APP_NAME.lower()
    p.mkdir(parents=True, exist_ok=True)
    return p


def user_cache_dir() -> Path:
    """Per-user cache directory (downloaded form PDFs)."""
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        p = Path(base) / APP_NAME / "Cache"
    elif sys.platform == "darwin":
        p = Path.home() / "Library" / "Caches" / APP_NAME
    else:
        base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
        p = Path(base) / APP_NAME.lower()
    p.mkdir(parents=True, exist_ok=True)
    return p


def forms_cache_dir() -> Path:
    """Cache for downloaded canada.ca forms (PDFs).

    Layout: {cache}/forms/{year}/{form_code}/{filename}.pdf
    """
    p = user_cache_dir() / "forms"
    p.mkdir(parents=True, exist_ok=True)
    return p


def returns_dir() -> Path:
    """User's saved tax-return files (.gnutax JSON)."""
    p = user_data_dir() / "returns"
    p.mkdir(parents=True, exist_ok=True)
    return p


def data_dir() -> Path:
    """Compiled data root (rates + per-return-type form sets) — read-only."""
    return bundle_root() / "data"


def forms_dir(return_type: str = "personal") -> Path:
    """Per-return-type compiled forms directory.

    Args:
        return_type: "personal" / "corp" / "trust"
    """
    return data_dir() / return_type


# Backwards-compat aliases for any caller still using the old names.
def dist_dir() -> Path:
    """DEPRECATED — use forms_dir('personal'). Kept for backwards compat."""
    return forms_dir("personal")


def bundled_forms_dir() -> Path:
    """Read-only forms cache shipped with GNUTax (docs/forms/) if present.

    Each subdir is one form code (e.g. '5000-r', 'on428'). PDFs use the
    year-suffix convention from CRA: '5000-r-fill-25e.pdf' for tax year 2025.

    NOTE: docs/ is not bundled into release binaries — this dir will not
    exist in production. Form-loader code falls through to canada.ca download.
    """
    return bundle_root() / "docs" / "forms"


def rates_dir() -> Path:
    """Rate-table files — bundled, read-only. Lives at data/rates/."""
    return data_dir() / "rates"


def resource(*parts: str) -> Path:
    """Resolve a bundled resource path (theme files, icons, etc.)."""
    return bundle_root() / "gnutax" / "resources" / Path(*parts)
