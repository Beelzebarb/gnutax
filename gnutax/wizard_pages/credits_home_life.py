"""Credits sub-page: Home purchase & big life events."""
from __future__ import annotations

from ._qna_base import QnaSubPage


class CreditsHomeLifePage(QnaSubPage):
    SIMPLE_TITLE = "Home & life events"
    SIMPLE_SUBTITLE = ("First-time home buyers, accessibility renos, "
                       "adoptions, and digital news — all credit-eligible.")
    ADVANCED_TITLE = ("Credits — home & life events "
                      "(lines 31270, 31285, 31300, 31350)")
    ADVANCED_SUBTITLE = "Specific-situation non-refundable credits."

    def intro_html(self) -> str:
        return ("<p>These are situational — most filers won't have any of "
                "these in a given year. Skip what doesn't apply.</p>")

    def questions(self):
        return [
            ("T1", "31270",
             "Did you buy your first home this year?",
             "First-time home buyer's amount — line 31270",
             "Up to $10,000 credit if neither you nor your spouse owned a home "
             "in the previous 4 years."),
            ("T1", "31285",
             "Did you do accessibility renovations for a senior or DTC-eligible person?",
             "Home accessibility expenses — line 31285",
             "Walk-in tubs, ramps, grab bars, etc. — for someone 65+ OR "
             "DTC-eligible. Up to $20,000 expenses, 15% credit."),
            ("T1", "31300",
             "Did you adopt a child this year?",
             "Adoption expenses — line 31300",
             "Eligible adoption fees, travel, document costs. Per-child cap."),
            ("T1", "31350",
             "Did you subscribe to a Canadian digital news service?",
             "Digital news subscription — line 31350",
             "Subscriptions to qualifying Canadian journalism outlets. "
             "Provider must be on CRA's qualified list."),
        ]
