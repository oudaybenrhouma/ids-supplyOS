/**
 * UI component library — barrel exports.
 * Import from this file in feature pages:
 *   import { Button, DataTable, KPICard, StatusBadge } from "@/components/ui";
 *
 * Never import directly from individual component files in feature code —
 * always use this barrel to catch renames.
 */

// Primitives
export { Button, buttonVariants, type ButtonProps } from "./Button";
export { Input, type InputProps } from "./Input";
export { Badge, StatusBadge, type BadgeProps, type StatusBadgeProps } from "./Badge";
export { Spinner, PageLoader, InlineLoader } from "./Spinner";
export { Alert, InfoAlert, SuccessAlert, WarningAlert, ErrorAlert, type AlertProps } from "./Alert";

// Form controls
export {
  FormField,
  Textarea,
  Checkbox,
  Switch,
  type TextareaProps,
} from "./FormField";
export { Select, type SelectOption, type SelectGroup } from "./Select";

// Layout / page structure
export { PageHeader, Divider, SectionTitle } from "./PageHeader";
export { KPICard, KPIGrid } from "./KPICard";

// Data display
export { DataTable, type Column, type SortDirection } from "./DataTable";
export { Pagination } from "./Pagination";
export { FilterBar } from "./FilterBar";
export { Tabs, type TabItem } from "./Tabs";

// Feedback states
export {
  EmptyState,
  NoRFQsEmpty,
  NoQuotesEmpty,
  NoOrdersEmpty,
  NoResultsEmpty,
  type EmptyStateProps,
} from "./EmptyState";
export {
  LoadingState,
  ErrorState,
  EmptyListState,
  NotFoundState,
} from "./StateViews";
export { ErrorBoundary, RouteError } from "./ErrorBoundary";
export { Toaster } from "./Toaster";

// Overlays / dialogs
export {
  Dialog,
  ConfirmDialog,
  DialogRoot,
  DialogTrigger,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogBody,
  DialogFooter,
  DialogClose,
} from "./Dialog";
export { Tooltip } from "./Tooltip";

// Media / files
export { FileUpload } from "./FileUpload";
export { DocumentCard, DocumentList, type DocumentMeta } from "./DocumentViewer";

// Access control
export {
  PermissionGate,
  RoleGate,
  IDSGate,
  CustomerGate,
} from "./PermissionGate";

// Misc
export { Avatar } from "./Avatar";
