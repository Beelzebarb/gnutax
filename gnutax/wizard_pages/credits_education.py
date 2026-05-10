"""Credits sub-page: Education (tuition, student loan interest)."""
from __future__ import annotations

from ._qna_base import QnaSubPage


class CreditsEducationPage(QnaSubPage):
    SIMPLE_TITLE = "Education"
    SIMPLE_SUBTITLE = ("Tuition fees and interest you paid on student loans this "
                       "year — both reduce your tax.")
    ADVANCED_TITLE = "Credits — education (lines 31900, 32300)"
    ADVANCED_SUBTITLE = "Student loan interest + tuition (Schedule 11)."

    def intro_html(self) -> str:
        return ("<p>Tuition comes from your <b>T2202</b> slip from your school. "
                "Student loan interest is only deductible on government loans "
                "(federal/provincial), not bank lines of credit.</p>")

    def questions(self):
        return [
            ("T1", "32300",
             "Did you pay tuition at a college, university, or trade school?",
             "Tuition (Schedule 11) — line 32300",
             "Total eligible tuition from your T2202 slips. Unused amounts "
             "carry forward automatically."),
            ("T1", "31900",
             "Did you pay interest on a government student loan?",
             "Interest paid on student loans — line 31900",
             "Only Canada Student Loan / provincial student loan interest. "
             "Bank lines of credit don't count."),
        ]
