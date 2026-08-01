from enum import StrEnum


class QuoteStatus(StrEnum):
    DRAFT = "draft"
    PENDING_INTERNAL_APPROVAL = "pending_internal_approval"
    APPROVED = "approved"
    SENT = "sent"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CANCELLED = "cancelled"

    @classmethod
    def terminal_statuses(cls) -> frozenset["QuoteStatus"]:
        return frozenset({cls.ACCEPTED, cls.REJECTED, cls.EXPIRED, cls.CANCELLED})

    @classmethod
    def allowed_transitions(cls) -> dict["QuoteStatus", frozenset["QuoteStatus"]]:
        return {
            cls.DRAFT: frozenset({cls.PENDING_INTERNAL_APPROVAL, cls.CANCELLED}),
            cls.PENDING_INTERNAL_APPROVAL: frozenset({cls.APPROVED, cls.DRAFT, cls.CANCELLED}),
            cls.APPROVED: frozenset({cls.SENT, cls.CANCELLED}),
            cls.SENT: frozenset({cls.ACCEPTED, cls.REJECTED, cls.EXPIRED, cls.CANCELLED}),
            cls.ACCEPTED: frozenset(),
            cls.REJECTED: frozenset(),
            cls.EXPIRED: frozenset(),
            cls.CANCELLED: frozenset(),
        }

    def can_transition_to(self, next_status: "QuoteStatus") -> bool:
        return next_status in self.allowed_transitions().get(self, frozenset())
