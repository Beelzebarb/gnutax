"""Deductions sub-page: Work, union & professional."""
from __future__ import annotations

from ._qna_base import QnaSubPage


class DeductionsWorkPage(QnaSubPage):
    SIMPLE_TITLE = "Work-related deductions"
    SIMPLE_SUBTITLE = "Union dues, employment expenses, and a few specific occupations."
    ADVANCED_TITLE = "Deductions — employment (lines 21200, 22900, 23100)"
    ADVANCED_SUBTITLE = "Union dues, T2200 employment expenses, clergy residence."

    def intro_html(self) -> str:
        return ("<p>Things you paid out of pocket because of your job. "
                "Union/professional dues are usually printed on your T4 in box 44 — "
                "if so, leave it blank, we already have it.</p>")

    def questions(self):
        return [
            ("T1", "21200",
             "Did you pay union or professional dues out of pocket?",
             "Annual union, professional dues — line 21200",
             "Only enter dues NOT already in box 44 of your T4. Most union dues "
             "are auto-deducted by your employer and shown on the T4."),
            ("T1", "22900",
             "Did your employer give you a T2200 form for work-from-home or job expenses?",
             "Employment expenses (T777) — line 22900",
             "You need a signed T2200 from your employer authorizing the deduction. "
             "Covers home office, vehicle, supplies, etc."),
            ("T1", "23100",
             "Are you a member of clergy claiming a residence deduction?",
             "Clergy residence deduction — line 23100",
             "Requires Form T1223 signed by your employer. Skip if not clergy."),
        ]
