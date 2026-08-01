"""
Product catalogue router.

Customer users:
  GET /api/v1/products           — list active customer-visible products
  GET /api/v1/products/{id}      — product detail (customer-visible)
  GET /api/v1/products/categories     — category tree
  GET /api/v1/products/brands         — active brands

IDS internal users:
  All of the above PLUS:
  POST   /api/v1/products             — create product
  PATCH  /api/v1/products/{id}        — update product
  POST   /api/v1/products/{id}/archive
  GET    /api/v1/products/{id}/specs  — spec list
  PUT    /api/v1/products/{id}/specs  — replace all specs
  POST   /api/v1/products/categories  — create category
  PATCH  /api/v1/products/categories/{id}
  POST   /api/v1/products/categories/{id}/deactivate
  POST   /api/v1/products/brands      — create brand
  PATCH  /api/v1/products/brands/{id}

No business logic here — delegate to CatalogueService.
"""
from __future__ import annotations

import uuid
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Query, status

from app.application.services.catalogue_service import CatalogueService
from app.core.dependencies import AuthUser, DbSession, require_permission
from app.core.pagination import Page, PaginationParams, paginate
from app.core.permissions import Permission
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.catalogue_repository import (
    BrandRepository,
    CategoryRepository,
    ProductRepository,
    ProductSpecRepository,
)
from app.interfaces.schemas.catalogue import (
    BrandSchema,
    CategorySchema,
    CategoryTreeSchema,
    CreateBrandRequest,
    CreateCategoryRequest,
    CreateProductRequest,
    ProductInternalSchema,
    ProductPublicSchema,
    ProductSpecSchema,
    SetProductSpecsRequest,
    UpdateBrandRequest,
    UpdateCategoryRequest,
    UpdateProductRequest,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/products", tags=["Catalogue"])


# ------------------------------------------------------------------ #
# Dependency factory
# ------------------------------------------------------------------ #

def _get_catalogue_service(session: DbSession) -> CatalogueService:
    return CatalogueService(
        product_repo=ProductRepository(session),
        category_repo=CategoryRepository(session),
        brand_repo=BrandRepository(session),
        spec_repo=ProductSpecRepository(session),
        audit_repo=AuditRepository(session),
    )


CatServiceDep = Annotated[CatalogueService, Depends(_get_catalogue_service)]


# ------------------------------------------------------------------ #
# Schema helper — picks schema variant by caller role
# ------------------------------------------------------------------ #

def _product_schema(product, caller: AuthUser):
    """Return the correct schema based on caller role."""
    # Populate brand_name from ORM relationship
    brand_name = None
    if hasattr(product, "brand_rel") and product.brand_rel:
        brand_name = product.brand_rel.name
    elif product.brand:
        brand_name = product.brand  # legacy fallback

    specs = []
    if hasattr(product, "specs"):
        specs = [ProductSpecSchema.model_validate(s) for s in (product.specs or [])]

    base_data = {
        **{
            k: getattr(product, k, None)
            for k in ProductPublicSchema.model_fields
            if k not in ("brand_name", "specs")
        },
        "brand_name": brand_name,
        "specs": specs,
    }

    if caller.is_ids_internal:
        return ProductInternalSchema(**base_data)
    return ProductPublicSchema(**base_data)


# ------------------------------------------------------------------ #
# Product list
# ------------------------------------------------------------------ #

@router.get("", response_model=Page[ProductPublicSchema], summary="List products")
async def list_products(
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_READ)],
    service: CatServiceDep,
    pagination: Annotated[PaginationParams, Depends()],
    category_id: uuid.UUID | None = Query(default=None),
    brand_id: uuid.UUID | None = Query(default=None),
    status: str | None = Query(default=None, description="IDS internal only"),
    visibility: str | None = Query(default=None, description="IDS internal only"),
    q: str | None = Query(default=None, max_length=200, description="Text search"),
    tags: list[str] | None = Query(default=None),
) -> Page[ProductPublicSchema]:
    if caller.is_customer:
        items, total = await service._products.list_customer(
            category_id=category_id,
            brand_id=brand_id,
            q=q,
            tags=tags,
            limit=pagination.limit,
            offset=pagination.offset,
        )
    else:
        items, total = await service._products.list_internal(
            category_id=category_id,
            brand_id=brand_id,
            status=status,
            visibility=visibility,
            q=q,
            tags=tags,
            limit=pagination.limit,
            offset=pagination.offset,
        )
    return paginate(
        [_product_schema(p, caller) for p in items],
        total=total,
        params=pagination,
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=ProductInternalSchema,
    summary="Create a product (IDS internal)",
)
async def create_product(
    body: CreateProductRequest,
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_WRITE)],
    service: CatServiceDep,
) -> ProductInternalSchema:
    product = await service.create_product(
        sku=body.sku,
        name=body.name,
        actor_id=caller.user_uuid,
        actor_role=str(caller.role),
        short_description=body.short_description,
        description=body.description,
        category_id=body.category_id,
        brand_id=body.brand_id,
        manufacturer_part_number=body.manufacturer_part_number,
        tags=body.tags,
        status=body.status,
        visibility=body.visibility,
        list_price=body.list_price,
        currency=body.currency,
        is_quote_based=body.is_quote_based,
        unit_of_measure=body.unit_of_measure,
        min_order_quantity=body.min_order_quantity,
        weight_kg=body.weight_kg,
        primary_image_url=body.primary_image_url,
        attributes=body.attributes,
        cost_price=body.cost_price,
        supplier_id=body.supplier_id,
        supplier_sku=body.supplier_sku,
        lead_time_days=body.lead_time_days,
    )
    return _product_schema(product, caller)  # type: ignore[return-value]


@router.get(
    "/categories",
    response_model=list[CategorySchema],
    summary="List product categories",
)
async def list_categories(
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_READ)],
    service: CatServiceDep,
    tree: bool = Query(default=False, description="Return nested tree structure"),
) -> list[CategorySchema]:
    if tree:
        roots = await service._categories.get_tree()
        return [CategoryTreeSchema.model_validate(r) for r in roots]  # type: ignore[return-value]
    items, _ = await service._categories.list_active(limit=500)
    return [CategorySchema.model_validate(c) for c in items]


@router.post(
    "/categories",
    status_code=status.HTTP_201_CREATED,
    response_model=CategorySchema,
    summary="Create a category (IDS internal)",
)
async def create_category(
    body: CreateCategoryRequest,
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_MANAGE)],
    service: CatServiceDep,
) -> CategorySchema:
    category = await service.create_category(
        name=body.name,
        actor_id=caller.user_uuid,
        actor_role=str(caller.role),
        parent_id=body.parent_id,
        description=body.description,
        sort_order=body.sort_order,
    )
    return CategorySchema.model_validate(category)


@router.patch(
    "/categories/{category_id}",
    response_model=CategorySchema,
    summary="Update a category",
)
async def update_category(
    category_id: uuid.UUID,
    body: UpdateCategoryRequest,
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_MANAGE)],
    service: CatServiceDep,
) -> CategorySchema:
    category = await service.update_category(
        category_id=category_id,
        actor_id=caller.user_uuid,
        actor_role=str(caller.role),
        updates=body.to_update_dict(),
    )
    return CategorySchema.model_validate(category)


@router.post(
    "/categories/{category_id}/deactivate",
    response_model=CategorySchema,
    summary="Deactivate a category",
)
async def deactivate_category(
    category_id: uuid.UUID,
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_MANAGE)],
    service: CatServiceDep,
) -> CategorySchema:
    category = await service.deactivate_category(
        category_id=category_id,
        actor_id=caller.user_uuid,
        actor_role=str(caller.role),
    )
    return CategorySchema.model_validate(category)


@router.get("/brands", response_model=list[BrandSchema], summary="List brands")
async def list_brands(
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_READ)],
    service: CatServiceDep,
) -> list[BrandSchema]:
    items, _ = await service._brands.list_active(limit=500)
    return [BrandSchema.model_validate(b) for b in items]


@router.post(
    "/brands",
    status_code=status.HTTP_201_CREATED,
    response_model=BrandSchema,
    summary="Create a brand (IDS internal)",
)
async def create_brand(
    body: CreateBrandRequest,
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_MANAGE)],
    service: CatServiceDep,
) -> BrandSchema:
    brand = await service.create_brand(
        name=body.name,
        actor_id=caller.user_uuid,
        actor_role=str(caller.role),
        logo_url=body.logo_url,
        website=body.website,
        country_of_origin=body.country_of_origin,
    )
    return BrandSchema.model_validate(brand)


@router.patch(
    "/brands/{brand_id}",
    response_model=BrandSchema,
    summary="Update a brand",
)
async def update_brand(
    brand_id: uuid.UUID,
    body: UpdateBrandRequest,
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_MANAGE)],
    service: CatServiceDep,
) -> BrandSchema:
    brand = await service.update_brand(
        brand_id=brand_id,
        actor_id=caller.user_uuid,
        actor_role=str(caller.role),
        updates=body.to_update_dict(),
    )
    return BrandSchema.model_validate(brand)


# ------------------------------------------------------------------ #
# Product detail endpoints (must come AFTER /categories and /brands
# to avoid FastAPI treating "categories" as a product {id})
# ------------------------------------------------------------------ #

@router.get("/{product_id}", response_model=ProductPublicSchema, summary="Product detail")
async def get_product(
    product_id: uuid.UUID,
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_READ)],
    service: CatServiceDep,
) -> ProductPublicSchema:
    if caller.is_customer:
        product = await service._products.get_by_id_customer(product_id)
    else:
        product = await service._products.get_by_id(product_id)
    return _product_schema(product, caller)  # type: ignore[return-value]


@router.patch(
    "/{product_id}",
    response_model=ProductInternalSchema,
    summary="Update a product (IDS internal)",
)
async def update_product(
    product_id: uuid.UUID,
    body: UpdateProductRequest,
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_WRITE)],
    service: CatServiceDep,
) -> ProductInternalSchema:
    product = await service.update_product(
        product_id=product_id,
        actor_id=caller.user_uuid,
        actor_role=str(caller.role),
        updates=body.to_update_dict(),
    )
    return _product_schema(product, caller)  # type: ignore[return-value]


@router.post(
    "/{product_id}/archive",
    response_model=ProductInternalSchema,
    summary="Archive a product",
)
async def archive_product(
    product_id: uuid.UUID,
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_WRITE)],
    service: CatServiceDep,
) -> ProductInternalSchema:
    product = await service.archive_product(
        product_id=product_id,
        actor_id=caller.user_uuid,
        actor_role=str(caller.role),
    )
    return _product_schema(product, caller)  # type: ignore[return-value]


@router.get(
    "/{product_id}/specs",
    response_model=list[ProductSpecSchema],
    summary="List product specs",
)
async def list_product_specs(
    product_id: uuid.UUID,
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_READ)],
    service: CatServiceDep,
) -> list[ProductSpecSchema]:
    specs = await service._specs.list_for_product(product_id)
    return [ProductSpecSchema.model_validate(s) for s in specs]


@router.put(
    "/{product_id}/specs",
    response_model=list[ProductSpecSchema],
    summary="Replace all product specs",
)
async def set_product_specs(
    product_id: uuid.UUID,
    body: SetProductSpecsRequest,
    caller: Annotated[AuthUser, require_permission(Permission.CATALOGUE_WRITE)],
    service: CatServiceDep,
) -> list[ProductSpecSchema]:
    specs = await service.set_product_specs(
        product_id=product_id,
        actor_id=caller.user_uuid,
        actor_role=str(caller.role),
        specs=[s.model_dump() for s in body.specs],
    )
    return [ProductSpecSchema.model_validate(s) for s in specs]
