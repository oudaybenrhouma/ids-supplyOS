from enum import StrEnum


class RFQStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    IN_REVIEW = "in_review"
    QUOTED = "quoted"
    CONVERTED = "converted"
    CANCELLED = "cancelled"

    @classmethod
    def terminal_statuses(cls) -> frozenset["RFQStatus"]:
        return frozenset({cls.CONVERTED, cls.CANCELLED})

    @classmethod
    def allowed_transitions(cls) -> dict["RFQStatus", frozenset["RFQStatus"]]:
        return {
            cls.DRAFT: frozenset({cls.SUBMITTED, cls.CANCELLED}),
            cls.SUBMITTED: frozenset({cls.IN_REVIEW, cls.CANCELLED}),
            cls.IN_REVIEW: frozenset({cls.QUOTED, cls.CANCELLED}),
            cls.QUOTED: frozenset({cls.CONVERTED, cls.CANCELLED}),
            cls.CONVERTED: frozenset(),
            cls.CANCELLED: frozenset(),
        }

    def can_transition_to(self, next_status: "RFQStatus") -> bool:
        return next_status in self.allowed_transitions().get(self, frozenset())
