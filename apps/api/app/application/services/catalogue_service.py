"""
CatalogueService — product catalogue management.

Permission model:
  - catalogue:read   → browse products (all authenticated users)
  - catalogue:write  → create/update products (IDS_SALES, IDS_ENGINEER, IDS_MANAGER)
  - catalogue:manage → manage categories, brands, deactivate products (IDS_ADMIN, IDS_MANAGER)

Visibility enforcement:
  - Customer callers → use ProductRepository.list_customer() / get_by_id_customer()
  - IDS callers → use ProductRepository.list_internal() / get_by_id()

No FastAPI imports — pure business logic.
"""
from __future__ import annotations

import uuid
from typing import Any

import structlog
from slugify import slugify

from app.core.errors import AlreadyExistsError, BusinessRuleError
from app.domain.enums import ProductStatus, ProductVisibility
from app.infrastructure.database.models.brand import Brand
from app.infrastructure.database.models.product import Product, ProductCategory, ProductSpec
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.catalogue_repository import (
    BrandRepository,
    CategoryRepository,
    ProductRepository,
    ProductSpecRepository,
)

log = structlog.get_logger(__name__)


class CatalogueService:
    def __init__(
        self,
        product_repo: ProductRepository,
        category_repo: CategoryRepository,
        brand_repo: BrandRepository,
        spec_repo: ProductSpecRepository,
        audit_repo: AuditRepository,
    ) -> None:
        self._products = product_repo
        self._categories = category_repo
        self._brands = brand_repo
        self._specs = spec_repo
        self._audit = audit_repo

    # ---------------------------------------------------------------- #
    # Products
    # ---------------------------------------------------------------- #

    async def create_product(
        self,
        *,
        sku: str,
        name: str,
        actor_id: uuid.UUID,
        actor_role: str,
        short_description: str | None = None,
        description: str | None = None,
        category_id: uuid.UUID | None = None,
        brand_id: uuid.UUID | None = None,
        manufacturer_part_number: str | None = None,
        tags: list[str] | None = None,
        status: str = ProductStatus.DRAFT,
        visibility: str = ProductVisibility.INTERNAL_ONLY,
        list_price: Any = None,
        currency: str = "TND",
        is_quote_based: bool = True,
        unit_of_measure: str = "pcs",
        min_order_quantity: Any = None,
        weight_kg: Any = None,
        primary_image_url: str | None = None,
        attributes: dict | None = None,
        # 🔴 Internal only
        cost_price: Any = None,
        supplier_id: str | None = None,
        supplier_sku: str | None = None,
        lead_time_days: int | None = None,
    ) -> Product:
        sku = sku.strip().upper()
        slug = slugify(name)[:500]

        if await self._products.exists_by_sku(sku):
            raise AlreadyExistsError(f"SKU '{sku}' already exists")
        if await self._products.exists_by_slug(slug):
            slug = f"{slug}-{sku.lower()}"

        product = await self._products.create(
            sku=sku,
            name=name.strip(),
            slug=slug,
            short_description=short_description,
            description=description,
            category_id=category_id,
            brand_id=brand_id,
            manufacturer_part_number=manufacturer_part_number,
            tags=tags,
            status=status,
            visibility=visibility,
            list_price=list_price,
            currency=currency,
            is_quote_based=is_quote_based,
            unit_of_measure=unit_of_measure,
            min_order_quantity=min_order_quantity,
            weight_kg=weight_kg,
            primary_image_url=primary_image_url,
            attributes=attributes,
            cost_price=cost_price,
            supplier_id=supplier_id,
            supplier_sku=supplier_sku,
            lead_time_days=lead_time_days,
            created_by=actor_id,
            updated_by=actor_id,
        )
        await self._audit.log(
            action="product_created",
            entity_type="product",
            entity_id=str(product.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            after_state={"sku": sku, "name": name, "status": status},
        )
        log.info("product_created", product_id=str(product.id), sku=sku)
        return product

    async def update_product(
        self,
        product_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
        updates: dict[str, Any],
    ) -> Product:
        product = await self._products.get_by_id(product_id)
        before = {"status": product.status, "visibility": product.visibility}

        # SKU uniqueness check
        if "sku" in updates:
            new_sku = updates["sku"].strip().upper()
            updates["sku"] = new_sku
            if new_sku != product.sku and await self._products.exists_by_sku(
                new_sku, exclude_id=product_id
            ):
                raise AlreadyExistsError(f"SKU '{new_sku}' already exists")

        # Cannot publish a product without a name/sku
        if updates.get("status") == ProductStatus.ACTIVE:
            if not product.name and not updates.get("name"):
                raise BusinessRuleError("A product must have a name before being activated")

        updates["updated_by"] = actor_id
        for field, value in updates.items():
            setattr(product, field, value)

        product = await self._products.save(product)
        await self._audit.log(
            action="product_updated",
            entity_type="product",
            actor_user_id=actor_id,
            actor_role=actor_role,
            entity_id=str(product.id),
            before_state=before,
            after_state={k: v for k, v in updates.items()
                         if k not in ("cost_price", "supplier_id", "supplier_sku")},
        )
        return product

    async def archive_product(
        self, product_id: uuid.UUID, actor_id: uuid.UUID, actor_role: str
    ) -> Product:
        product = await self._products.get_by_id(product_id)
        if product.status == ProductStatus.ARCHIVED:
            raise BusinessRuleError("Product is already archived")
        product.status = ProductStatus.ARCHIVED
        product.updated_by = actor_id
        product = await self._products.save(product)
        await self._audit.log(
            action="product_archived",
            entity_type="product",
            entity_id=str(product.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
        )
        return product

    # ---------------------------------------------------------------- #
    # Product specs
    # ---------------------------------------------------------------- #

    async def set_product_specs(
        self,
        product_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
        specs: list[dict[str, Any]],
    ) -> list[ProductSpec]:
        """Replace all specs for a product (full replace semantics)."""
        await self._products.get_by_id(product_id)  # validate exists
        await self._specs.delete_for_product(product_id)

        new_specs: list[ProductSpec] = []
        for i, spec in enumerate(specs):
            new_spec = await self._specs.create(
                product_id=product_id,
                spec_name=spec["spec_name"].strip(),
                spec_value=spec["spec_value"].strip(),
                spec_unit=spec.get("spec_unit"),
                sort_order=spec.get("sort_order", i),
            )
            new_specs.append(new_spec)

        await self._audit.log(
            action="product_specs_updated",
            entity_type="product",
            entity_id=str(product_id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            after_state={"spec_count": len(new_specs)},
        )
        return new_specs

    # ---------------------------------------------------------------- #
    # Categories
    # ---------------------------------------------------------------- #

    async def create_category(
        self,
        *,
        name: str,
        actor_id: uuid.UUID,
        actor_role: str,
        parent_id: uuid.UUID | None = None,
        description: str | None = None,
        sort_order: int = 0,
    ) -> ProductCategory:
        slug = slugify(name)[:200]
        if await self._categories.exists_by_slug(slug):
            slug = f"{slug}-{len(name)}"  # simple disambiguator

        category = await self._categories.create(
            name=name.strip(),
            slug=slug,
            parent_id=parent_id,
            description=description,
            sort_order=sort_order,
            is_active=True,
        )
        await self._audit.log(
            action="category_created",
            entity_type="product_category",
            entity_id=str(category.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            after_state={"name": name, "slug": slug},
        )
        return category

    async def update_category(
        self,
        category_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
        updates: dict[str, Any],
    ) -> ProductCategory:
        category = await self._categories.get_by_id(category_id)
        for field, value in updates.items():
            setattr(category, field, value)
        category = await self._categories.save(category)
        await self._audit.log(
            action="category_updated",
            entity_type="product_category",
            entity_id=str(category.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            after_state=updates,
        )
        return category

    async def deactivate_category(
        self, category_id: uuid.UUID, actor_id: uuid.UUID, actor_role: str
    ) -> ProductCategory:
        category = await self._categories.get_by_id(category_id)
        category.is_active = False
        category = await self._categories.save(category)
        await self._audit.log(
            action="category_deactivated",
            entity_type="product_category",
            entity_id=str(category.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
        )
        return category

    # ---------------------------------------------------------------- #
    # Brands
    # ---------------------------------------------------------------- #

    async def create_brand(
        self,
        *,
        name: str,
        actor_id: uuid.UUID,
        actor_role: str,
        logo_url: str | None = None,
        website: str | None = None,
        country_of_origin: str | None = None,
    ) -> Brand:
        slug = slugify(name)[:200]
        if await self._brands.exists_by_slug(slug):
            raise AlreadyExistsError(f"Brand slug '{slug}' already exists")

        brand = await self._brands.create(
            name=name.strip(),
            slug=slug,
            logo_url=logo_url,
            website=website,
            country_of_origin=country_of_origin,
            is_active=True,
            created_by=actor_id,
        )
        await self._audit.log(
            action="brand_created",
            entity_type="brand",
            entity_id=str(brand.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            after_state={"name": name, "slug": slug},
        )
        return brand

    async def update_brand(
        self,
        brand_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
        updates: dict[str, Any],
    ) -> Brand:
        brand = await self._brands.get_by_id(brand_id)
        updates["updated_by"] = actor_id
        for field, value in updates.items():
            setattr(brand, field, value)
        brand = await self._brands.save(brand)
        await self._audit.log(
            action="brand_updated",
            entity_type="brand",
            entity_id=str(brand.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            after_state=updates,
        )
        return brand
