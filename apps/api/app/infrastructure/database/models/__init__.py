"""
Import all ORM models here so Alembic and the engine can discover them.

Import order matters: tables without foreign keys first, then tables that
reference them. Within each group, alphabetical order is preferred.

Every new model file must be imported here so that:
  1. Alembic's autogenerate can detect the table in metadata.
  2. SQLAlchemy's relationship resolution can find all classes.
"""
from app.infrastructure.database.models.organization import Organization, OrganizationSite
from app.infrastructure.database.models.user import User, UserSession
from app.infrastructure.database.models.audit import AuditLog
# Catalogue — brands before products (products.brand_id references brands)
from app.infrastructure.database.models.brand import Brand
from app.infrastructure.database.models.product import (
    ProductCategory,
    Product,
    ProductSpec,
    ProductDocument,
)
from app.infrastructure.database.models.rfq import RFQ, RFQItem, RFQDocument
from app.infrastructure.database.models.quote import Quote, QuoteItem, QuoteDocument
from app.infrastructure.database.models.order import Order, OrderItem, OrderEvent, OrderDocument
from app.infrastructure.database.models.compliance import (
    ComplianceDocument,
    CustomerAsset,
    ComplianceItem,
    ComplianceEvent,
)
from app.infrastructure.database.models.crm import CRMActivity
from app.infrastructure.database.models.notification import Notification
# Managed Inventory
from app.infrastructure.database.models.inventory import (
    InventoryLocation,
    InventoryItem,
    ConsumptionEvent,
    ReplenishmentOrder,
)
# File storage — import after all entity models so FKs resolve
from app.infrastructure.database.models.file_object import FileObject, DocumentRecord

__all__ = [
    # Identity & tenancy
    "Organization", "OrganizationSite", "User", "UserSession",
    # Audit
    "AuditLog",
    # Catalogue
    "Brand", "ProductCategory", "Product", "ProductSpec", "ProductDocument",
    # Commerce
    "RFQ", "RFQItem", "RFQDocument",
    "Quote", "QuoteItem", "QuoteDocument",
    "Order", "OrderItem", "OrderEvent", "OrderDocument",
    # Operations
    "ComplianceDocument", "CustomerAsset", "ComplianceItem", "ComplianceEvent",
    "CRMActivity", "Notification",
    # Managed Inventory
    "InventoryLocation", "InventoryItem", "ConsumptionEvent", "ReplenishmentOrder",
    # File storage
    "FileObject", "DocumentRecord",
]
