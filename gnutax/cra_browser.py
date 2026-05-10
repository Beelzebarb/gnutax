"""Embedded CRA reference browser.

A QWebEngineView pointed at canada.ca / CRA pages. Useful for:
  - Looking up form definitions (forms search, line-by-line guides)
  - Reading ITA section text
  - Logging into My Account to check balance / NOA / RRSP room
  - Uploading the auto-filled PDFs we generated through "Submit documents"

The user logs in themselves and CRA's own session/MFA flow runs in the
QWebEngineView profile — same as any browser. We do not intercept or
scrape their session; this is just an in-app browser pointed at CRA.
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QUrl
from PySide6.QtGui import QAction
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (QHBoxLayout, QLineEdit, QMainWindow, QPushButton,
                                QToolBar, QVBoxLayout, QWidget)


CRA_BOOKMARKS = [
    ("Forms search",        "https://www.canada.ca/en/revenue-agency/services/forms-publications.html"),
    ("T1 General guide",    "https://www.canada.ca/en/revenue-agency/services/forms-publications/tax-packages-years/general-income-tax-benefit-package.html"),
    ("Line-by-line guide",  "https://www.canada.ca/en/revenue-agency/services/tax/individuals/topics/about-your-tax-return/tax-return/completing-a-tax-return.html"),
    ("My Account login",    "https://www.canada.ca/en/revenue-agency/services/e-services/cra-login-services.html"),
    ("Income Tax Act",      "https://laws-lois.justice.gc.ca/eng/acts/i-3.3/"),
]


class CraReferenceWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("GNUTax — CRA reference")
        self.resize(1100, 800)

        self.view = QWebEngineView()

        toolbar = QToolBar()
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        back = QAction("◀", self)
        back.triggered.connect(self.view.back)
        toolbar.addAction(back)

        fwd = QAction("▶", self)
        fwd.triggered.connect(self.view.forward)
        toolbar.addAction(fwd)

        reload = QAction("↻", self)
        reload.triggered.connect(self.view.reload)
        toolbar.addAction(reload)

        toolbar.addSeparator()

        self.url_bar = QLineEdit()
        self.url_bar.returnPressed.connect(self._load_url)
        toolbar.addWidget(self.url_bar)

        toolbar.addSeparator()

        # Quick bookmarks
        for label, url in CRA_BOOKMARKS:
            a = QAction(label, self)
            a.triggered.connect(lambda _checked=False, u=url: self.view.setUrl(QUrl(u)))
            toolbar.addAction(a)

        self.setCentralWidget(self.view)

        self.view.urlChanged.connect(lambda u: self.url_bar.setText(u.toString()))
        self.view.setUrl(QUrl(CRA_BOOKMARKS[0][1]))

    def _load_url(self):
        text = self.url_bar.text().strip()
        if not text.startswith("http"):
            text = "https://" + text
        self.view.setUrl(QUrl(text))
