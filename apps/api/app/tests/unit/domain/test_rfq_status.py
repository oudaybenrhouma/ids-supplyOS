"""
Unit tests for RFQ status lifecycle transitions.
These tests have no external dependencies.
"""
import pytest

from app.domain.enums.rfq import RFQStatus


class TestRFQStatusTransitions:
    def test_draft_can_submit(self):
        assert RFQStatus.DRAFT.can_transition_to(RFQStatus.SUBMITTED)

    def test_draft_can_cancel(self):
        assert RFQStatus.DRAFT.can_transition_to(RFQStatus.CANCELLED)

    def test_draft_cannot_go_to_quoted(self):
        assert not RFQStatus.DRAFT.can_transition_to(RFQStatus.QUOTED)

    def test_submitted_can_go_in_review(self):
        assert RFQStatus.SUBMITTED.can_transition_to(RFQStatus.IN_REVIEW)

    def test_in_review_can_go_to_quoted(self):
        assert RFQStatus.IN_REVIEW.can_transition_to(RFQStatus.QUOTED)

    def test_quoted_can_convert(self):
        assert RFQStatus.QUOTED.can_transition_to(RFQStatus.CONVERTED)

    def test_converted_is_terminal(self):
        assert RFQStatus.CONVERTED in RFQStatus.terminal_statuses()
        for next_status in RFQStatus:
            assert not RFQStatus.CONVERTED.can_transition_to(next_status)

    def test_cancelled_is_terminal(self):
        assert RFQStatus.CANCELLED in RFQStatus.terminal_statuses()
        for next_status in RFQStatus:
            assert not RFQStatus.CANCELLED.can_transition_to(next_status)


class TestQuoteStatusTransitions:
    def test_quote_transitions(self):
        from app.domain.enums.quote import QuoteStatus

        assert QuoteStatus.DRAFT.can_transition_to(QuoteStatus.PENDING_INTERNAL_APPROVAL)
        assert QuoteStatus.PENDING_INTERNAL_APPROVAL.can_transition_to(QuoteStatus.APPROVED)
        assert QuoteStatus.APPROVED.can_transition_to(QuoteStatus.SENT)
        assert QuoteStatus.SENT.can_transition_to(QuoteStatus.ACCEPTED)
        assert QuoteStatus.SENT.can_transition_to(QuoteStatus.REJECTED)
        assert QuoteStatus.SENT.can_transition_to(QuoteStatus.EXPIRED)

    def test_accepted_is_terminal(self):
        from app.domain.enums.quote import QuoteStatus

        assert QuoteStatus.ACCEPTED in QuoteStatus.terminal_statuses()
        for next_status in QuoteStatus:
            assert not QuoteStatus.ACCEPTED.can_transition_to(next_status)

    def test_cannot_skip_approval(self):
        from app.domain.enums.quote import QuoteStatus

        # Quotes cannot go directly from DRAFT to SENT (must be approved first)
        assert not QuoteStatus.DRAFT.can_transition_to(QuoteStatus.SENT)


class TestOrderStatusTransitions:
    def test_order_flow(self):
        from app.domain.enums.order import OrderStatus

        assert OrderStatus.PENDING.can_transition_to(OrderStatus.CONFIRMED)
        assert OrderStatus.CONFIRMED.can_transition_to(OrderStatus.PROCESSING)
        assert OrderStatus.PROCESSING.can_transition_to(OrderStatus.SHIPPED)
        assert OrderStatus.SHIPPED.can_transition_to(OrderStatus.DELIVERED)

    def test_delivered_is_terminal(self):
        from app.domain.enums.order import OrderStatus

        assert OrderStatus.DELIVERED in OrderStatus.terminal_statuses()

    def test_cannot_unship(self):
        from app.domain.enums.order import OrderStatus

        assert not OrderStatus.SHIPPED.can_transition_to(OrderStatus.PENDING)
