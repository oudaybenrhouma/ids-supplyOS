"""
Unit tests for the RBAC permission system.
"""
import pytest

from app.core.permissions import (
    Permission,
    UserRole,
    has_permission,
    has_any_permission,
    is_ids_internal,
    is_customer_role,
    IDS_INTERNAL_ROLES,
    CUSTOMER_ROLES,
)


class TestRoleClassification:
    def test_ids_admin_is_internal(self):
        assert is_ids_internal(UserRole.IDS_ADMIN)

    def test_ids_sales_is_internal(self):
        assert is_ids_internal(UserRole.IDS_SALES)

    def test_customer_buyer_is_customer(self):
        assert is_customer_role(UserRole.CUSTOMER_BUYER)

    def test_customer_admin_is_customer(self):
        assert is_customer_role(UserRole.CUSTOMER_ADMIN)

    def test_ids_sales_is_not_customer(self):
        assert not is_customer_role(UserRole.IDS_SALES)

    def test_customer_buyer_is_not_ids(self):
        assert not is_ids_internal(UserRole.CUSTOMER_BUYER)

    def test_all_internal_roles_classified(self):
        for role in IDS_INTERNAL_ROLES:
            assert is_ids_internal(role), f"{role} should be internal"
            assert not is_customer_role(role)

    def test_all_customer_roles_classified(self):
        for role in CUSTOMER_ROLES:
            assert is_customer_role(role), f"{role} should be customer"
            assert not is_ids_internal(role)


class TestAdminPermissions:
    def test_ids_admin_has_all_permissions(self):
        for perm in Permission:
            assert has_permission(UserRole.IDS_ADMIN, perm), f"Admin should have {perm}"

    def test_ids_admin_by_string_role(self):
        assert has_permission("IDS_ADMIN", Permission.QUOTE_READ_INTERNAL)


class TestInternalCostDataProtection:
    """
    Critical: customer roles must NEVER have QUOTE_READ_INTERNAL permission.
    This is the guard that prevents cost/margin data exposure.
    """
    def test_customer_admin_cannot_read_internal_quotes(self):
        assert not has_permission(UserRole.CUSTOMER_ADMIN, Permission.QUOTE_READ_INTERNAL)

    def test_customer_buyer_cannot_read_internal_quotes(self):
        assert not has_permission(UserRole.CUSTOMER_BUYER, Permission.QUOTE_READ_INTERNAL)

    def test_customer_approver_cannot_read_internal_quotes(self):
        assert not has_permission(UserRole.CUSTOMER_APPROVER, Permission.QUOTE_READ_INTERNAL)

    def test_customer_hse_cannot_read_internal_quotes(self):
        assert not has_permission(UserRole.CUSTOMER_HSE, Permission.QUOTE_READ_INTERNAL)

    def test_customer_maintenance_cannot_read_internal_quotes(self):
        assert not has_permission(UserRole.CUSTOMER_MAINTENANCE, Permission.QUOTE_READ_INTERNAL)

    def test_ids_sales_can_read_internal_quotes(self):
        assert has_permission(UserRole.IDS_SALES, Permission.QUOTE_READ_INTERNAL)

    def test_ids_manager_can_read_internal_quotes(self):
        assert has_permission(UserRole.IDS_MANAGER, Permission.QUOTE_READ_INTERNAL)

    def test_ids_warehouse_cannot_read_internal_quotes(self):
        # Warehouse doesn't need cost data
        assert not has_permission(UserRole.IDS_WAREHOUSE, Permission.QUOTE_READ_INTERNAL)


class TestCustomerPermissions:
    def test_customer_buyer_can_create_rfq(self):
        assert has_permission(UserRole.CUSTOMER_BUYER, Permission.RFQ_CREATE)

    def test_customer_buyer_can_read_own_orders(self):
        assert has_permission(UserRole.CUSTOMER_BUYER, Permission.ORDER_READ_OWN)

    def test_customer_buyer_cannot_read_all_orders(self):
        assert not has_permission(UserRole.CUSTOMER_BUYER, Permission.ORDER_READ_ALL)

    def test_customer_buyer_cannot_approve_quotes(self):
        assert not has_permission(UserRole.CUSTOMER_BUYER, Permission.QUOTE_APPROVE)

    def test_customer_approver_can_accept_quotes(self):
        assert has_permission(UserRole.CUSTOMER_APPROVER, Permission.QUOTE_ACCEPT)

    def test_customer_hse_can_read_compliance(self):
        assert has_permission(UserRole.CUSTOMER_HSE, Permission.COMPLIANCE_READ)

    def test_customer_hse_cannot_create_rfq(self):
        assert not has_permission(UserRole.CUSTOMER_HSE, Permission.RFQ_CREATE)


class TestIDSSalesPermissions:
    def test_ids_sales_can_create_quotes(self):
        assert has_permission(UserRole.IDS_SALES, Permission.QUOTE_CREATE)

    def test_ids_sales_can_review_rfqs(self):
        assert has_permission(UserRole.IDS_SALES, Permission.RFQ_REVIEW)

    def test_ids_sales_cannot_approve_quotes(self):
        # Approval is manager-only
        assert not has_permission(UserRole.IDS_SALES, Permission.QUOTE_APPROVE)

    def test_ids_manager_can_approve_quotes(self):
        assert has_permission(UserRole.IDS_MANAGER, Permission.QUOTE_APPROVE)


class TestHasAnyPermission:
    def test_any_permission_match(self):
        assert has_any_permission(
            UserRole.CUSTOMER_BUYER,
            [Permission.RFQ_CREATE, Permission.QUOTE_APPROVE]
        )

    def test_any_permission_no_match(self):
        assert not has_any_permission(
            UserRole.CUSTOMER_BUYER,
            [Permission.QUOTE_APPROVE, Permission.QUOTE_READ_INTERNAL]
        )
