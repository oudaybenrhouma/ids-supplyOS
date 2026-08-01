from enum import StrEnum


class OrderStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    PARTIALLY_SHIPPED = "partially_shipped"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

    @classmethod
    def terminal_statuses(cls) -> frozenset["OrderStatus"]:
        return frozenset({cls.DELIVERED, cls.CANCELLED})

    @classmethod
    def allowed_transitions(cls) -> dict["OrderStatus", frozenset["OrderStatus"]]:
        return {
            cls.PENDING: frozenset({cls.CONFIRMED, cls.CANCELLED}),
            cls.CONFIRMED: frozenset({cls.PROCESSING, cls.CANCELLED}),
            cls.PROCESSING: frozenset({cls.PARTIALLY_SHIPPED, cls.SHIPPED, cls.CANCELLED}),
            cls.PARTIALLY_SHIPPED: frozenset({cls.SHIPPED, cls.DELIVERED}),
            cls.SHIPPED: frozenset({cls.DELIVERED}),
            cls.DELIVERED: frozenset(),
            cls.CANCELLED: frozenset(),
        }

    def can_transition_to(self, next_status: "OrderStatus") -> bool:
        return next_status in self.allowed_transitions().get(self, frozenset())
