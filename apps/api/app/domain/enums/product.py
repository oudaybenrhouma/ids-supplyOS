from enum import StrEnum


class ProductVisibility(StrEnum):
    PUBLIC = "public"
    CUSTOMER_VISIBLE = "customer_visible"
    INTERNAL_ONLY = "internal_only"
    INACTIVE = "inactive"
    DISCONTINUED = "discontinued"


class ProductStatus(StrEnum):
    ACTIVE = "active"
    DRAFT = "draft"
    ARCHIVED = "archived"
