"use client";
/**
 * Catalogue TanStack Query hooks.
 * All hooks respect the user's role — backend returns the right schema.
 * No need for separate customer/internal fetch functions.
 */
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { catalogueApi } from "@/lib/api/endpoints/catalogue";
import type {
  ListProductsParams,
  CreateProductPayload,
  UpdateProductPayload,
} from "@/types/catalogue";

// ------------------------------------------------------------------ //
// Query key factory
// ------------------------------------------------------------------ //

export const catalogueKeys = {
  all:        ["catalogue"] as const,
  products:   (params?: ListProductsParams) => ["catalogue", "products", params] as const,
  product:    (id: string) => ["catalogue", "product", id] as const,
  specs:      (productId: string) => ["catalogue", "specs", productId] as const,
  categories: () => ["catalogue", "categories"] as const,
  brands:     () => ["catalogue", "brands"] as const,
};

// ------------------------------------------------------------------ //
// Products
// ------------------------------------------------------------------ //

export function useProducts(params?: ListProductsParams) {
  return useQuery({
    queryKey: catalogueKeys.products(params),
    queryFn: () => catalogueApi.list(params),
    staleTime: 2 * 60 * 1000,
    placeholderData: (prev) => prev,
  });
}

export function useProduct(id: string | null) {
  return useQuery({
    queryKey: catalogueKeys.product(id ?? ""),
    queryFn: () => catalogueApi.get(id!),
    enabled: !!id,
    staleTime: 5 * 60 * 1000,
  });
}

export function useProductSpecs(productId: string | null) {
  return useQuery({
    queryKey: catalogueKeys.specs(productId ?? ""),
    queryFn: () => catalogueApi.getSpecs(productId!),
    enabled: !!productId,
    staleTime: 5 * 60 * 1000,
  });
}

// ------------------------------------------------------------------ //
// Categories
// ------------------------------------------------------------------ //

export function useCategories() {
  return useQuery({
    queryKey: catalogueKeys.categories(),
    queryFn: catalogueApi.listCategories,
    staleTime: 10 * 60 * 1000, // Categories rarely change
  });
}

// ------------------------------------------------------------------ //
// Brands
// ------------------------------------------------------------------ //

export function useBrands() {
  return useQuery({
    queryKey: catalogueKeys.brands(),
    queryFn: catalogueApi.listBrands,
    staleTime: 10 * 60 * 1000,
  });
}

// ------------------------------------------------------------------ //
// Mutations (IDS internal only)
// ------------------------------------------------------------------ //

export function useCreateProduct() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: CreateProductPayload) => catalogueApi.create(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: catalogueKeys.all });
    },
  });
}

export function useUpdateProduct(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: UpdateProductPayload) => catalogueApi.update(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: catalogueKeys.product(id) });
      qc.invalidateQueries({ queryKey: catalogueKeys.all });
    },
  });
}

export function useArchiveProduct() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => catalogueApi.archive(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: catalogueKeys.all });
    },
  });
}

export function useSetSpecs(productId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (specs: Array<{ spec_name: string; spec_value: string; spec_unit?: string; sort_order?: number }>) =>
      catalogueApi.setSpecs(productId, specs),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: catalogueKeys.specs(productId) });
    },
  });
}
