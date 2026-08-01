/**
 * Managed Inventory feature — public exports.
 */

// Components
export { StockLevelBar } from "./components/StockLevelBar";
export { StockStatusBadge } from "./components/StockStatusBadge";
export { InventoryItemCard } from "./components/InventoryItemCard";
export { RecordConsumptionDialog } from "./components/RecordConsumptionDialog";
export { StockCountDialog } from "./components/StockCountDialog";
export { ReplenishmentPanel } from "./components/ReplenishmentPanel";
export { LocationForm } from "./components/LocationForm";
export { AddItemForm } from "./components/AddItemForm";

// Hooks
export {
  useInventoryLocations,
  useInventoryLocation,
  useInventoryItems,
  useInventoryItem,
  useConsumptionEvents,
  useLowStockItems,
  useReplenishmentOrders,
  useReplenishmentOrder,
  useCreateLocation,
  useUpdateLocation,
  useAddItem,
  useUpdateItem,
  useRecordStockCount,
  useRecordConsumption,
  useDeactivateItem,
  useGenerateReplenishment,
} from "./hooks/useInventoryData";
