"""Wizard page 8: Download required CRA forms."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QProgressBar,
                                QPushButton, QVBoxLayout, QWizardPage)

from ..core.form_loader import (FormDownloadController, cached_path,
                                 required_forms_for)


class FormsPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self._ctrl: FormDownloadController | None = None
        self._all_done = False

        self.setTitle("Required CRA forms")
        self.setSubTitle("We'll download the official fillable PDFs for your jurisdiction.")

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        self.intro = QLabel("")
        self.intro.setWordWrap(True)
        layout.addWidget(self.intro)

        self.list = QListWidget()
        layout.addWidget(self.list, 1)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        button_row = QHBoxLayout()
        self.dl_btn = QPushButton("Download missing forms")
        self.dl_btn.clicked.connect(self._start_download)
        button_row.addWidget(self.dl_btn)
        button_row.addStretch(1)
        self.refresh_btn = QPushButton("Refresh list")
        self.refresh_btn.setProperty("secondary", "true")
        self.refresh_btn.clicked.connect(self._refresh)
        button_row.addWidget(self.refresh_btn)
        layout.addLayout(button_row)

        self.status = QLabel("")
        self.status.setStyleSheet("color:#8b919e; font-size:9pt;")
        layout.addWidget(self.status)

    def initializePage(self):
        self._refresh()

    # ------------------ refresh ------------------
    def _refresh(self):
        self.list.clear()
        forms = required_forms_for(self.doc.state)
        cached_count = 0
        for f in forms:
            local = cached_path(f.code, f.year)
            if local is not None:
                cached_count += 1
                self.list.addItem(f"✓  {f.code}    →  {local.name}")
            else:
                self.list.addItem(f"○  {f.code}    →  not cached")
        self.intro.setText(
            f"<p>Required forms for <b>{self.doc.state.province} {self.doc.state.year}</b>: "
            f"<b>{len(forms)}</b> total, <b>{cached_count}</b> already cached.</p>"
            f"<p style='color:#8b919e;'>Download all missing forms before proceeding to "
            f"the auto-fill step.</p>"
        )
        self._all_done = (cached_count == len(forms))
        self.dl_btn.setEnabled(not self._all_done)
        self.completeChanged.emit()

    # ------------------ download ------------------
    def _start_download(self):
        forms = required_forms_for(self.doc.state)
        needed = [f for f in forms if cached_path(f.code, f.year) is None]
        if not needed:
            self._all_done = True
            self.completeChanged.emit()
            return
        if self._ctrl is None:
            self._ctrl = FormDownloadController(self)
            self._ctrl.progress.connect(self._on_progress)
            self._ctrl.form_done.connect(self._on_form_done)
            self._ctrl.error.connect(self._on_error)
            self._ctrl.all_done.connect(self._on_all_done)
        self.progress.setRange(0, len(needed))
        self.progress.setValue(0)
        self.progress.setVisible(True)
        self.dl_btn.setEnabled(False)
        self.status.setText(f"Downloading {len(needed)} forms…")
        self._ctrl.start(needed)

    def _on_progress(self, code: str, done: int, total: int):
        if total > 0:
            self.status.setText(f"Downloading {code} — {done/total:.0%}")

    def _on_form_done(self, code: str, path: str):
        self.progress.setValue(self.progress.value() + 1)

    def _on_error(self, code: str, msg: str):
        self.status.setText(f"Failed: {code} — {msg}")

    def _on_all_done(self, success: int, fail: int):
        self.progress.setVisible(False)
        self.status.setText(f"Done — {success} downloaded, {fail} failed.")
        self._refresh()

    def isComplete(self) -> bool:
        # Allow Next as long as we don't NEED to download anything more
        return True
