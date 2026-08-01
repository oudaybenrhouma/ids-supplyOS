/**
 * Catalogue API endpoints.
 * Products are served via two different schemas depending on caller role:
 *   GET /products → ProductPublicSchema (customers) or ProductInternalSchema (IDS)
 * The backend selects the schema based on the authenticated user's role.
 * Frontend components must never render cost_price, supplier_id, etc. for customers.
 */
import { apiGet, apiPost, apiPatch } from "@/lib/api/client";
import type { PaginatedResponse } from "@/types";
import type {
  ProductPublic,
  ProductInternal,
  Category,
  Brand,
  ProductSpec,
  ListProductsParams,
  CreateProductPayload,
  UpdateProductPayload,
} from "@/types/catalogue";

export const catalogueApi = {
  // ---- Products ----

  /** GET /products — list products (auto-scoped by backend role) */
  list: (params?: ListProductsParams): Promise<PaginatedResponse<ProductPublic>> =>
    apiGet<PaginatedResponse<ProductPublic>>("/products", { params }),

  /** GET /products/{id} — product detail */
  get: (id: string): Promise<ProductPublic> =>
    apiGet<ProductPublic>(`/products/${id}`),

  /** POST /products — create product (IDS admin/manager only) */
  create: (data: CreateProductPayload): Promise<ProductInternal> =>
    apiPost<ProductInternal>("/products", data),

  /** PATCH /products/{id} — update product (IDS internal only) */
  update: (id: string, data: UpdateProductPayload): Promise<ProductInternal> =>
    apiPatch<ProductInternal>(`/products/${id}`, data),

  /** POST /products/{id}/archive — archive product (IDS internal only) */
  archive: (id: string): Promise<ProductInternal> =>
    apiPost<ProductInternal>(`/products/${id}/archive`),

  // ---- Specs ----

  /** GET /products/{id}/specs */
  getSpecs: (productId: string): Promise<ProductSpec[]> =>
    apiGet<ProductSpec[]>(`/products/${productId}/specs`),

  /** PUT /products/{id}/specs — replace all specs (IDS internal only) */
  setSpecs: (
    productId: string,
    specs: Array<{ spec_name: string; spec_value: string; spec_unit?: string; sort_order?: number }>,
  ): Promise<ProductSpec[]> =>
    apiPost<ProductSpec[]>(`/products/${productId}/specs`, { specs }),

  // ---- Categories ----

  /** GET /products/categories */
  listCategories: (): Promise<Category[]> =>
    apiGet<Category[]>("/products/categories"),

  /** POST /products/categories — create (IDS internal only) */
  createCategory: (data: {
    name: string;
    parent_id?: string | null;
    description?: string | null;
    sort_order?: number;
  }): Promise<Category> => apiPost<Category>("/products/categories", data),

  /** PATCH /products/categories/{id} */
  updateCategory: (id: string, data: {
    name?: string;
    description?: string | null;
    sort_order?: number;
    is_active?: boolean;
  }): Promise<Category> => apiPatch<Category>(`/products/categories/${id}`, data),

  // ---- Brands ----

  /** GET /products/brands */
  listBrands: (): Promise<Brand[]> =>
    apiGet<Brand[]>("/products/brands"),

  /** POST /products/brands — create (IDS internal only) */
  createBrand: (data: {
    name: string;
    logo_url?: string | null;
    website?: string | null;
    country_of_origin?: string | null;
  }): Promise<Brand> => apiPost<Brand>("/products/brands", data),

  /** PATCH /products/brands/{id} */
  updateBrand: (id: string, data: {
    name?: string;
    logo_url?: string | null;
    website?: string | null;
    country_of_origin?: string | null;
    is_active?: boolean;
  }): Promise<Brand> => apiPatch<Brand>(`/products/brands/${id}`, data),
};
