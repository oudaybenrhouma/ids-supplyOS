/**
 * Quotes + Orders feature — public exports.
 */
export { QuoteTotalsCard } from "./components/QuoteTotalsCard";
export { QuoteItemsTable } from "./components/QuoteItemsTable";
export { QuoteLineEditor, makeEmptyLine, type QuoteLine } from "./components/QuoteLineEditor";
export { OrderStatusTimeline } from "./components/OrderStatusTimeline";
export {
  useQuotes, useQuote, useCreateQuote, useUpdateQuote, useSetQuoteLines,
  useSubmitQuoteApproval, useApproveQuote, useSendQuote,
  useAcceptQuote, useRejectQuote, useCancelQuote,
  useOrders, useOrder, useUpdateOrderStatus,
  quoteKeys, orderKeys,
} from "./hooks/useQuoteData";
