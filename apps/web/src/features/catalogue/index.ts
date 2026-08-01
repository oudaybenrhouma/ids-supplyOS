/**
 * Catalogue feature — public exports.
 */
export { ProductCard, ProductGrid, ProductCardSkeleton } from "./components/ProductCard";
export { ProductSpecsTable } from "./components/ProductSpecsTable";
export { ProductForm } from "./components/ProductForm";
export { CatalogueFilters } from "./components/CatalogueFilters";
export {
  useProducts,
  useProduct,
  useCategories,
  useBrands,
  useCreateProduct,
  useUpdateProduct,
  useArchiveProduct,
  catalogueKeys,
} from "./hooks/useCatalogueData";
