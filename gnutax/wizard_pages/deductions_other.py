"""Deductions sub-page: Care, moving & other."""
from __future__ import annotations

from ._qna_base import QnaSubPage


class DeductionsOtherPage(QnaSubPage):
    SIMPLE_TITLE = "Care, moving & other"
    SIMPLE_SUBTITLE = ("Less common deductions — child care, moving, "
                       "investment costs, and catch-all.")
    ADVANCED_TITLE = ("Deductions — child care, moving, carrying charges "
                      "(lines 21400-23200)")
    ADVANCED_SUBTITLE = "Various deductions; leave blank if not applicable."

    def intro_html(self) -> str:
        return ("<p>These usually only apply to specific situations. Skip any "
                "that don't fit your year.</p>")

    def questions(self):
        return [
            ("T1", "21400",
             "Did you pay for daycare, nanny, after-school care, or summer camp?",
             "Child care expenses (T778) — line 21400",
             "Receipts from licensed providers required. Per-child caps apply "
             "($8,000 under 7, $5,000 ages 7-15)."),
            ("T1", "21500",
             "Did you pay for disability supports — attendant care or assistive devices?",
             "Disability supports deduction (T929) — line 21500",
             "Costs that allowed you to work, go to school, or do research. "
             "Different from medical expenses."),
            ("T1", "21900",
             "Did you move at least 40 km closer to a new job or school this year?",
             "Moving expenses (T1-M) — line 21900",
             "Eligible costs: movers, transportation, temporary lodging, "
             "selling old home. Distance-tested."),
            ("T1", "22100",
             "Did you pay interest or fees on investments held outside an RRSP/TFSA?",
             "Carrying charges, interest expenses — line 22100",
             "Investment loan interest, account fees, accountant/legal fees "
             "for investments. Not for RRSPs or TFSAs."),
            ("T1", "21700",
             "Did you have a business investment loss this year?",
             "Allowable business investment loss — line 21700",
             "Loss on shares of a small business corporation or related debt. "
             "Most filers leave this blank."),
            ("T1", "23200",
             "Any other deductions not listed elsewhere?",
             "Other deductions — line 23200",
             "Catch-all: legal fees to collect support, retroactive lump-sum "
             "averaging, etc. Most filers leave blank."),
        ]
