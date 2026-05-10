"""GNUTax MainWindow — orchestrates the app: menus, MDI workspace, theme,
form-download progress, file open/save."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (QFileDialog, QLabel, QMainWindow, QMessageBox,
                                QProgressBar, QStatusBar, QWidget)

from .core.form_loader import FormDownloadController, required_forms_for, cached_path
from .core.paths import returns_dir
from .core.return_doc import ReturnDoc, ReturnState
from .forms.base import FormPanel
from .forms.filing_info import FilingInfoPanel
from .forms.summary import SummaryPanel
from .snapping_mdi import SnappingMdiArea
from .theme import Theme, ThemeManager
from .widgets.slips_panel import SlipsPanel


class MainWindow(QMainWindow):
    def __init__(self, engine, theme_mgr: ThemeManager,
                 engine_factory=None,
                 return_type: str = "personal",
                 doc: Optional[ReturnDoc] = None,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.engine = engine
        self.theme_mgr = theme_mgr
        self.return_type = return_type  # 'personal' / 'corporate' / 'trust'
        # Reuse doc from wizard if provided, otherwise fresh one
        if doc is not None:
            self.doc = doc
            # Re-bind engine + factory in case caller didn't
            self.doc._engine = engine
            self.doc._engine_factory = engine_factory
            self.doc._dirty = True
        else:
            self.doc = ReturnDoc(engine=engine, engine_factory=engine_factory)
        self._download_ctrl: Optional[FormDownloadController] = None

        nice = {"personal": "T1 Personal", "corporate": "T2 Corporate",
                "trust": "T3 Trust"}.get(return_type, "GNUTax")
        self.setWindowTitle(f"GNUTax — {nice}")
        self.resize(1400, 880)

        self.mdi = SnappingMdiArea()
        self.setCentralWidget(self.mdi)

        # Status bar with progress + form-cache info
        self._status = QStatusBar()
        self.setStatusBar(self._status)
        self._progress = QProgressBar()
        self._progress.setMaximumWidth(200)
        self._progress.setVisible(False)
        self._status.addPermanentWidget(self._progress)
        self._status_label = QLabel("Ready")
        self._status.addPermanentWidget(self._status_label)

        self._build_menus()

        # Doc-driven status updates
        self.doc.computed.connect(self._update_status)
        self.doc.filing_changed.connect(self._update_status)
        self.doc.file_path_changed.connect(self._update_window_title)

        self._open_starter_layout()
        self._update_status()
        self._update_window_title()

    # ---------- menu wiring ----------

    def _build_menus(self):
        mb = self.menuBar()

        file_menu = mb.addMenu("&File")
        a_new = QAction("&New return", self)
        a_new.setShortcut(QKeySequence.StandardKey.New)
        a_new.triggered.connect(self.action_new)
        file_menu.addAction(a_new)

        a_open = QAction("&Open…", self)
        a_open.setShortcut(QKeySequence.StandardKey.Open)
        a_open.triggered.connect(self.action_open)
        file_menu.addAction(a_open)

        a_save = QAction("&Save", self)
        a_save.setShortcut(QKeySequence.StandardKey.Save)
        a_save.triggered.connect(self.action_save)
        file_menu.addAction(a_save)

        a_save_as = QAction("Save &as…", self)
        a_save_as.setShortcut(QKeySequence.StandardKey.SaveAs)
        a_save_as.triggered.connect(self.action_save_as)
        file_menu.addAction(a_save_as)

        file_menu.addSeparator()
        a_exit = QAction("E&xit", self)
        a_exit.setShortcut(QKeySequence.StandardKey.Quit)
        a_exit.triggered.connect(self.close)
        file_menu.addAction(a_exit)

        # Forms menu — shows/hides specific form windows
        forms_menu = mb.addMenu("F&orms")
        for label, form_code, kw in [
            ("Filer info",          "_filing", {}),
            ("Summary",             "_summary", {}),
            ("Slips",               "_slips", {}),
            ("Provincial benefits", "_benefits", {}),
            ("Calibrate to NOA",    "_noa_calibrate", {}),
            ("T1 General",          "T1", {}),
            ("Schedule 3 — Capital gains", "SCHEDULE_3", {}),
            ("Schedule 5 — Amounts for spouse / dependants", "SCHEDULE_5", {}),
            ("Schedule 9 — Donations", "SCHEDULE_9", {}),
            ("Schedule 11 — Tuition", "SCHEDULE_11", {}),
            ("Form 428 (provincial)", "_form_428", {}),
            ("T2 Corporation",      "T2", {}),
            ("T3 Trust",            "T3", {}),
        ]:
            a = QAction(label, self)
            a.triggered.connect(lambda _checked=False, fc=form_code: self.open_form(fc))
            forms_menu.addAction(a)

        forms_menu.addSeparator()
        a_dl = QAction("&Download forms for this jurisdiction", self)
        a_dl.triggered.connect(self.action_download_forms)
        forms_menu.addAction(a_dl)
        a_fill = QAction("&Auto-fill all CRA PDFs from current return", self)
        a_fill.triggered.connect(self.action_autofill_pdfs)
        forms_menu.addAction(a_fill)
        a_show_cache = QAction("&Show forms cache folder", self)
        a_show_cache.triggered.connect(self.action_show_cache)
        forms_menu.addAction(a_show_cache)

        # Wizard
        a_wizard = QAction("Start &guided wizard…", self)
        a_wizard.setShortcut("Ctrl+Shift+W")
        a_wizard.triggered.connect(self.action_launch_wizard)
        file_menu.insertAction(file_menu.actions()[0], a_wizard)
        file_menu.insertSeparator(file_menu.actions()[1])

        # CRA reference browser
        a_cra = QAction("Open CRA reference &browser", self)
        a_cra.triggered.connect(self.action_open_cra_browser)
        forms_menu.addAction(a_cra)

        # View menu — theme + MDI mode
        view_menu = mb.addMenu("&View")
        a_theme_sys = QAction("Theme: System", self)
        a_theme_sys.triggered.connect(lambda: self.theme_mgr.apply(Theme.SYSTEM))
        view_menu.addAction(a_theme_sys)
        a_theme_lt = QAction("Theme: Light", self)
        a_theme_lt.triggered.connect(lambda: self.theme_mgr.apply(Theme.LIGHT))
        view_menu.addAction(a_theme_lt)
        a_theme_dk = QAction("Theme: Dark", self)
        a_theme_dk.triggered.connect(lambda: self.theme_mgr.apply(Theme.DARK))
        view_menu.addAction(a_theme_dk)
        view_menu.addSeparator()
        a_mode_sub = QAction("MDI: Free windows", self)
        a_mode_sub.triggered.connect(lambda: self.mdi.setViewMode(self.mdi.ViewMode.SubWindowView))
        view_menu.addAction(a_mode_sub)
        a_mode_tab = QAction("MDI: Tabbed", self)
        a_mode_tab.triggered.connect(lambda: self.mdi.setViewMode(self.mdi.ViewMode.TabbedView))
        view_menu.addAction(a_mode_tab)
        view_menu.addSeparator()
        a_explainer = QAction("🔍 Show calculation breakdown…", self)
        a_explainer.setShortcut("Ctrl+Shift+E")
        a_explainer.setToolTip(
            "Pick any line on any form and see how its value was computed: "
            "the formula, every input that fed in, and the legal authority "
            "(ITA section / provincial statute) for it."
        )
        a_explainer.triggered.connect(self.action_open_explainer)
        view_menu.addAction(a_explainer)
        view_menu.addSeparator()
        a_tile = QAction("Tile windows", self)
        a_tile.triggered.connect(self.mdi.tileSubWindows)
        view_menu.addAction(a_tile)
        a_cascade = QAction("Cascade windows", self)
        a_cascade.triggered.connect(self.mdi.cascadeSubWindows)
        view_menu.addAction(a_cascade)
        a_close_all = QAction("Close all windows", self)
        a_close_all.triggered.connect(self.mdi.closeAllSubWindows)
        view_menu.addAction(a_close_all)

        # Help
        help_menu = mb.addMenu("&Help")
        a_about = QAction("&About GNUTax", self)
        a_about.triggered.connect(self._about)
        help_menu.addAction(a_about)

    # ---------- starter layout ----------

    def _open_starter_layout(self):
        """Open default windows sized to fit content within a 1400px-wide app."""
        filing = FilingInfoPanel(self.doc)
        sw_filing = self.mdi.add_form(filing, "Filer information")
        sw_filing.setGeometry(10, 10, 400, 410)

        summary = SummaryPanel(self.doc)
        sw_summary = self.mdi.add_form(summary, "Summary")
        sw_summary.setGeometry(420, 10, 380, 410)

        slips = SlipsPanel(self.doc)
        sw_slips = self.mdi.add_form(slips, "Slips")
        sw_slips.setGeometry(10, 430, 790, 320)

        t1 = FormPanel(self.doc, "T1", title="T1 General")
        sw_t1 = self.mdi.add_form(t1, "T1 General")
        sw_t1.setGeometry(810, 10, 570, 740)

    def open_form(self, form_code: str):
        """Open (or focus) a form by its code."""
        # Special pseudo-codes for the non-engine widgets
        if form_code == "_filing":
            self.mdi.add_form(FilingInfoPanel(self.doc), "Filer information")
            return
        if form_code == "_summary":
            self.mdi.add_form(SummaryPanel(self.doc), "Summary")
            return
        if form_code == "_slips":
            self.mdi.add_form(SlipsPanel(self.doc), "Slips")
            return
        if form_code == "_benefits":
            from .widgets.benefits_panel import BenefitsPanel
            self.mdi.add_form(BenefitsPanel(self.doc), "Provincial benefits")
            return
        if form_code == "_noa_calibrate":
            from .widgets.noa_calibrate_panel import NOACalibratePanel
            self.mdi.add_form(NOACalibratePanel(self.doc), "Calibrate to NOA")
            return
        if form_code == "_form_428":
            form_code = f"FORM_428_{self.doc.state.province}"
        # If a window for this form already exists, focus it
        for sub in self.mdi.subWindowList():
            if sub.windowTitle().startswith(form_code):
                self.mdi.setActiveSubWindow(sub)
                return
        title = self._title_for(form_code)
        panel = FormPanel(self.doc, form_code, title=title)
        self.mdi.add_form(panel, title)

    # ---------- calculation explainer ----------

    def action_open_explainer(self):
        """Open a dialog letting the user pick a form/line and see its breakdown."""
        from .widgets.line_explainer import LineExplainerPanel
        from .widgets.explain_button import LineExplainerDialog
        # Quick chooser: pick a form, then a line. Default to the most common
        # interesting line for the user's return type.
        defaults = {
            "personal": ("T1", "23600"),         # net income
            "corporate": ("T2", "550"),           # SBD
            "trust": ("T3", "TAX_PAYABLE"),
        }
        default_form, default_line = defaults.get(self.return_type, ("T1", "23600"))

        # Open with a sensible default — the user can navigate the tree to
        # explore other lines, or use the right-click menu on any TaxLineEdit
        # in any form panel for direct access.
        dlg = LineExplainerDialog(self.doc, default_form, default_line, parent=self)
        dlg.show()

    @staticmethod
    def _title_for(form_code: str) -> str:
        nice = {
            "T1": "T1 General",
            "T2": "T2 Corporation",
            "T3": "T3 Trust",
            "SCHEDULE_3": "Schedule 3 — Capital Gains",
            "SCHEDULE_5": "Schedule 5 — Spouse & Dependants",
            "SCHEDULE_9": "Schedule 9 — Donations",
            "SCHEDULE_11": "Schedule 11 — Tuition",
        }
        if form_code.startswith("FORM_428_"):
            return f"Form 428 ({form_code.split('_')[-1]})"
        return nice.get(form_code, form_code)

    # ---------- file actions ----------

    def action_new(self):
        if not self._confirm_discard_unsaved():
            return
        self.mdi.closeAllSubWindows()
        self.doc.state = ReturnState()
        self.doc._cached_result = None
        self.doc._dirty = True
        self.doc._file_path = None
        self.doc._modified_since_save = False
        self.doc.filing_changed.emit()
        self.doc.slips_changed.emit()
        self.doc.file_path_changed.emit()
        self._open_starter_layout()

    def action_open(self):
        if not self._confirm_discard_unsaved():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open return", str(returns_dir()),
                                              "GNUTax returns (*.gnutax);;All files (*)")
        if not path:
            return
        try:
            self.doc.load(Path(path))
        except Exception as e:
            QMessageBox.critical(self, "Open failed", f"Could not open file:\n{e}")
            return
        self.mdi.closeAllSubWindows()
        self._open_starter_layout()

    def action_save(self):
        if self.doc.file_path is None:
            self.action_save_as()
            return
        try:
            self.doc.save()
        except Exception as e:
            QMessageBox.critical(self, "Save failed", f"Could not save file:\n{e}")

    def action_save_as(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save return as",
                                              str(returns_dir() / "return.gnutax"),
                                              "GNUTax returns (*.gnutax)")
        if not path:
            return
        try:
            self.doc.save(Path(path))
        except Exception as e:
            QMessageBox.critical(self, "Save failed", f"Could not save file:\n{e}")

    def _confirm_discard_unsaved(self) -> bool:
        if not self.doc.modified:
            return True
        ans = QMessageBox.question(
            self, "Unsaved changes",
            "The current return has unsaved changes. Discard them?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save)
        if ans == QMessageBox.StandardButton.Save:
            self.action_save()
            return not self.doc.modified
        return ans == QMessageBox.StandardButton.Discard

    # ---------- form download ----------

    def action_download_forms(self):
        forms = required_forms_for(self.doc.state)
        # Skip ones already cached
        needed = [f for f in forms if cached_path(f.code, f.year) is None]
        if not needed:
            QMessageBox.information(self, "All forms cached",
                                    f"All {len(forms)} required forms are already cached "
                                    f"for {self.doc.state.province} {self.doc.state.year}.")
            return
        if self._download_ctrl is None:
            self._download_ctrl = FormDownloadController(self)
            self._download_ctrl.progress.connect(self._on_dl_progress)
            self._download_ctrl.form_done.connect(self._on_dl_form_done)
            self._download_ctrl.error.connect(self._on_dl_error)
            self._download_ctrl.all_done.connect(self._on_dl_all_done)
        self._progress.setRange(0, len(needed))
        self._progress.setValue(0)
        self._progress.setVisible(True)
        self._status_label.setText(f"Downloading {len(needed)} forms…")
        self._download_ctrl.start(needed)

    def _on_dl_progress(self, code: str, done: int, total: int):
        if total > 0:
            self._status_label.setText(f"Downloading {code}: {done/total:.0%}")
        else:
            self._status_label.setText(f"Downloading {code}…")

    def _on_dl_form_done(self, code: str, path: str):
        self._progress.setValue(self._progress.value() + 1)
        self._status_label.setText(f"Got {code}")

    def _on_dl_error(self, code: str, msg: str):
        self._status_label.setText(f"Failed: {code} — {msg}")

    def _on_dl_all_done(self, success: int, fail: int):
        self._progress.setVisible(False)
        self._status_label.setText(f"Forms: {success} downloaded, {fail} failed")

    def action_show_cache(self):
        from .core.paths import forms_cache_dir
        import os, sys
        path = forms_cache_dir()
        if sys.platform.startswith("win"):
            os.startfile(str(path))
        elif sys.platform == "darwin":
            os.system(f'open "{path}"')
        else:
            os.system(f'xdg-open "{path}"')

    # ---------- status / title ----------

    def _update_status(self):
        refund = self.doc.line("T1", "48400")
        balance = self.doc.line("T1", "48500")
        if refund > 0:
            self._status_label.setText(f"Refund ${refund:,.2f}  ·  {self.doc.state.year} {self.doc.state.province}")
        elif balance > 0:
            self._status_label.setText(f"Balance owing ${balance:,.2f}  ·  {self.doc.state.year} {self.doc.state.province}")
        else:
            self._status_label.setText(f"{self.doc.state.year} {self.doc.state.province}")

    def _update_window_title(self):
        marker = " *" if self.doc.modified else ""
        self.setWindowTitle(f"GNUTax — {self.doc.title()}{marker}")

    def action_launch_wizard(self):
        """Open the guided-entry wizard. Edits flow into this MainWindow's doc."""
        from .wizard import GNUTaxWizard
        w = GNUTaxWizard(self.doc, parent=self)
        w.exec()

    def action_autofill_pdfs(self):
        from pathlib import Path
        from .core.paths import forms_cache_dir, returns_dir
        from .core.pdf_fill import bulk_fill_for_return
        year = self.doc.state.year
        source = forms_cache_dir() / str(year)
        if not source.exists():
            QMessageBox.warning(self, "No forms cached",
                                "Download forms for this jurisdiction first "
                                "(Forms → Download forms…).")
            return
        stem = (self.doc.state.filing.get("last_name") or "return").lower().replace(" ", "-")
        output = returns_dir() / f"{stem}-{year}-filled"
        results = bulk_fill_for_return(self.doc, source, output, year=year)
        ok = sum(1 for r in results if not r.warnings)
        QMessageBox.information(
            self, "Auto-fill complete",
            f"Filled {ok}/{len(results)} forms.\n\nOutput: {output}")

    def action_open_cra_browser(self):
        try:
            from .cra_browser import CraReferenceWindow
        except ImportError as e:
            QMessageBox.warning(self, "CRA browser unavailable",
                                f"QtWebEngine not available: {e}")
            return
        if not hasattr(self, "_cra_window") or self._cra_window is None:
            self._cra_window = CraReferenceWindow(self)
        self._cra_window.show()
        self._cra_window.raise_()
        self._cra_window.activateWindow()

    def _about(self):
        QMessageBox.about(self, "About GNUTax",
                          "<h3>GNUTax</h3>"
                          "<p>Free Canadian tax software.</p>"
                          "<p>Computes T1 (personal), T2 (corporate), T3 (trust) returns "
                          "with full federal + provincial detail across 13 jurisdictions.</p>"
                          "<p style='color:#888'>Built with PySide6.</p>")

    # ---------- close handler ----------

    def closeEvent(self, ev):
        if not self._confirm_discard_unsaved():
            ev.ignore()
            return
        ev.accept()
