"""Credits sub-page: Pension income, disability transfer & refundable."""
from __future__ import annotations

from ._qna_base import QnaSubPage


class CreditsPensionOtherPage(QnaSubPage):
    SIMPLE_TITLE = "Pension, disability transfer & refundable"
    SIMPLE_SUBTITLE = ("A handful of credits for pensioners, caregivers, and "
                       "specific roles like teachers.")
    ADVANCED_TITLE = ("Credits — pension, disability transfer, refundable "
                      "(lines 31400, 31800, 45350, 46900)")
    ADVANCED_SUBTITLE = ("Pension amount + DTC transfer + Canada Training "
                         "Credit + teacher supply credit.")

    def intro_html(self) -> str:
        return ("<p>The disability amount for yourself and basic personal "
                "amounts already auto-fill from your earlier flags. These are "
                "the extras for specific situations.</p>")

    def questions(self):
        return [
            ("T1", "31400",
             "Did you receive eligible pension income (RRIF, annuity, employer pension)?",
             "Pension income amount — line 31400",
             "Up to $2,000 credit on first $2,000 of eligible pension income. "
             "Doesn't include CPP/QPP or OAS — those are separate."),
            ("T1", "31800",
             "Is someone you support DTC-eligible and transferring their disability amount to you?",
             "Disability amount transferred from a dependant — line 31800",
             "Spouse, child, parent, etc. who has a CRA-approved DTC certificate "
             "but doesn't need to use the full amount themselves."),
            ("T1", "45350",
             "Do you have a Canada Training Credit balance to claim?",
             "Canada training credit — line 45350",
             "Refundable. Build up $250/year if eligible income; claim when you "
             "pay tuition. CRA tracks your balance — check My Account."),
            ("T1", "46900",
             "Are you a teacher or early-childhood educator claiming the supply credit?",
             "Teacher's school supply credit — line 46900",
             "Refundable. 25% of up to $1,000 of out-of-pocket classroom "
             "supplies. Need a written certification from your employer."),
        ]
