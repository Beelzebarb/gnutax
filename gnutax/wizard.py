"""GNUTax wizard — guided page-by-page tax-return entry.

Workflow (PERSONAL):
  1.  Welcome (year + jurisdiction)
  2.  Personal (name, DOB, SIN, marital, dependants, ADDRESS, key flags)
  3.  Carryover (prior-year balances)
  4.  Income — T4 employment slips
  5.  Income — other slips (T5, T4A, etc.)
  6.  Deductions — Retirement savings (RRSP/PRPP)
  7.  Deductions — Work-related (union dues, T2200, clergy)
  8.  Deductions — Care, moving & other (child care, moving, carrying charges)
  9.  Credits — Education (tuition, student loan interest)
  10. Credits — Medical & donations
  11. Credits — Home & life events (FTHB, accessibility, adoption, digital news)
  12. Credits — Pension, disability transfer & refundable
  13. Other forms
  14. Benefits
  15. Review
  16. Forms (download)
  17. Auto-fill
  18. Done

Each wizard supports two display modes:
  - SIMPLE (default) — plain English questions, no line numbers
  - ADVANCED — line numbers and box numbers shown for accountants

A progress indicator at the top of every page shows "Step X of Y".

Three wizard variants:
  - GNUTaxWizardPersonal (T1)
  - GNUTaxWizardCorporate (T2)
  - GNUTaxWizardTrust (T3)

All share a base class that handles mode toggle + progress display.
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                                QWidget, QWizard, QWizardPage)

from .core.return_doc import ReturnDoc


# -----------------------------------------------------------------------
# Mode flag — global (per-wizard-instance, but stored on the doc.state.ui)
# -----------------------------------------------------------------------

def get_mode(doc: ReturnDoc) -> str:
    return doc.state.ui.get("wizard_mode", "simple")

def set_mode(doc: ReturnDoc, mode: str):
    doc.state.ui["wizard_mode"] = mode  # "simple" or "advanced"


# -----------------------------------------------------------------------
# Base wizard with mode toggle + progress bar
# -----------------------------------------------------------------------

class _BaseWizard(QWizard):
    """Common scaffolding: progress indicator, mode toggle, custom styling."""

    mode_changed = Signal(str)  # 'simple' or 'advanced'

    def __init__(self, doc: ReturnDoc, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.setWizardStyle(QWizard.WizardStyle.ModernStyle)
        self.setOption(QWizard.WizardOption.IndependentPages, False)
        self.setOption(QWizard.WizardOption.NoBackButtonOnStartPage, True)
        self.setOption(QWizard.WizardOption.HaveHelpButton, False)
        # Use CustomButton1 slot for the simple/advanced mode toggle —
        # this places it next to the Back/Next/Cancel buttons.
        self.setOption(QWizard.WizardOption.HaveCustomButton1, True)
        self.setMinimumSize(1100, 980)
        self.resize(1100, 980)

        # Wizard-wide stylesheet: every page inherits proper sizing on
        # inputs (QLineEdit/QSpinBox/QComboBox). Without this Qt's defaults
        # render at ~22px which looks cramped against tall labels.
        self.setStyleSheet(self.styleSheet() + """
            QWizardPage {
                padding: 12px 18px;
            }
            QWizardPage QLineEdit,
            QWizardPage QSpinBox,
            QWizardPage QComboBox,
            QWizardPage QDoubleSpinBox {
                min-height: 28px;
                padding: 4px 8px;
                margin: 1px 0;
            }
            QWizardPage QFormLayout {
                qproperty-verticalSpacing: 14;
                qproperty-horizontalSpacing: 22;
            }
            QWizardPage QCheckBox {
                padding: 6px 0;
                spacing: 8px;
            }
            QWizardPage QLabel {
                padding: 0;
            }
        """)

        # Build a progress + mode bar at the top of the wizard
        self._progress_label = QLabel("Step 1 of 1")
        self._progress_label.setStyleSheet(
            "color: #aab1bd; font-size: 10pt; font-weight: 500; padding: 0;"
        )
        self._mode_btn = QPushButton(self._mode_btn_label())
        self._mode_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._mode_btn.setToolTip(
            "Toggle Advanced view — shows official line numbers next to every "
            "question and adds a 🔍 button to each line so you can see the "
            "underlying calculation, formula, and legal authority "
            "(ITA section / provincial statute)."
        )
        self._mode_btn.clicked.connect(self._toggle_mode)
        self._refresh_mode_btn_style()

        # Wire the QWizard CustomButton1 to the mode toggle so it shows
        # next to Back/Next/Cancel
        self.setButtonText(QWizard.WizardButton.CustomButton1, self._mode_btn_label())
        self.customButtonClicked.connect(self._on_custom_button_clicked)
        # Place CustomButton1 on the LEFT of the button row, before the stretch
        self.setButtonLayout([
            QWizard.WizardButton.CustomButton1,
            QWizard.WizardButton.Stretch,
            QWizard.WizardButton.BackButton,
            QWizard.WizardButton.NextButton,
            QWizard.WizardButton.FinishButton,
            QWizard.WizardButton.CancelButton,
        ])

        self.currentIdChanged.connect(self._update_progress)
        self.currentIdChanged.connect(self._normalize_page_spacing)
        # Fire once on first show too — currentIdChanged doesn't emit for the
        # start page, only on subsequent navigation.
        self._initial_normalize_done = False

    def _mode_btn_label(self) -> str:
        mode = get_mode(self.doc)
        # Make the LABEL state what mode you're CURRENTLY in (with an icon)
        # plus what clicking the button will do. The previous "Show line
        # numbers" / "Hide line numbers" was confusing because users
        # couldn't tell if they were already in advanced mode.
        if mode == "advanced":
            return "🔍 Advanced  ·  Click for Simple"
        return "Simple  ·  Click for 🔍 Advanced"

    def _refresh_mode_btn_style(self):
        """Update mode-toggle button + Qt's CustomButton1 to reflect mode visually."""
        mode = get_mode(self.doc)
        if mode == "advanced":
            # Active state: highlighted background, accent border
            qss = """
                QPushButton {
                    background-color: #1e3a5f;
                    color: #cdd6f4;
                    border: 1px solid #74c7ec;
                    border-radius: 6px;
                    padding: 4px 12px;
                    font-size: 9pt;
                    font-weight: 600;
                }
                QPushButton:hover {
                    background-color: #2a4a6e;
                    border-color: #89dceb;
                }
            """
        else:
            qss = """
                QPushButton {
                    background-color: transparent;
                    color: #8b919e;
                    border: 1px solid #3a3d44;
                    border-radius: 6px;
                    padding: 4px 12px;
                    font-size: 9pt;
                }
                QPushButton:hover {
                    background-color: #2a2d35;
                    color: #cdd6f4;
                    border-color: #4a4d54;
                }
            """
        self._mode_btn.setStyleSheet(qss)
        # Apply same style to the QWizard CustomButton1 so the user sees it
        # change in the actual nav row at the bottom of the wizard.
        btn = self.button(QWizard.WizardButton.CustomButton1)
        if btn is not None:
            btn.setStyleSheet(qss)

    def _toggle_mode(self):
        new_mode = "advanced" if get_mode(self.doc) == "simple" else "simple"
        set_mode(self.doc, new_mode)
        self._mode_btn.setText(self._mode_btn_label())
        self.setButtonText(QWizard.WizardButton.CustomButton1,
                            self._mode_btn_label())
        self._refresh_mode_btn_style()
        self.mode_changed.emit(new_mode)
        # Make sure CURRENT page reflects the change — initializePage only
        # fires on first visit to a page, so we need to force-refresh.
        cur = self.currentPage()
        if cur is not None and hasattr(cur, "refresh_mode"):
            cur.refresh_mode(new_mode)
        # Walk every page and force-refresh any with refresh_mode — so when
        # user navigates back to a page, the labels are already correct.
        for pid in self.pageIds():
            page = self.page(pid)
            if page is not None and hasattr(page, "refresh_mode") and page is not cur:
                try:
                    page.refresh_mode(new_mode)
                except Exception:
                    pass

    def _on_custom_button_clicked(self, which):
        """Bridge QWizard's customButtonClicked(int) to our toggle."""
        if which == QWizard.WizardButton.CustomButton1:
            self._toggle_mode()

    def _update_progress(self, _id):
        """Update 'Step X of Y' label; visible pages only."""
        ids = self.pageIds()
        try:
            idx = ids.index(self.currentId())
        except ValueError:
            idx = 0
        self._progress_label.setText(f"Step {idx + 1} of {len(ids)}")

    def showEvent(self, event):
        # Wrap pages BEFORE the first paint so the welcome page doesn't
        # render cramped on initial show.
        if not self._initial_normalize_done:
            self._initial_normalize_done = True
            self._wrap_pages_in_scroll()
            self._normalize_page_spacing()
            from PySide6.QtCore import QTimer
            QTimer.singleShot(0, self._size_to_largest_page)
        super().showEvent(event)

    def _wrap_pages_in_scroll(self):
        """Wrap each page's content in a QScrollArea so pages taller than
        the window scroll instead of cramping. Done once per wizard,
        before first show.
        """
        from PySide6.QtWidgets import (QScrollArea, QWidget, QVBoxLayout,
                                          QFrame, QSizePolicy)
        for pid in self.pageIds():
            page = self.page(pid)
            if page is None:
                continue
            if page.property("_gnutax_scrollwrapped"):
                continue
            # FORCE the page to expand to fill the wizard's content area —
            # Qt's default Preferred policy leaves the page at its natural
            # sizeHint width which can be much smaller than the wizard.
            page.setSizePolicy(QSizePolicy.Policy.Expanding,
                               QSizePolicy.Policy.Expanding)
            page.setMinimumWidth(900)

            existing = page.layout()
            if existing is None:
                continue
            inner = QWidget()
            inner.setLayout(existing)
            inner.setSizePolicy(QSizePolicy.Policy.Expanding,
                                QSizePolicy.Policy.Preferred)
            scroll = QScrollArea()
            scroll.setWidget(inner)
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            scroll.setSizePolicy(QSizePolicy.Policy.Expanding,
                                 QSizePolicy.Policy.Expanding)
            outer = QVBoxLayout()
            outer.setContentsMargins(0, 0, 0, 0)
            outer.addWidget(scroll)
            page.setLayout(outer)
            page.setProperty("_gnutax_scrollwrapped", True)

    def _size_to_largest_page(self):
        """Walk every page, compute its sizeHint, and resize the wizard
        to fit the largest page (so no page is cramped). Adds margin for
        the wizard chrome (title bar + Back/Next buttons + banner).
        """
        max_w = 0
        max_h = 0
        for pid in self.pageIds():
            page = self.page(pid)
            if page is None:
                continue
            page.adjustSize()
            hint = page.sizeHint()
            max_w = max(max_w, hint.width())
            max_h = max(max_h, hint.height())
        # Add chrome: title bar (~40), banner/page-title (~120),
        # nav buttons (~70), spacing/padding (~30) = ~260
        chrome_h = 260
        chrome_w = 120
        target_w = max(self.minimumWidth(), max_w + chrome_w)
        target_h = max(self.minimumHeight(), max_h + chrome_h)
        # Cap at 92% of available screen if a screen exists
        from PySide6.QtGui import QGuiApplication
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            if avail.width() > 0 and avail.height() > 0:
                target_w = min(target_w, int(avail.width() * 0.92))
                target_h = min(target_h, int(avail.height() * 0.92))
        # Always resize (don't just grow) — user may have resized smaller
        self.resize(target_w, target_h)

    def _normalize_page_spacing(self, _id=None):
        """Walk the current page's layouts and bump spacing on every
        QFormLayout / box-layout. Done at navigation time and on first
        show so existing pages get breathing room without per-page edits.
        """
        from PySide6.QtWidgets import (QFormLayout, QVBoxLayout, QHBoxLayout,
                                          QGridLayout, QLineEdit, QSpinBox,
                                          QComboBox, QDoubleSpinBox)
        page = self.currentPage()
        if page is None:
            return

        # Top-level page layout: ensure decent outer margins
        top = page.layout()
        if top is not None:
            m = top.contentsMargins()
            if m.left() < 14 or m.right() < 14:
                top.setContentsMargins(
                    max(m.left(), 14), max(m.top(), 12),
                    max(m.right(), 14), max(m.bottom(), 12)
                )
            if isinstance(top, (QVBoxLayout, QHBoxLayout)) and top.spacing() < 10:
                top.setSpacing(12)

        def walk(layout):
            if layout is None:
                return
            if isinstance(layout, QFormLayout):
                if layout.verticalSpacing() < 12:
                    layout.setVerticalSpacing(14)
                if layout.horizontalSpacing() < 16:
                    layout.setHorizontalSpacing(22)
                # Form-layout content margins: give some breathing room
                m = layout.contentsMargins()
                if m.top() < 4:
                    layout.setContentsMargins(m.left(), 4, m.right(), 4)
            elif isinstance(layout, (QVBoxLayout, QHBoxLayout)):
                if layout.spacing() < 8:
                    layout.setSpacing(12)
            elif isinstance(layout, QGridLayout):
                if layout.verticalSpacing() < 8:
                    layout.setVerticalSpacing(10)
            for i in range(layout.count()):
                item = layout.itemAt(i)
                if item is None:
                    continue
                child_layout = item.layout()
                if child_layout is not None:
                    walk(child_layout)
                w = item.widget()
                if w is not None and w.layout() is not None:
                    walk(w.layout())
        walk(page.layout())

        # Ensure inputs have a reasonable minimum height (Qt default ~22px)
        for cls in (QLineEdit, QSpinBox, QComboBox, QDoubleSpinBox):
            for w in page.findChildren(cls):
                if w.minimumHeight() < 28:
                    w.setMinimumHeight(28)

    def progress_label(self) -> QLabel:
        return self._progress_label

    def mode_button(self) -> QPushButton:
        return self._mode_btn


# -----------------------------------------------------------------------
# Mixin / helper for pages: header bar with progress + mode toggle
# -----------------------------------------------------------------------

class WizardHeaderMixin:
    """Pages can call build_header() to create a top header with progress/mode."""

    def build_header(self, wizard: _BaseWizard) -> QWidget:
        bar = QWidget()
        h = QHBoxLayout(bar)
        h.setContentsMargins(0, 0, 0, 8)
        h.setSpacing(10)
        # Progress label is owned by wizard, so we re-host the same widget per
        # page via a QLabel reference. Easier: clone its current text + bind.
        progress = QLabel(wizard.progress_label().text())
        progress.setStyleSheet("color: #aab1bd; font-size: 10pt; font-weight: 500;")
        wizard.progress_label().textChanged = None  # no-op — Qt keeps it auto
        # We bind to the wizard's currentIdChanged so each page header refreshes
        wizard.currentIdChanged.connect(lambda _id, lbl=progress, w=wizard: lbl.setText(w.progress_label().text()))
        h.addWidget(progress)
        h.addStretch(1)
        # Mode toggle button
        mode_btn = QPushButton(wizard._mode_btn_label())
        mode_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        mode_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6b7280;
                border: 1px solid #3a3d44;
                border-radius: 6px;
                padding: 4px 12px;
                font-size: 9pt;
            }
            QPushButton:hover {
                background-color: #2a2d35;
                color: #cdd6f4;
            }
        """)
        def toggle():
            wizard._toggle_mode()
            mode_btn.setText(wizard._mode_btn_label())
        mode_btn.clicked.connect(toggle)
        h.addWidget(mode_btn)
        return bar


# -----------------------------------------------------------------------
# Personal wizard (T1)
# -----------------------------------------------------------------------

class GNUTaxWizardPersonal(_BaseWizard):
    """Personal T1 wizard."""

    PAGE_WELCOME = 0
    PAGE_PERSONAL = 1
    PAGE_CARRYOVER = 2
    PAGE_T4 = 3
    PAGE_OTHER_SLIPS = 4
    PAGE_DED_RETIREMENT = 5
    PAGE_DED_WORK = 6
    PAGE_DED_OTHER = 7
    PAGE_CRED_EDUCATION = 8
    PAGE_CRED_MEDICAL = 9
    PAGE_CRED_HOME_LIFE = 10
    PAGE_CRED_PENSION_OTHER = 11
    PAGE_OTHER_FORMS = 12
    PAGE_BENEFITS = 13
    PAGE_REVIEW = 14
    PAGE_FORMS = 15
    PAGE_AUTOFILL = 16
    PAGE_DONE = 17

    # Backwards-compat aliases for any code still referencing old IDs
    PAGE_DEDUCTIONS = PAGE_DED_RETIREMENT
    PAGE_CREDITS = PAGE_CRED_EDUCATION

    def __init__(self, doc: ReturnDoc, parent=None):
        super().__init__(doc, parent)
        self.setWindowTitle("GNUTax — Personal return (T1)")

        from .wizard_pages.welcome import WelcomePage
        from .wizard_pages.personal import PersonalPage
        from .wizard_pages.carryover import CarryoverPage
        from .wizard_pages.t4 import T4Page
        from .wizard_pages.other_slips import OtherSlipsPage
        from .wizard_pages.deductions_retirement import DeductionsRetirementPage
        from .wizard_pages.deductions_work import DeductionsWorkPage
        from .wizard_pages.deductions_other import DeductionsOtherPage
        from .wizard_pages.credits_education import CreditsEducationPage
        from .wizard_pages.credits_medical import CreditsMedicalPage
        from .wizard_pages.credits_home_life import CreditsHomeLifePage
        from .wizard_pages.credits_pension_other import CreditsPensionOtherPage
        from .wizard_pages.benefits import BenefitsPage
        from .wizard_pages.other_forms import OtherFormsPage
        from .wizard_pages.review import ReviewPage
        from .wizard_pages.forms import FormsPage
        from .wizard_pages.autofill import AutofillPage
        from .wizard_pages.done import DonePage

        self.setPage(self.PAGE_WELCOME,            WelcomePage(doc))
        self.setPage(self.PAGE_PERSONAL,           PersonalPage(doc))
        self.setPage(self.PAGE_CARRYOVER,          CarryoverPage(doc))
        self.setPage(self.PAGE_T4,                 T4Page(doc))
        self.setPage(self.PAGE_OTHER_SLIPS,        OtherSlipsPage(doc))
        self.setPage(self.PAGE_DED_RETIREMENT,     DeductionsRetirementPage(doc))
        self.setPage(self.PAGE_DED_WORK,           DeductionsWorkPage(doc))
        self.setPage(self.PAGE_DED_OTHER,          DeductionsOtherPage(doc))
        self.setPage(self.PAGE_CRED_EDUCATION,     CreditsEducationPage(doc))
        self.setPage(self.PAGE_CRED_MEDICAL,       CreditsMedicalPage(doc))
        self.setPage(self.PAGE_CRED_HOME_LIFE,     CreditsHomeLifePage(doc))
        self.setPage(self.PAGE_CRED_PENSION_OTHER, CreditsPensionOtherPage(doc))
        self.setPage(self.PAGE_OTHER_FORMS,        OtherFormsPage(doc))
        self.setPage(self.PAGE_BENEFITS,           BenefitsPage(doc))
        self.setPage(self.PAGE_REVIEW,             ReviewPage(doc))
        self.setPage(self.PAGE_FORMS,              FormsPage(doc))
        self.setPage(self.PAGE_AUTOFILL,           AutofillPage(doc))
        self.setPage(self.PAGE_DONE,               DonePage(doc))

        self.setStartId(self.PAGE_WELCOME)


# Backwards-compat alias
GNUTaxWizard = GNUTaxWizardPersonal


# -----------------------------------------------------------------------
# Corporate wizard (T2) — placeholder pages, expand iteratively
# -----------------------------------------------------------------------

class GNUTaxWizardCorporate(_BaseWizard):
    """Corporate T2 wizard."""

    def __init__(self, doc: ReturnDoc, parent=None):
        super().__init__(doc, parent)
        self.setWindowTitle("GNUTax — Corporate return (T2)")

        from .wizard_pages_corp.welcome_corp import WelcomeCorpPage
        from .wizard_pages_corp.identification_corp import IdentificationCorpPage
        from .wizard_pages_corp.financials_corp import FinancialsCorpPage
        from .wizard_pages_corp.review_corp import ReviewCorpPage
        from .wizard_pages_corp.autofill_corp import AutofillCorpPage
        from .wizard_pages_corp.done_corp import DoneCorpPage

        self.setPage(0, WelcomeCorpPage(doc))
        self.setPage(1, IdentificationCorpPage(doc))
        self.setPage(2, FinancialsCorpPage(doc))
        self.setPage(3, ReviewCorpPage(doc))
        self.setPage(4, AutofillCorpPage(doc))
        self.setPage(5, DoneCorpPage(doc))
        self.setStartId(0)


# -----------------------------------------------------------------------
# Trust wizard (T3)
# -----------------------------------------------------------------------

class GNUTaxWizardTrust(_BaseWizard):
    """Trust T3 wizard."""

    def __init__(self, doc: ReturnDoc, parent=None):
        super().__init__(doc, parent)
        self.setWindowTitle("GNUTax — Trust return (T3)")

        from .wizard_pages_trust.welcome_trust import WelcomeTrustPage
        from .wizard_pages_trust.identification_trust import IdentificationTrustPage
        from .wizard_pages_trust.income_trust import IncomeTrustPage
        from .wizard_pages_trust.review_trust import ReviewTrustPage
        from .wizard_pages_trust.autofill_trust import AutofillTrustPage
        from .wizard_pages_trust.done_trust import DoneTrustPage

        self.setPage(0, WelcomeTrustPage(doc))
        self.setPage(1, IdentificationTrustPage(doc))
        self.setPage(2, IncomeTrustPage(doc))
        self.setPage(3, ReviewTrustPage(doc))
        self.setPage(4, AutofillTrustPage(doc))
        self.setPage(5, DoneTrustPage(doc))
        self.setStartId(0)


# -----------------------------------------------------------------------
# Convenience launcher
# -----------------------------------------------------------------------

def launch_wizard(doc: Optional[ReturnDoc] = None,
                  engine=None,
                  parent=None,
                  return_type: str = "personal") -> tuple[QWizard, ReturnDoc]:
    """Create a wizard for the given return type."""
    if doc is None:
        doc = ReturnDoc(engine=engine)
    if return_type == "corporate":
        w = GNUTaxWizardCorporate(doc, parent=parent)
    elif return_type == "trust":
        w = GNUTaxWizardTrust(doc, parent=parent)
    else:
        w = GNUTaxWizardPersonal(doc, parent=parent)
    return w, doc
