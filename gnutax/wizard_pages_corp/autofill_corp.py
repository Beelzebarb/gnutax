"""Corporate wizard — Auto-fill page.

Mirrors gnutax/wizard_pages/autofill.py but dispatches return_type="corp"
so bulk_fill_for_return uses the T2 + schedule map.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QProgressBar,
                                QPushButton, QVBoxLayout, QWizardPage)

from ..core.paths import forms_cache_dir, returns_dir
from ..core.pdf_fill import bulk_fill_for_return


class AutofillCorpPage(QWizardPage):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self._output_dir: Path | None = None
        self._results = []

        self.setTitle("Fill your forms")
        self.setSubTitle("We'll write your data into the official CRA T2 fillable PDFs.")

        layout = QVBoxLayout(self)

        self.intro = QLabel(
            "<p>Click <b>Fill all forms</b> to populate every cached T2 / schedule "
            "PDF with the values GNUTax computed. Each form is saved separately "
            "to your <b>filled-returns</b> folder.</p>"
            "<p style='color:#8b919e;'>Output PDFs stay editable in Adobe Reader. "
            "Submit via <b>CRA My Business Account → Submit documents</b> or print "
            "and mail. Quebec corporations also need CO-17 filed with Revenu Québec; "
            "Alberta corporations file AT1 with Tax & Revenue Administration.</p>"
        )
        self.intro.setWordWrap(True)
        layout.addWidget(self.intro)

        self.list = QListWidget()
        layout.addWidget(self.list, 1)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        button_row = QHBoxLayout()
        self.fill_btn = QPushButton("Fill all forms")
        self.fill_btn.clicked.connect(self._do_fill)
        button_row.addWidget(self.fill_btn)
        self.open_btn = QPushButton("Open output folder")
        self.open_btn.setProperty("secondary", "true")
        self.open_btn.setEnabled(False)
        self.open_btn.clicked.connect(self._open_folder)
        button_row.addWidget(self.open_btn)
        button_row.addStretch(1)
        layout.addLayout(button_row)

    # ------------------ fill ------------------
    def _do_fill(self):
        year = self.doc.state.year
        source = forms_cache_dir() / str(year)
        # Output: returns/{corp-name-or-default}-{year}-T2-filled/
        stem = (self.doc.state.filing.get("corp_name")
                or self.doc.state.filing.get("name")
                or "corporation").lower().replace(" ", "-")
        output = returns_dir() / f"{stem}-{year}-T2-filled"
        self._output_dir = output

        self.list.clear()
        self.fill_btn.setEnabled(False)
        results = bulk_fill_for_return(self.doc, source, output,
                                       year=year, return_type="corp")
        self._results = results

        ok_count = 0
        for r in results:
            if r.warnings:
                self.list.addItem(
                    f"⚠  {r.dest_path.name}  —  {r.filled_count}/{r.line_field_count} fields filled, {len(r.warnings)} warning(s)"
                )
                for w in r.warnings:
                    self.list.addItem(f"      └─ {w}")
            else:
                ok_count += 1
                self.list.addItem(
                    f"✓  {r.dest_path.name}  —  {r.filled_count}/{r.line_field_count} fields filled"
                )
        if not results:
            self.list.addItem("(no T2 forms in cache — go back to the Forms step)")
        self.list.addItem("")
        self.list.addItem(f"Output folder: {output}")

        self.open_btn.setEnabled(True)
        self.fill_btn.setEnabled(True)

    def _open_folder(self):
        if self._output_dir is None:
            return
        import os, sys
        path = str(self._output_dir)
        try:
            if sys.platform.startswith("win"):
                os.startfile(path)
            elif sys.platform == "darwin":
                os.system(f'open "{path}"')
            else:
                os.system(f'xdg-open "{path}"')
        except Exception:
            pass
