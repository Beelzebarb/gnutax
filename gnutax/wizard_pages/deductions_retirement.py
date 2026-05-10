"""Deductions sub-page: Retirement savings (RRSP, PRPP)."""
from __future__ import annotations

from ._qna_base import QnaSubPage


class DeductionsRetirementPage(QnaSubPage):
    SIMPLE_TITLE = "Retirement savings"
    SIMPLE_SUBTITLE = "RRSP and pension contributions reduce your taxable income."
    ADVANCED_TITLE = "Deductions — retirement savings (lines 20800, 20810)"
    ADVANCED_SUBTITLE = "RRSP and PRPP contributions."

    def intro_html(self) -> str:
        return ("<p>The big one for most people. RRSP contributions are deducted "
                "dollar-for-dollar from your taxable income — leave blank if you "
                "didn't contribute.</p>")

    def questions(self):
        return [
            ("T1", "20800",
             "Did you contribute to an RRSP this year?",
             "RRSP deduction — line 20800",
             "Total of contributions made in 2025 OR in the first 60 days of 2026 "
             "that you're claiming this year. Your RRSP slip shows the amount."),
            ("T1", "20810",
             "Did your employer make PRPP contributions for you?",
             "PRPP employer contributions — line 20810",
             "Pooled Registered Pension Plan — most people leave this blank."),
        ]
