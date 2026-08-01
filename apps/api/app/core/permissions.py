"""
Role-Based Access Control (RBAC) definitions and permission checks.
All roles, permissions, and checks are centralized here.
"""
from __future__ import annotations

from enum import StrEnum
from typing import Collection


class UserRole(StrEnum):
    # ---- IDS Internal ----
    IDS_ADMIN = "IDS_ADMIN"
    IDS_MANAGER = "IDS_MANAGER"
    IDS_SALES = "IDS_SALES"
    IDS_ENGINEER = "IDS_ENGINEER"
    IDS_WAREHOUSE = "IDS_WAREHOUSE"
    IDS_SUPPORT = "IDS_SUPPORT"
    # ---- Customer ----
    CUSTOMER_ADMIN = "CUSTOMER_ADMIN"
    CUSTOMER_BUYER = "CUSTOMER_BUYER"
    CUSTOMER_APPROVER = "CUSTOMER_APPROVER"
    CUSTOMER_HSE = "CUSTOMER_HSE"
    CUSTOMER_MAINTENANCE = "CUSTOMER_MAINTENANCE"
    # ---- Future ----
    SUPPLIER_USER = "SUPPLIER_USER"
    PARTNER_USER = "PARTNER_USER"


# ------------------------------------------------------------------ #
# Role groupings
# ------------------------------------------------------------------ #

IDS_INTERNAL_ROLES: frozenset[UserRole] = frozenset(
    {
        UserRole.IDS_ADMIN,
        UserRole.IDS_MANAGER,
        UserRole.IDS_SALES,
        UserRole.IDS_ENGINEER,
        UserRole.IDS_WAREHOUSE,
        UserRole.IDS_SUPPORT,
    }
)

CUSTOMER_ROLES: frozenset[UserRole] = frozenset(
    {
        UserRole.CUSTOMER_ADMIN,
        UserRole.CUSTOMER_BUYER,
        UserRole.CUSTOMER_APPROVER,
        UserRole.CUSTOMER_HSE,
        UserRole.CUSTOMER_MAINTENANCE,
    }
)

ALL_ROLES: frozenset[UserRole] = IDS_INTERNAL_ROLES | CUSTOMER_ROLES | {
    UserRole.SUPPLIER_USER,
    UserRole.PARTNER_USER,
}


# ------------------------------------------------------------------ #
# Permission definitions
# ------------------------------------------------------------------ #

class Permission(StrEnum):
    # Catalogue
    CATALOGUE_READ = "catalogue:read"
    CATALOGUE_WRITE = "catalogue:write"
    CATALOGUE_MANAGE = "catalogue:manage"
    # RFQ
    RFQ_CREATE = "rfq:create"
    RFQ_READ_OWN = "rfq:read:own"
    RFQ_READ_ALL = "rfq:read:all"
    RFQ_REVIEW = "rfq:review"
    RFQ_MANAGE = "rfq:manage"
    # Quote
    QUOTE_CREATE = "quote:create"
    QUOTE_READ_OWN = "quote:read:own"
    QUOTE_READ_ALL = "quote:read:all"
    QUOTE_APPROVE = "quote:approve"
    QUOTE_SEND = "quote:send"
    QUOTE_ACCEPT = "quote:accept"
    QUOTE_READ_INTERNAL = "quote:read:internal"   # cost/margin — never customer
    # Order
    ORDER_READ_OWN = "order:read:own"
    ORDER_READ_ALL = "order:read:all"
    ORDER_MANAGE = "order:manage"
    # Compliance
    COMPLIANCE_READ = "compliance:read"
    COMPLIANCE_WRITE = "compliance:write"
    COMPLIANCE_MANAGE = "compliance:manage"
    # CRM
    CRM_READ = "crm:read"
    CRM_WRITE = "crm:write"
    # Inventory
    INVENTORY_READ = "inventory:read"
    INVENTORY_MANAGE = "inventory:manage"
    # Users / Admin
    USER_READ = "user:read"
    USER_MANAGE = "user:manage"
    ORG_READ = "org:read"
    ORG_MANAGE = "org:manage"
    # AI
    AI_USE = "ai:use"
    AI_MANAGE = "ai:manage"
    # Audit
    AUDIT_READ = "audit:read"
    # Dashboard
    DASHBOARD_READ = "dashboard:read"
    DASHBOARD_INTERNAL = "dashboard:internal"
    # Documents / Files
    DOCUMENTS_READ = "documents:read"
    DOCUMENTS_WRITE = "documents:write"
    DOCUMENTS_MANAGE = "documents:manage"


# ------------------------------------------------------------------ #
# Role → permission mapping
# ------------------------------------------------------------------ #

ROLE_PERMISSIONS: dict[UserRole, frozenset[Permission]] = {
    UserRole.IDS_ADMIN: frozenset(Permission),  # all permissions

    UserRole.IDS_MANAGER: frozenset({
        Permission.CATALOGUE_READ, Permission.CATALOGUE_WRITE, Permission.CATALOGUE_MANAGE,
        Permission.RFQ_READ_ALL, Permission.RFQ_REVIEW, Permission.RFQ_MANAGE,
        Permission.QUOTE_CREATE, Permission.QUOTE_READ_ALL, Permission.QUOTE_APPROVE,
        Permission.QUOTE_SEND, Permission.QUOTE_READ_INTERNAL,
        Permission.ORDER_READ_ALL, Permission.ORDER_MANAGE,
        Permission.COMPLIANCE_READ, Permission.COMPLIANCE_WRITE, Permission.COMPLIANCE_MANAGE,
        Permission.CRM_READ, Permission.CRM_WRITE,
        Permission.INVENTORY_READ, Permission.INVENTORY_MANAGE,
        Permission.USER_READ,
        Permission.ORG_READ, Permission.ORG_MANAGE,
        Permission.AI_USE,
        Permission.AUDIT_READ,
        Permission.DASHBOARD_READ, Permission.DASHBOARD_INTERNAL,
        Permission.DOCUMENTS_READ, Permission.DOCUMENTS_WRITE, Permission.DOCUMENTS_MANAGE,
    }),

    UserRole.IDS_SALES: frozenset({
        Permission.CATALOGUE_READ, Permission.CATALOGUE_WRITE,
        Permission.RFQ_CREATE, Permission.RFQ_READ_ALL, Permission.RFQ_REVIEW,
        Permission.QUOTE_CREATE, Permission.QUOTE_READ_ALL, Permission.QUOTE_SEND,
        Permission.QUOTE_READ_INTERNAL,
        Permission.ORDER_READ_ALL,
        Permission.COMPLIANCE_READ,
        Permission.CRM_READ, Permission.CRM_WRITE,
        Permission.INVENTORY_READ,
        Permission.ORG_READ, Permission.USER_READ,
        Permission.AI_USE,
        Permission.DASHBOARD_READ, Permission.DASHBOARD_INTERNAL,
        Permission.DOCUMENTS_READ, Permission.DOCUMENTS_WRITE,
    }),

    UserRole.IDS_ENGINEER: frozenset({
        Permission.CATALOGUE_READ, Permission.CATALOGUE_WRITE,
        Permission.RFQ_READ_ALL, Permission.RFQ_REVIEW,
        Permission.QUOTE_READ_ALL,
        Permission.ORDER_READ_ALL,
        Permission.COMPLIANCE_READ, Permission.COMPLIANCE_WRITE, Permission.COMPLIANCE_MANAGE,
        Permission.INVENTORY_READ,
        Permission.ORG_READ,
        Permission.AI_USE,
        Permission.DASHBOARD_READ,
        Permission.DOCUMENTS_READ, Permission.DOCUMENTS_WRITE, Permission.DOCUMENTS_MANAGE,
    }),

    UserRole.IDS_WAREHOUSE: frozenset({
        Permission.CATALOGUE_READ,
        Permission.ORDER_READ_ALL, Permission.ORDER_MANAGE,
        Permission.INVENTORY_READ, Permission.INVENTORY_MANAGE,
        Permission.DASHBOARD_READ,
        Permission.DOCUMENTS_READ,
    }),

    UserRole.IDS_SUPPORT: frozenset({
        Permission.CATALOGUE_READ,
        Permission.RFQ_READ_ALL,
        Permission.QUOTE_READ_ALL,
        Permission.ORDER_READ_ALL,
        Permission.COMPLIANCE_READ,
        Permission.ORG_READ, Permission.USER_READ,
        Permission.CRM_READ,
        Permission.DASHBOARD_READ,
        Permission.DOCUMENTS_READ,
    }),

    UserRole.CUSTOMER_ADMIN: frozenset({
        Permission.CATALOGUE_READ,
        Permission.RFQ_CREATE, Permission.RFQ_READ_OWN,
        Permission.QUOTE_READ_OWN, Permission.QUOTE_ACCEPT,
        Permission.ORDER_READ_OWN,
        Permission.COMPLIANCE_READ,
        Permission.INVENTORY_READ,
        Permission.ORG_READ, Permission.USER_READ, Permission.USER_MANAGE,
        Permission.DASHBOARD_READ,
        Permission.DOCUMENTS_READ, Permission.DOCUMENTS_WRITE,
    }),

    UserRole.CUSTOMER_BUYER: frozenset({
        Permission.CATALOGUE_READ,
        Permission.RFQ_CREATE, Permission.RFQ_READ_OWN,
        Permission.QUOTE_READ_OWN,
        Permission.ORDER_READ_OWN,
        Permission.COMPLIANCE_READ,
        Permission.DASHBOARD_READ,
        Permission.DOCUMENTS_READ, Permission.DOCUMENTS_WRITE,
    }),

    UserRole.CUSTOMER_APPROVER: frozenset({
        Permission.CATALOGUE_READ,
        Permission.RFQ_READ_OWN,
        Permission.QUOTE_READ_OWN, Permission.QUOTE_ACCEPT,
        Permission.ORDER_READ_OWN,
        Permission.COMPLIANCE_READ,
        Permission.DASHBOARD_READ,
        Permission.DOCUMENTS_READ,
    }),

    UserRole.CUSTOMER_HSE: frozenset({
        Permission.CATALOGUE_READ,
        Permission.COMPLIANCE_READ, Permission.COMPLIANCE_WRITE,
        Permission.RFQ_READ_OWN,
        Permission.ORDER_READ_OWN,
        Permission.DASHBOARD_READ,
        Permission.DOCUMENTS_READ, Permission.DOCUMENTS_WRITE,
    }),

    UserRole.CUSTOMER_MAINTENANCE: frozenset({
        Permission.CATALOGUE_READ,
        Permission.RFQ_CREATE, Permission.RFQ_READ_OWN,
        Permission.QUOTE_READ_OWN,
        Permission.ORDER_READ_OWN,
        Permission.COMPLIANCE_READ,
        Permission.INVENTORY_READ, Permission.INVENTORY_MANAGE,
        Permission.DASHBOARD_READ,
        Permission.DOCUMENTS_READ, Permission.DOCUMENTS_WRITE,
    }),

    UserRole.SUPPLIER_USER: frozenset(),
    UserRole.PARTNER_USER: frozenset(),
}


def has_permission(role: UserRole | str, permission: Permission | str) -> bool:
    """Check if a role has a specific permission."""
    role_enum = UserRole(role) if isinstance(role, str) else role
    perm_enum = Permission(permission) if isinstance(permission, str) else permission
    if role_enum == UserRole.IDS_ADMIN:
        return True
    return perm_enum in ROLE_PERMISSIONS.get(role_enum, frozenset())


def has_any_permission(role: UserRole | str, permissions: Collection[Permission | str]) -> bool:
    return any(has_permission(role, p) for p in permissions)


def is_ids_internal(role: UserRole | str) -> bool:
    role_enum = UserRole(role) if isinstance(role, str) else role
    return role_enum in IDS_INTERNAL_ROLES


def is_customer_role(role: UserRole | str) -> bool:
    role_enum = UserRole(role) if isinstance(role, str) else role
    return role_enum in CUSTOMER_ROLES
