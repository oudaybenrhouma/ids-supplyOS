"""
Notification type definitions.

Each type maps to:
  - a structured payload schema
  - an email template name
  - a recipient resolution strategy (who gets this notification)

Recipient strategies:
  TO_USER        — send to the specific user_id provided
  TO_ORG_HSE     — send to all CUSTOMER_HSE users in the org
  TO_ORG_ADMIN   — send to all CUSTOMER_ADMIN users in the org
  TO_IDS_SALES   — send to assigned IDS_SALES + IDS_MANAGER users
  TO_IDS_MANAGE  — send to all IDS_MANAGER users
"""
from __future__ import annotations

from enum import StrEnum


class NotificationType(StrEnum):
    # RFQ events
    RFQ_SUBMITTED          = "rfq_submitted"
    RFQ_ASSIGNED           = "rfq_assigned"

    # Quote events
    QUOTE_SENT             = "quote_sent"
    QUOTE_ACCEPTED         = "quote_accepted"
    QUOTE_REJECTED         = "quote_rejected"
    QUOTE_EXPIRING         = "quote_expiring"

    # Order events
    ORDER_CONFIRMED        = "order_confirmed"
    ORDER_SHIPPED          = "order_shipped"

    # Compliance events
    COMPLIANCE_EXPIRING    = "compliance_expiring"
    COMPLIANCE_EXPIRED     = "compliance_expired"

    # Inventory events
    LOW_STOCK              = "low_stock"
    REPLENISHMENT_GENERATED = "replenishment_generated"

    # Task/assignment events
    TASK_ASSIGNED          = "task_assigned"

    # System
    WELCOME                = "welcome"
    PASSWORD_RESET         = "password_reset"


# Human-readable titles for each type
NOTIFICATION_TITLES: dict[NotificationType, str] = {
    NotificationType.RFQ_SUBMITTED:           "New RFQ Submitted",
    NotificationType.RFQ_ASSIGNED:            "RFQ Assigned to You",
    NotificationType.QUOTE_SENT:              "Quote Available",
    NotificationType.QUOTE_ACCEPTED:          "Quote Accepted",
    NotificationType.QUOTE_REJECTED:          "Quote Rejected",
    NotificationType.QUOTE_EXPIRING:          "Quote Expiring Soon",
    NotificationType.ORDER_CONFIRMED:         "Order Confirmed",
    NotificationType.ORDER_SHIPPED:           "Order Shipped",
    NotificationType.COMPLIANCE_EXPIRING:     "Compliance Document Expiring",
    NotificationType.COMPLIANCE_EXPIRED:      "Compliance Document Expired",
    NotificationType.LOW_STOCK:               "Low Stock Alert",
    NotificationType.REPLENISHMENT_GENERATED: "Replenishment Recommendation Ready",
    NotificationType.TASK_ASSIGNED:           "Task Assigned to You",
    NotificationType.WELCOME:                 "Welcome to IDS SupplyOS",
    NotificationType.PASSWORD_RESET:          "Password Reset Request",
}
