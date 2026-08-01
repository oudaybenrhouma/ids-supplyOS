"use client";
/**
 * DashboardKPIs — 4-5 metric cards at the top of the customer dashboard.
 * Shows only cards relevant to the user's role.
 * Uses the shared KPICard + KPIGrid components.
 */
import {
  FileText,
  Receipt,
  ShoppingCart,
  ShieldCheck,
  Package,
} from "lucide-react";
import { KPICard, KPIGrid } from "@/components/ui/KPICard";
import { useAuth } from "@/lib/auth/auth-context";
import { useDashboardKPIs } from "../hooks/useDashboardData";

export function DashboardKPIs() {
  const { can } = useAuth();
  const {
    openRFQs,
    rfqsTotal,
    actionableQuotes,
    quotesTotal,
    activeOrders,
    ordersTotal,
    complianceAtRisk,
    lowStockCount,
    isLoading,
  } = useDashboardKPIs();

  return (
    <KPIGrid cols={4} className="mb-6">
      {/* Open RFQs — visible to roles with rfq:read:own */}
      {can("rfq:read:own") && (
        <KPICard
          label="Demandes en cours"
          value={isLoading ? "—" : openRFQs}
          icon={FileText}
          iconColor="bg-brand-100 text-brand-600"
          href="/rfqs"
          loading={isLoading}
          trend={
            rfqsTotal > 0
              ? { value: rfqsTotal, label: "au total" }
              : undefined
          }
        />
      )}

      {/* Quotes awaiting action — visible to roles with quote:read:own */}
      {can("quote:read:own") && (
        <KPICard
          label="Devis à valider"
          value={isLoading ? "—" : actionableQuotes}
          icon={Receipt}
          iconColor={
            actionableQuotes > 0
              ? "bg-warning-light text-warning-dark"
              : "bg-neutral-100 text-neutral-500"
          }
          href="/quotes?status=sent"
          loading={isLoading}
        />
      )}

      {/* Active orders — visible to roles with order:read:own */}
      {can("order:read:own") && (
        <KPICard
          label="Commandes actives"
          value={isLoading ? "—" : activeOrders}
          icon={ShoppingCart}
          iconColor="bg-brand-100 text-brand-600"
          href="/orders"
          loading={isLoading}
          trend={
            ordersTotal > 0
              ? { value: ordersTotal, label: "au total" }
              : undefined
          }
        />
      )}

      {/* Compliance at risk — visible to roles with compliance:read */}
      {can("compliance:read") && (
        <KPICard
          label="Alertes conformité"
          value={isLoading ? "—" : complianceAtRisk}
          icon={ShieldCheck}
          iconColor={
            complianceAtRisk > 0
              ? "bg-error-light text-error"
              : "bg-success-light text-success"
          }
          href="/compliance"
          loading={isLoading}
        />
      )}

      {/* Low-stock items — only for inventory:read */}
      {can("inventory:read") && (
        <KPICard
          label="Articles en rupture"
          value={isLoading ? "—" : lowStockCount}
          icon={Package}
          iconColor={
            lowStockCount > 0
              ? "bg-warning-light text-warning-dark"
              : "bg-neutral-100 text-neutral-500"
          }
          href="/managed-inventory"
          loading={isLoading}
        />
      )}
    </KPIGrid>
  );
}
