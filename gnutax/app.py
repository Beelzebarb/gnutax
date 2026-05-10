"""GNUTax application bootstrap — splash → launcher → wizard → MDI."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from engine.compute import Engine

from .core.return_doc import ReturnDoc, ReturnState
from .mainwindow import MainWindow
from .splash import SplashScreen, LauncherDialog, ReturnType
from .theme import Theme, ThemeManager


def run() -> int:
    QApplication.setOrganizationName("GNUTax")
    QApplication.setApplicationName("GNUTax")
    QApplication.setApplicationDisplayName("GNUTax")

    app = QApplication.instance() or QApplication(sys.argv)
    app.setWindowIcon(QIcon())
    app.setAttribute(Qt.ApplicationAttribute.AA_DontShowIconsInMenus, False)

    theme_mgr = ThemeManager(app)
    theme_mgr.apply(theme_mgr.saved_preference())

    # Step 1: Splash screen — pick return type
    splash = SplashScreen()
    if splash.exec() != SplashScreen.DialogCode.Accepted:
        return 0
    return_type = splash.selected_type
    if return_type is None:
        return 0

    # Step 2: Launcher — open existing or start new?
    launcher = LauncherDialog(return_type.value)
    if launcher.exec() != LauncherDialog.DialogCode.Accepted:
        return 0

    if launcher.choice == "open":
        return _open_existing_return(app, theme_mgr, return_type)
    else:
        return _start_new_return(app, theme_mgr, return_type)


def _open_existing_return(app: QApplication, theme_mgr: ThemeManager,
                          return_type: ReturnType) -> int:
    """Open an existing .gnutax file and show the MDI workspace."""
    from .core.paths import returns_dir

    path, _ = QFileDialog.getOpenFileName(
        None,
        f"Open {return_type.value} return",
        str(returns_dir()),
        "GNUTax returns (*.gnutax *.json)"
    )
    if not path:
        # User cancelled — re-prompt with splash
        return run()

    engine = _create_engine(default_year(return_type), return_type)
    win = _build_main_window(engine, theme_mgr, return_type)
    try:
        win.doc.load(Path(path))
    except Exception as e:
        QMessageBox.critical(None, "Couldn't open file", str(e))
        return 1
    win.show()
    theme_mgr.refresh_chrome()
    return app.exec()


def _start_new_return(app: QApplication, theme_mgr: ThemeManager,
                      return_type: ReturnType) -> int:
    """Launch the wizard for the chosen type. After wizard, open MDI."""
    from .wizard import (GNUTaxWizardPersonal, GNUTaxWizardCorporate,
                         GNUTaxWizardTrust)

    year = default_year(return_type)
    engine = _create_engine(year, return_type)
    doc = ReturnDoc(state=ReturnState(year=year, province="ON"),
                    engine=engine,
                    engine_factory=lambda y: _create_engine(y, return_type))

    if return_type == ReturnType.PERSONAL:
        wizard = GNUTaxWizardPersonal(doc)
    elif return_type == ReturnType.CORPORATE:
        wizard = GNUTaxWizardCorporate(doc)
    else:
        wizard = GNUTaxWizardTrust(doc)

    if wizard.exec() != wizard.DialogCode.Accepted:
        # Cancelled — exit
        return 0

    # Wizard finished — open MDI with the prepared return
    win = _build_main_window(engine, theme_mgr, return_type, doc=doc)
    win.show()
    theme_mgr.refresh_chrome()
    return app.exec()


def _build_main_window(engine, theme_mgr, return_type: ReturnType,
                        doc: Optional[ReturnDoc] = None) -> MainWindow:
    """Construct MainWindow. Pass return_type if MainWindow accepts it
    (backwards-compatible fallback if not)."""
    factory = lambda y: _create_engine(y, return_type)
    try:
        win = MainWindow(engine, theme_mgr,
                          engine_factory=factory,
                          return_type=return_type.value,
                          doc=doc)
    except TypeError:
        # MainWindow may not yet accept return_type / doc kwargs — fall back
        win = MainWindow(engine, theme_mgr, engine_factory=factory)
        if doc is not None:
            win.doc = doc  # type: ignore[attr-defined]
    theme_mgr.bind_window(win)
    return win


def _return_type_key(return_type: Optional[ReturnType]) -> str:
    """ReturnType enum -> data/<key>/ subdir name."""
    if return_type == ReturnType.CORPORATE:
        return "corp"
    if return_type == ReturnType.TRUST:
        return "trust"
    return "personal"


def _available_years(return_type: Optional[ReturnType] = None) -> list[int]:
    from .core.paths import forms_dir
    target = forms_dir(_return_type_key(return_type))
    years = []
    if target.exists():
        for yd in target.iterdir():
            if yd.is_dir() and yd.name.isdigit():
                years.append(int(yd.name))
    return sorted(years)


def default_year(return_type: Optional[ReturnType] = None) -> int:
    years = _available_years(return_type)
    return max(years) if years else 2025


def _create_engine(year: int, return_type: Optional[ReturnType] = None) -> Engine:
    """Build an Engine for the given tax year + return type.

    All compiled data lives under data/ — rates/ is shared, forms are split
    into personal/, corp/, trust/ subdirs.
    """
    from .core.paths import data_dir
    return Engine(year=year,
                  return_type=_return_type_key(return_type),
                  data_dir=data_dir())


if __name__ == "__main__":
    sys.exit(run())
