from enum import StrEnum


class ManagedInventoryStatus(StrEnum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    PAUSED = "paused"
    CANCELLED = "cancelled"
