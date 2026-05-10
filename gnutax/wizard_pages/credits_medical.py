"""Credits sub-page: Medical expenses & charitable donations."""
from __future__ import annotations

from ._qna_base import QnaSubPage


class CreditsMedicalPage(QnaSubPage):
    SIMPLE_TITLE = "Medical expenses & donations"
    SIMPLE_SUBTITLE = ("Money you spent on health care or gave to charity — "
                       "both can lower your tax.")
    ADVANCED_TITLE = "Credits — medical & donations (lines 33099, 34900)"
    ADVANCED_SUBTITLE = "Medical expenses + Schedule 9 donations."

    def intro_html(self) -> str:
        return ("<p>Add up <b>all</b> the receipts. Medical only counts above "
                "3% of net income or $2,759 (whichever is less). Charitable "
                "donations need a registered-charity receipt — most slips will "
                "say so.</p>")

    def questions(self):
        return [
            ("T1", "33099",
             "How much did you and your family pay for medical expenses?",
             "Medical expenses (self & family) — line 33099",
             "Prescriptions, dental, vision, premiums, travel for treatment, "
             "etc. Don't include anything reimbursed by insurance."),
            ("T1", "34900",
             "How much did you donate to registered charities?",
             "Donations (Schedule 9) — line 34900",
             "Total of all charitable donation receipts. Federal credit is 15% "
             "on the first $200, 29% (or 33%) on the rest."),
        ]
