# IDS SupplyOS — Product Requirements Document (PRD)

> **Version:** 1.0  
> **Status:** Approved for Development  
> **Created:** 2026-07-28  
> **Last Updated:** 2026-07-28  
> **Owner:** IDS Product & Engineering  
> **Classification:** Internal — Confidential

---

## Table of Contents

1. [Product Overview](#1-product-overview)
2. [Business Context](#2-business-context)
3. [Target Users](#3-target-users)
4. [User Personas](#4-user-personas)
5. [Business Goals](#5-business-goals)
6. [MVP Scope](#6-mvp-scope)
7. [Out of Scope for MVP](#7-out-of-scope-for-mvp)
8. [Functional Requirements](#8-functional-requirements)
9. [Non-Functional Requirements](#9-non-functional-requirements)
10. [Data Requirements](#10-data-requirements)
11. [AI Requirements](#11-ai-requirements)
12. [Compliance & Security Requirements](#12-compliance--security-requirements)
13. [Success Metrics](#13-success-metrics)
14. [Risks & Assumptions](#14-risks--assumptions)
15. [Release Phases](#15-release-phases)

---

## 1. Product Overview

### 1.1 What is IDS SupplyOS?

IDS SupplyOS is the digital operations platform for **IDS** (Industrial Distribution Services), an industrial distributor based in Tunisia. IDS supplies tooling, safety equipment, personal protective equipment (PPE), automation components, maintenance consumables, and related technical services to Tunisian factories and industrial facilities.

IDS SupplyOS transforms IDS's commercial and operational processes — which today rely on telephone calls, email threads, WhatsApp messages, Excel spreadsheets, and manual quote generation — into a structured, auditable, digitally-native workflow platform.

The platform serves **two primary user groups on a single unified system**:

- **Customer users** (procurement officers, buyers, maintenance engineers, HSE officers, approvers) at industrial customer companies — who use the portal to submit purchase requests, receive and accept quotes, track their orders, and manage compliance documents.
- **IDS internal users** (sales representatives, application engineers, warehouse staff, managers, administrators) — who use the platform to manage customer accounts, draft and approve quotes, manage the product catalogue, track orders, log sales activity, and manage compliance documents on behalf of customers.

### 1.2 What Problem Does It Solve?

| Current Pain | How IDS SupplyOS Solves It |
|---|---|
| Quotes take 2–5 days via phone/email | Customer submits structured RFQ; sales rep drafts and sends quote same day |
| No record of past quotes or orders | Full searchable history of RFQs, quotes, orders per customer |
| Certificates and compliance docs scattered in email | Centralized compliance document library with expiry tracking and alerts |
| Customers call/WhatsApp to ask for delivery status | Real-time order tracking visible to customer portal users |
| Repeat orders require starting from scratch | Reorder from previous order or quote in one click |
| Sales activity logged inconsistently or not at all | Structured CRM activity log per customer account |
| No visibility into which products customers actually need | Structured catalogue, quote, and order data provides procurement intelligence |
| Compliance document renewals missed | Automated expiry alerts to customer HSE contacts and IDS team |

### 1.3 Platform Philosophy

IDS SupplyOS is **not** a public e-commerce store. It is a **closed, invitation-only B2B operations platform**. Customers do not browse a public catalogue and check out with a credit card. Industrial procurement is relationship-driven, specification-driven, and compliance-sensitive. Most products are quote-based. The platform accelerates the existing IDS commercial relationship — it does not replace the human relationship.

---

## 2. Business Context

### 2.1 About IDS

IDS is an industrial distributor operating in Tunisia, serving manufacturing, petrochemical, food processing, pharmaceutical, construction, and infrastructure sectors. IDS's value proposition is technical expertise, local availability, speed of quotation, and managed supply relationships — not simply the lowest price.

### 2.2 Market Context

Tunisian industrial procurement is largely transacted by:
- Direct telephone or WhatsApp contact with suppliers
- Email-based quote requests and responses
- Paper-based or Excel-based purchase orders and records

Digital procurement platforms common in Europe or the Gulf (Ariba, Coupa, Jaggaer) are inaccessible at the SME factory level due to cost, complexity, and language barriers. IDS SupplyOS fills this gap for IDS's customer base with a platform calibrated to local workflow realities: French-language primary interface, Tunisian Dinar (TND) pricing, Tunisian tax and compliance contexts, and integration with IDS's own operations.

### 2.3 Strategic Rationale

IDS SupplyOS is a strategic investment, not an IT project. The platform:

1. **Creates structural customer lock-in** — customers who manage their compliance documents, reorder history, and managed inventory on the platform have meaningful switching costs.
2. **Enables recurring revenue** — compliance document subscriptions and managed inventory contracts are recurring, predictable revenue streams.
3. **Creates proprietary data assets** — structured product, quote, order, and compliance data enables AI-assisted procurement, demand forecasting, and personalized recommendations unavailable to competitors.
4. **Scales sales capacity without headcount** — self-service RFQ submission and automated quote workflows allow IDS to handle more customers per sales rep.
5. **Differentiates IDS from price-only competitors** — service, visibility, compliance management, and AI assistance are difficult for smaller distributors to replicate.

### 2.4 Why Not Public E-Commerce First?

Public product catalogues with checkout are explicitly **not the MVP priority** for the following reasons:

- The majority of IDS products are **quote-based** — prices are negotiated per customer, volume, and application. A public fixed-price catalogue would misrepresent IDS's commercial model.
- Industrial B2B purchasing requires **specification validation**, **compliance checking**, and **application suitability review** — automated add-to-cart flows are inappropriate for most product categories.
- The compliance, managed inventory, and CRM differentiation points are **only available in an authenticated platform context** — a public storefront does not expose these advantages.
- Building a compliant, secure, operationally correct B2B portal is **higher priority** than public discovery. Public catalogue pages are a V2 consideration once the core platform is validated.

---

## 3. Target Users

### 3.1 IDS Internal Users

| Role | Description | Key Responsibilities |
|---|---|---|
| `IDS_ADMIN` | Platform administrator | User management, system configuration, all access |
| `IDS_MANAGER` | Sales or operations manager | Quote approval, customer account management, performance oversight |
| `IDS_SALES` | Sales representative | Customer relationship, RFQ review, quote drafting, CRM activity |
| `IDS_ENGINEER` | Application/product engineer | Technical specification support, catalogue management, compliance docs |
| `IDS_WAREHOUSE` | Warehouse/logistics operator | Order processing, shipment tracking, inventory management |
| `IDS_SUPPORT` | Customer support agent | Order status, document retrieval, customer queries |

### 3.2 Customer Users

| Role | Description | Key Responsibilities |
|---|---|---|
| `CUSTOMER_ADMIN` | Customer's platform administrator | Manage own company users, sites, settings |
| `CUSTOMER_BUYER` | Procurement officer / buyer | Submit RFQs, view quotes, track orders, reorder |
| `CUSTOMER_APPROVER` | Commercial approver | Review and accept/reject quotes on behalf of the company |
| `CUSTOMER_HSE` | Health, Safety, Environment officer | Access compliance documents, certificates, SDS sheets |
| `CUSTOMER_MAINTENANCE` | Maintenance engineer | Submit technical RFQs, request spare parts, view product specs |

### 3.3 Future Users (Post-MVP)

| Role | Description |
|---|---|
| `SUPPLIER_USER` | Supplier portal for IDS's supply chain partners |
| `PARTNER_USER` | Third-party partners or agents operating within the platform |

---

## 4. User Personas

### Persona 1 — Karim, Procurement Manager at a Tunis Manufacturing Plant

**Company:** A medium-sized food processing plant, ~450 employees, ISO 22000 certified.  
**Role on platform:** `CUSTOMER_BUYER` / `CUSTOMER_ADMIN`  
**Situation:** Karim manages procurement for all MRO (Maintenance, Repair & Operations) supplies and safety equipment. He currently coordinates with 8–12 suppliers via phone and WhatsApp. He loses hours per week chasing quote statuses, tracking certificates, and searching email for previous orders.  
**Goals:**  
- Submit a batch of 15 product requests in under 10 minutes
- See which quotes are pending approval from his director
- Download the CE certificate for a product immediately without calling IDS
- Reorder last month's PPE kit with one action  

**Frustrations:** "I send an email asking for a quote and I have no idea if anyone is working on it. Then I have to call to follow up."  

**Success indicator:** Karim submits all RFQs via the portal and reduces supplier call time by 60%.

---

### Persona 2 — Sana, HSE Officer at a Petrochemical Site in Sfax

**Company:** A petrochemical processing facility, ~1,200 employees.  
**Role on platform:** `CUSTOMER_HSE`  
**Situation:** Sana is responsible for ensuring all safety equipment, PPE, and chemical handling products on site are certified, current, and traceable. She manages over 300 compliance documents across 40+ product categories. Documents are currently stored in a shared folder with no expiry tracking.  
**Goals:**  
- Know which certificates expire in the next 90 days
- Download product safety data sheets (SDS/MSDS) instantly
- Request a renewal before the expiry date without going through procurement
- Show auditors a clean document trail  

**Frustrations:** "Last year we failed an audit because a calibration certificate expired and nobody noticed. I need alerts before it happens."  

**Success indicator:** Zero compliance document lapses; audit preparation time reduced by 70%.

---

### Persona 3 — Mohamed, IDS Sales Representative (Tunis region)

**Company:** IDS (internal user)  
**Role on platform:** `IDS_SALES`  
**Situation:** Mohamed manages 35 customer accounts. He currently creates quotes in Excel, emails them as PDF attachments, and tracks follow-ups in his personal notes. He has no visibility into whether customers read his quotes, and the quoting process takes 2–3 hours per quote.  
**Goals:**  
- Draft a quote for a customer RFQ in 30 minutes
- See immediately when a customer accepts a quote
- Log a call or meeting against a customer account in 2 minutes
- Know which customers have not ordered in 60+ days  

**Frustrations:** "I send a quote and then I don't know if the client even opened it. I waste time following up by phone on quotes that were already rejected."  

**Success indicator:** Average quote creation time drops from 2.5 hours to 45 minutes; follow-up calls reduced by 50%.

---

### Persona 4 — Riadh, Maintenance Engineer at a Textile Factory in Monastir

**Company:** A textile manufacturing facility, ~600 employees.  
**Role on platform:** `CUSTOMER_MAINTENANCE`  
**Situation:** Riadh is responsible for keeping production machinery running. He needs spare parts, cutting tools, lubricants, and consumables quickly. He often doesn't know the exact catalogue reference — he describes the part and relies on IDS to identify the right product.  
**Goals:**  
- Submit an RFQ with a photo and description when he doesn't have a part number
- Get a quote back quickly — production downtime costs are high
- Track whether his urgent order has shipped
- Access technical datasheets without calling IDS  

**Frustrations:** "When a machine breaks down I don't have 3 days to wait for a quote. I need to know if IDS has the part and when it can arrive."  

**Success indicator:** Emergency RFQ to quote turnaround under 4 hours for stocked items.

---

### Persona 5 — Leila, IDS Operations Manager

**Company:** IDS (internal user)  
**Role on platform:** `IDS_MANAGER`  
**Situation:** Leila oversees the sales team and operations. She currently has no consolidated view of quote pipeline, win rates, or customer activity across the team. Reports are manual and weekly at best.  
**Goals:**  
- See a dashboard of open RFQs, quotes pending approval, and orders in transit
- Approve quotes above a certain value before they are sent to customers
- Identify which customers are declining in order frequency
- Review sales rep CRM activity and follow-up rates  

**Frustrations:** "I only know what's happening when someone tells me. If a big quote gets rejected and nobody logs it, I find out a month later when revenue is down."  

**Success indicator:** Full pipeline visibility in real time; quote approval cycle under 2 hours.

---

## 5. Business Goals

| # | Goal | Measurable Target | Platform Mechanism |
|---|---|---|---|
| BG-01 | Increase quote speed | Average RFQ-to-quote time ≤ 24 hours (MVP), ≤ 4 hours (V2 AI-assisted) | Structured RFQ → notification to sales rep → in-platform quote builder |
| BG-02 | Increase quote conversion rate | Quote acceptance rate ≥ 45% (baseline TBD) | Faster turnaround, quote history, digital acceptance audit trail |
| BG-03 | Increase repeat order rate | Repeat order rate ≥ 60% within 90 days of delivery | One-click reorder from order history; proactive reorder reminders |
| BG-04 | Reduce manual sales workload | Time spent on manual quoting reduced by 50% | Quote builder, AI draft assist, product catalogue auto-match |
| BG-05 | Capture structured data | 100% of quotes and orders processed through the platform within 12 months | Mandatory platform workflow for all active customer accounts |
| BG-06 | Build compliance subscription revenue | 10 compliance subscription customers within 12 months of launch | Compliance module with expiry tracking, renewal alerts, document vault |
| BG-07 | Launch managed inventory pilots | 3 managed inventory contracts by end of Year 1 | Managed inventory module (V2), reorder threshold monitoring |
| BG-08 | Platform adoption | 80% of active IDS customers with at least 1 portal login within 6 months | Onboarding flow, email invitations, sales rep-led activation |
| BG-09 | Reduce customer service calls | Inbound "where is my order" calls reduced by 40% | Real-time order tracking in customer portal |
| BG-10 | Scalability foundation | Platform supports 500 concurrent users, 200 active customer organizations | Architecture designed for horizontal scale from day one |

---

## 6. MVP Scope

The MVP is the minimum set of capabilities that (a) delivers genuine value to customers and IDS sales teams, (b) enables IDS to onboard real customers and process real commercial transactions through the platform, and (c) generates the data foundation for V2 intelligence features.

The MVP is structured around **three core workflows**:

1. **RFQ → Quote → Order** — the primary commercial transaction cycle
2. **Compliance Document Management** — the primary retention and upsell mechanism
3. **IDS Internal Operations** — CRM, catalogue management, and dashboards

### 6.1 Module 1 — Authentication & Authorization ✦ MVP

- Secure login with email and password
- Role-based access control with all defined roles (`IDS_ADMIN`, `IDS_MANAGER`, `IDS_SALES`, `IDS_ENGINEER`, `IDS_WAREHOUSE`, `IDS_SUPPORT`, `CUSTOMER_ADMIN`, `CUSTOMER_BUYER`, `CUSTOMER_APPROVER`, `CUSTOMER_HSE`, `CUSTOMER_MAINTENANCE`)
- httpOnly cookie-based session management with CSRF protection
- JWT access + refresh token rotation
- Server-side session revocation
- User invitation by IDS_ADMIN
- Password change and account management
- MFA-ready architecture (TOTP) — enforcement in V2
- Audit log for all auth events

### 6.2 Module 2 — Organizations, Customer Accounts, Contacts, and Sites ✦ MVP

- IDS creates and manages customer organizations
- Each organization has: name, tax ID, address, contacts, industry, assigned sales rep
- Each organization can have multiple factory sites with addresses and site contacts
- Customer users belong to one organization and optionally one site
- IDS internal users belong to the IDS organization
- Organization-level tenant isolation enforced on all data access
- Customer ADMIN can view and manage their own organization users

### 6.3 Module 3 — Product Catalogue ✦ MVP

- Hierarchical product categories (e.g., Sécurité > EPI > Casques)
- Product records: SKU, name, description, brand, specifications, unit of measure, images
- Product visibility control: `public`, `customer_visible`, `internal_only`, `inactive`, `discontinued`
- Product status: `active`, `draft`, `archived`
- List price field — optional; most products are quote-based (`is_quote_based = true`)
- Internal cost price — never visible to customer users
- Search, filter by category, brand, status, visibility
- Bulk product upload (CSV) by IDS internal users
- IDS_ADMIN and IDS_ENGINEER manage the catalogue
- Customers can browse and search the catalogue (visible products only)

### 6.4 Module 4 — Product Documents, Certificates, Datasheets ✦ MVP

- File attachments per product: datasheets, safety data sheets (SDS/MSDS), installation manuals, CE certificates, test reports, declarations of conformity
- Document types: `datasheet`, `certificate`, `safety_data_sheet`, `manual`, `compliance_report`, `test_report`, `declaration_of_conformity`, `calibration_certificate`, `other`
- Language tagging per document
- Visibility control: public or customer-authenticated only
- Customer users can download product documents for products they have ordered or requested
- IDS_ENGINEER uploads and manages product documents

### 6.5 Module 5 — RFQ Workflow ✦ MVP

**RFQ lifecycle:** `draft → submitted → in_review → quoted → converted | cancelled`

**Customer workflow:**
- Customer creates an RFQ (draft) with: subject, line items (product description, quantity, UOM, optional target price), required delivery date, delivery address, special requirements
- Each line item can reference a catalogue product or describe a product not yet in the catalogue (free-text description + manufacturer part number)
- Customer can attach supporting documents (drawings, photos, specs)
- Customer submits the RFQ — status changes to `submitted`
- Customer can view the status of their RFQ at any time
- Customer cannot edit a submitted RFQ (must cancel and resubmit, or IDS handles in-review)

**IDS internal workflow:**
- IDS_SALES receives notification of new RFQ
- IDS_SALES reviews the RFQ — status changes to `in_review`
- IDS_SALES can assign the RFQ to another IDS user
- IDS_SALES can add internal notes (never visible to customer)
- IDS_SALES creates a quote from the RFQ — status changes to `quoted`
- IDS_SALES or IDS_MANAGER can cancel an RFQ with a reason
- When the quote is accepted and converted to an order, RFQ status → `converted`

**Reference number generation:** Auto-generated, human-readable (e.g., `RFQ-2026-001847`)

**Notifications:**
- Customer receives email/in-app notification when RFQ status changes
- IDS_SALES receives email/in-app notification when new RFQ is submitted or assigned

### 6.6 Module 6 — Quote Workflow ✦ MVP

**Quote lifecycle:** `draft → pending_internal_approval → approved → sent → accepted | rejected | expired | cancelled`

**IDS internal workflow:**
- IDS_SALES or IDS_ENGINEER creates a quote (may be linked to an RFQ)
- Quote contains: line items (product, quantity, UOM, unit price, discount, line total), subtotal, tax (TVA 19%), total, validity period, payment terms, delivery terms, notes to customer
- Internal-only fields: unit cost, line margin, gross margin, total cost — **never returned to customer APIs**
- Quotes above a configurable value threshold require `IDS_MANAGER` approval before sending
- IDS_MANAGER reviews the quote — status → `pending_internal_approval` → `approved`
- IDS_SALES sends the approved quote to the customer — status → `sent`
- Quote expires after validity period if not accepted

**Customer workflow:**
- Customer receives email notification with a link to the quote
- Customer views the quote in the portal: line items, totals, delivery terms, notes (no cost/margin data)
- `CUSTOMER_APPROVER` or `CUSTOMER_ADMIN` can accept or reject the quote
- Acceptance is timestamped, IP-logged, and audited (legally binding)
- Customer can provide a rejection reason
- Accepted quote automatically creates an order

**Business rules:**
- A quote cannot be sent to the customer without IDS approval (prevents draft quotes reaching customers)
- AI may assist in drafting quotes but cannot finalize or send them
- Customer acceptance is the only authorized way to convert a quote to an order
- Quote acceptance is auditable and irrevocable once confirmed

**Reference number generation:** Auto-generated (e.g., `QT-2026-004231`)
**Idempotency:** Quote creation endpoints use idempotency keys to prevent duplicate submissions

### 6.7 Module 7 — Order Tracking ✦ MVP

**Order lifecycle:** `pending → confirmed → processing → partially_shipped → shipped → delivered | cancelled`

- Orders created automatically from accepted quotes
- Customer PO number field (optional, for customer internal reference)
- Order line items mirror the accepted quote items
- IDS_WAREHOUSE updates order status as processing progresses
- Tracking number and carrier can be added by IDS_WAREHOUSE
- Order event log: timestamped events visible to the customer (e.g., "Commande confirmée", "Expédiée", "Livrée")
- Internal events can be hidden from customer view
- Customer can view current order status and event history in the portal
- Email notification on status changes (configurable per customer)
- Delivery date: requested by customer, confirmed by IDS, actual recorded on delivery

**What order tracking does NOT include in MVP:**
- Real-time GPS tracking
- Automated carrier API integration (status updates are manual)
- Invoice generation (deferred to V2)
- Customer signature on delivery (deferred to V2)

### 6.8 Module 8 — Basic CRM Activity Tracking ✦ MVP

- IDS internal users log activities against customer accounts
- Activity types: `call`, `email`, `visit`, `demo`, `follow_up`, `note`, `other`
- Each activity: subject, description, outcome, activity date, follow-up date
- Activities can be linked to a specific RFQ, quote, or order
- Activity list view per customer account for IDS_SALES and IDS_MANAGER
- Follow-up date field with overdue indicator on dashboard
- Customer users have no access to CRM activity data

**What CRM does NOT include in MVP:**
- Email integration (syncing Gmail/Outlook into CRM)
- Pipeline kanban view
- Automated follow-up sequences
- Lead scoring

### 6.9 Module 9 — Compliance Document Library & Expiry Tracking ✦ MVP

This module is a primary differentiator and future revenue driver. It is in scope for MVP.

**Core capabilities:**
- Compliance document records per organization, with optional links to: specific site, specific product, specific order
- Document types: `certificate`, `safety_data_sheet`, `compliance_report`, `test_report`, `declaration_of_conformity`, `calibration_certificate`, `other`
- Document metadata: title, reference number, issuing body, standard referenced, issue date, expiry date, language
- File storage: PDF, image, Word document — stored in object storage (MinIO/S3), served via signed URLs
- Document status: `active`, `expired`, `superseded`, `pending_review`, `archived`
- **Expiry tracking:** Configurable reminder X days before expiry (default: 30 days)
- **Expiry alerts:** Automated email notification to `CUSTOMER_HSE` contacts and assigned IDS sales rep when a document is approaching expiry
- Customer portal: CUSTOMER_HSE and CUSTOMER_ADMIN can browse, filter, and download their organization's compliance documents
- IDS internal: IDS_ENGINEER uploads and manages compliance documents on behalf of customers
- Audit trail: all uploads, downloads, and reviews logged

**What compliance does NOT include in MVP:**
- Automated certificate renewal ordering
- Third-party certification body API integrations
- Regulatory database lookups
- Multi-document workflow approvals

### 6.10 Module 10 — Notifications & Email Integration ✦ MVP

- In-app notification inbox for all users
- Email notifications triggered by key events:
  - RFQ submitted (to IDS_SALES)
  - RFQ status changed (to customer)
  - Quote sent (to customer)
  - Quote accepted/rejected (to IDS_SALES)
  - Order status changed (to customer)
  - Compliance document expiring (to CUSTOMER_HSE, IDS_SALES)
- Email templates branded with IDS identity
- User notification preferences (enable/disable by event type)
- Unread notification count in portal navigation

### 6.11 Module 11 — Dashboards & Analytics ✦ MVP

**IDS internal dashboard (`IDS_SALES`, `IDS_MANAGER`, `IDS_ADMIN`):**
- Open RFQs requiring attention (assigned to me, unassigned)
- Quotes pending approval
- Quotes sent but not yet responded to (aging)
- Orders in transit
- Recent CRM activities and overdue follow-ups
- Customer accounts by activity level (active, inactive 30/60/90 days)
- Compliance documents expiring in next 30/60/90 days
- Basic pipeline metrics: number of RFQs, quotes, orders per period

**Customer portal dashboard (`CUSTOMER_ADMIN`, `CUSTOMER_BUYER`):**
- My open RFQs and their statuses
- Quotes awaiting my acceptance
- My recent orders and delivery status
- Compliance documents expiring soon

**What dashboards do NOT include in MVP:**
- Advanced BI / OLAP reporting
- Revenue analytics (margin reporting)
- Product demand forecasting
- Customer lifetime value calculations
- Custom report builder

---

## 7. Out of Scope for MVP

The following features are explicitly excluded from MVP and assigned to V2 or V3. These exclusions are deliberate — they reduce scope to accelerate time to value and ensure the core workflows are built correctly first.

| Feature | Reason for Exclusion | Target Phase |
|---|---|---|
| **Public product catalogue** (unauthenticated, browsable) | Most products are quote-based; public pricing misrepresents IDS's model | V2 |
| **Self-service customer registration** | IDS controls customer onboarding; invitation-only is correct for B2B | V2 |
| **Shopping cart / checkout** | Not appropriate for industrial B2B quote-based model | V3 |
| **Invoice generation** | Requires accounting integration; deferred | V2 |
| **Supplier portal** | Supplier-facing functionality requires separate design | V2 |
| **Managed inventory module** (full) | Requires inventory counts, IoT triggers, consignment contracts | V2 |
| **AI RFQ extraction** (automated) | AI infrastructure; deferred to V2 with human-in-the-loop | V2 |
| **AI quote copilot** (automated) | Deferred; manual quote building is MVP | V2 |
| **Product recommendation engine** | Requires order data history; builds naturally after MVP | V2 |
| **Reorder prediction** | Same as above | V2 |
| **MFA enforcement** | Architecture is MFA-ready; enforcement deferred | V2 |
| **Arabic language interface** | Architecture supports it; translation work deferred | V2 |
| **English language interface** | Same as above | V2 |
| **Real-time GPS delivery tracking** | Requires carrier API integrations | V3 |
| **Automated carrier status sync** | Same | V3 |
| **Customer e-signature on delivery** | V3 |
| **Email/calendar integration for CRM** | Requires OAuth integrations | V2 |
| **Marketplace / third-party products** | Separate business model decision | V3+ |
| **ERP integration** | Requires IDS ERP assessment | V2 |
| **Customer loyalty / incentives** | V3 |
| **IoT inventory sensors** | Hardware dependency; managed inventory V2 first | V3 |
| **Mobile native app** | Responsive web first; native apps in V3 if needed | V3 |

---

## 8. Functional Requirements

### 8.1 Authentication & Authorization

| ID | Requirement | Priority |
|---|---|---|
| AUTH-01 | Users authenticate with email and password | Must Have |
| AUTH-02 | Passwords must be ≥ 8 characters, include uppercase and a digit | Must Have |
| AUTH-03 | Sessions use httpOnly secure cookies with CSRF protection | Must Have |
| AUTH-04 | Access tokens expire in 30 minutes; refresh tokens in 7 days | Must Have |
| AUTH-05 | Refresh tokens are server-side revocable | Must Have |
| AUTH-06 | All roles defined in Section 3 must be supported | Must Have |
| AUTH-07 | Role permissions enforced at API layer, not only UI | Must Have |
| AUTH-08 | IDS_ADMIN can create, deactivate, and manage users | Must Have |
| AUTH-09 | Deactivated users cannot log in | Must Have |
| AUTH-10 | Failed login attempts are logged in the audit log | Must Have |
| AUTH-11 | Users can change their own password | Must Have |
| AUTH-12 | IDS_ADMIN can reset any user's password | Must Have |
| AUTH-13 | MFA architecture (TOTP) is implemented but not enforced in MVP | Should Have |

### 8.2 Organizations & Sites

| ID | Requirement | Priority |
|---|---|---|
| ORG-01 | IDS_ADMIN and IDS_MANAGER can create customer organizations | Must Have |
| ORG-02 | An organization has: name, slug, tax ID, industry, country, address, contact details | Must Have |
| ORG-03 | An organization can have multiple sites | Must Have |
| ORG-04 | Sites have: name, address, site contact name/email/phone | Must Have |
| ORG-05 | Customer users can only access data for their own organization | Must Have |
| ORG-06 | IDS internal users can access all organization data per their role | Must Have |
| ORG-07 | A customer user can optionally be restricted to a specific site | Should Have |
| ORG-08 | CUSTOMER_ADMIN can view their organization's users | Must Have |
| ORG-09 | CUSTOMER_ADMIN can invite new users to their organization (within allowed roles) | Should Have |
| ORG-10 | IDS_SALES is assigned as the primary contact for each organization | Must Have |

### 8.3 Product Catalogue

| ID | Requirement | Priority |
|---|---|---|
| CAT-01 | Products have: SKU, name, description, brand, MPN, category, images, UOM | Must Have |
| CAT-02 | Products have a visibility field: `public`, `customer_visible`, `internal_only`, `inactive`, `discontinued` | Must Have |
| CAT-03 | Products have a status: `active`, `draft`, `archived` | Must Have |
| CAT-04 | Customer-facing APIs must never return products with `internal_only` visibility | Must Have |
| CAT-05 | List price is optional; most products are `is_quote_based = true` | Must Have |
| CAT-06 | Cost price is stored internally and never returned in customer-facing APIs | Must Have |
| CAT-07 | Hierarchical product categories support up to 3 levels | Must Have |
| CAT-08 | Products can be searched by name, SKU, brand, description (full-text) | Must Have |
| CAT-09 | Products can be filtered by category, brand, status, visibility | Must Have |
| CAT-10 | IDS_ENGINEER and IDS_ADMIN can create, edit, and archive products | Must Have |
| CAT-11 | Product documents (datasheets, SDS, certs) are attached per product | Must Have |
| CAT-12 | Bulk product import via CSV (IDS internal only) | Should Have |

### 8.4 RFQ Workflow

| ID | Requirement | Priority |
|---|---|---|
| RFQ-01 | Customer users with `rfq:create` permission can create RFQs | Must Have |
| RFQ-02 | An RFQ contains: subject, description, required delivery date, delivery address, special requirements | Must Have |
| RFQ-03 | An RFQ contains ≥ 1 line item: product description, quantity, UOM, optional catalogue product link, optional target price | Must Have |
| RFQ-04 | Customers can attach supporting documents to an RFQ | Must Have |
| RFQ-05 | RFQ status follows the defined lifecycle: `draft → submitted → in_review → quoted → converted | cancelled` | Must Have |
| RFQ-06 | RFQ status transitions are enforced — invalid transitions are rejected | Must Have |
| RFQ-07 | Customer users can view all RFQs for their organization | Must Have |
| RFQ-08 | Customer users cannot edit a submitted RFQ | Must Have |
| RFQ-09 | IDS_SALES can view all submitted RFQs across all organizations | Must Have |
| RFQ-10 | IDS_SALES can assign an RFQ to a team member | Must Have |
| RFQ-11 | IDS_SALES can add internal notes to an RFQ (not visible to customer) | Must Have |
| RFQ-12 | RFQ reference numbers are auto-generated and unique | Must Have |
| RFQ-13 | Customer receives email notification on RFQ status change | Must Have |
| RFQ-14 | IDS_SALES receives notification on new RFQ submission | Must Have |
| RFQ-15 | IDS_SALES can cancel an RFQ with a reason | Must Have |

### 8.5 Quote Workflow

| ID | Requirement | Priority |
|---|---|---|
| QUOT-01 | IDS_SALES and IDS_ENGINEER can create quotes, optionally linked to an RFQ | Must Have |
| QUOT-02 | A quote contains: customer org, line items (product, qty, UOM, unit price, discount, line total), subtotal, tax rate, tax amount, total | Must Have |
| QUOT-03 | A quote contains: payment terms, delivery terms, delivery days, validity period, notes to customer | Must Have |
| QUOT-04 | Internal fields (unit cost, line margin, total cost, gross margin) are stored but never returned to customer APIs | Must Have |
| QUOT-05 | Quote status follows: `draft → pending_internal_approval → approved → sent → accepted | rejected | expired | cancelled` | Must Have |
| QUOT-06 | Quotes above a configurable approval threshold require `IDS_MANAGER` or `IDS_ADMIN` approval | Must Have |
| QUOT-07 | A quote cannot be sent to a customer without prior IDS approval | Must Have |
| QUOT-08 | `CUSTOMER_APPROVER` or `CUSTOMER_ADMIN` can accept or reject a sent quote | Must Have |
| QUOT-09 | Quote acceptance is timestamped and IP-logged for audit | Must Have |
| QUOT-10 | Accepted quote automatically triggers order creation | Must Have |
| QUOT-11 | Customer receives email when a quote is sent | Must Have |
| QUOT-12 | IDS_SALES receives notification when a quote is accepted or rejected | Must Have |
| QUOT-13 | Quotes have a configurable validity period; expired quotes cannot be accepted | Must Have |
| QUOT-14 | Quote reference numbers are auto-generated and unique | Must Have |
| QUOT-15 | Idempotency key prevents duplicate quote creation on network retry | Must Have |
| QUOT-16 | Customer can provide a written reason for quote rejection | Should Have |

### 8.6 Order Tracking

| ID | Requirement | Priority |
|---|---|---|
| ORD-01 | Orders are created automatically from accepted quotes | Must Have |
| ORD-02 | Order status follows: `pending → confirmed → processing → partially_shipped → shipped → delivered | cancelled` | Must Have |
| ORD-03 | IDS_WAREHOUSE can update order status | Must Have |
| ORD-04 | IDS_WAREHOUSE can add tracking number and carrier | Must Have |
| ORD-05 | Order events are logged with timestamps and visible to the customer | Must Have |
| ORD-06 | Internal order events can be hidden from customer view | Must Have |
| ORD-07 | Customer users can view their own organization's orders | Must Have |
| ORD-08 | Customer users can filter orders by status, date range, reference number | Must Have |
| ORD-09 | Customer receives email notification on order status change | Must Have |
| ORD-10 | Orders contain: reference number, customer PO number (optional), line items, totals, delivery address, requested/confirmed/actual delivery dates | Must Have |
| ORD-11 | Orders cannot be edited after confirmation (amend via new RFQ) | Must Have |
| ORD-12 | Customer can view the order event timeline (e.g., confirmed, packed, shipped, delivered) | Must Have |

### 8.7 CRM Activity Tracking

| ID | Requirement | Priority |
|---|---|---|
| CRM-01 | IDS_SALES and IDS_MANAGER can log activities against a customer organization | Must Have |
| CRM-02 | Activity types: `call`, `email`, `visit`, `demo`, `follow_up`, `note`, `other` | Must Have |
| CRM-03 | Each activity has: type, subject, description, outcome, activity date, optional follow-up date | Must Have |
| CRM-04 | Activities can be linked to a specific RFQ, quote, or order | Should Have |
| CRM-05 | IDS users can view all activities for a customer account sorted by date | Must Have |
| CRM-06 | Overdue follow-ups are surfaced on the IDS dashboard | Must Have |
| CRM-07 | Customer users have no access to CRM activity data | Must Have |

### 8.8 Compliance Document Library

| ID | Requirement | Priority |
|---|---|---|
| COMP-01 | Compliance documents are linked to an organization and optionally a site, product, or order | Must Have |
| COMP-02 | Document types include: `certificate`, `safety_data_sheet`, `compliance_report`, `test_report`, `declaration_of_conformity`, `calibration_certificate`, `other` | Must Have |
| COMP-03 | Each document has: title, reference number, issuing body, standard, language, issue date, expiry date, file | Must Have |
| COMP-04 | Files are stored in object storage (MinIO/S3) and served via signed URLs | Must Have |
| COMP-05 | Document status: `active`, `expired`, `superseded`, `pending_review`, `archived` | Must Have |
| COMP-06 | Expiry date is tracked; documents are flagged as expiring when within the reminder window | Must Have |
| COMP-07 | Automated email alert sent to `CUSTOMER_HSE` and IDS_SALES when a document expires within the reminder window | Must Have |
| COMP-08 | Reminder window is configurable per document (default: 30 days) | Must Have |
| COMP-09 | `CUSTOMER_HSE` and `CUSTOMER_ADMIN` can browse and download their organization's compliance documents | Must Have |
| COMP-10 | IDS_ENGINEER and IDS_ADMIN can upload and manage compliance documents | Must Have |
| COMP-11 | All document uploads and downloads are logged in the audit log | Must Have |
| COMP-12 | Documents can be filtered by: type, status, expiry date, product, site | Must Have |

### 8.9 Notifications

| ID | Requirement | Priority |
|---|---|---|
| NOTIF-01 | In-app notification inbox visible to all users | Must Have |
| NOTIF-02 | Email notifications sent for all key business events (see Module 10) | Must Have |
| NOTIF-03 | Users can configure which email notifications they receive | Should Have |
| NOTIF-04 | Unread notification count shown in portal navigation | Must Have |
| NOTIF-05 | Notifications link directly to the relevant record (deep links) | Must Have |
| NOTIF-06 | Email notifications are branded with IDS identity | Must Have |
| NOTIF-07 | Notification delivery is handled asynchronously via background worker | Must Have |

### 8.10 Dashboards

| ID | Requirement | Priority |
|---|---|---|
| DASH-01 | IDS internal dashboard shows: open RFQs, quotes pending approval, quotes pending customer response, active orders, overdue follow-ups | Must Have |
| DASH-02 | Customer portal dashboard shows: my open RFQs, quotes awaiting acceptance, recent orders, expiring compliance docs | Must Have |
| DASH-03 | Dashboard data is loaded with pagination; large lists are not rendered in full | Must Have |
| DASH-04 | Dashboard updates without full page reload (client-side data fetching) | Must Have |
| DASH-05 | IDS_MANAGER can see pipeline metrics: RFQs received, quotes sent, conversion rate | Should Have |

---

## 9. Non-Functional Requirements

### 9.1 Performance

| ID | Requirement |
|---|---|
| PERF-01 | API p95 response time ≤ 500ms for common read endpoints under normal load |
| PERF-02 | Dashboard initial load ≤ 3 seconds on a 10 Mbps connection |
| PERF-03 | All list endpoints are paginated; no full-table scans served to the API |
| PERF-04 | File uploads and AI tasks are processed asynchronously (background worker) |
| PERF-05 | Database queries avoid N+1 patterns |
| PERF-06 | Compliance expiry alert job runs daily, not on every request |

### 9.2 Scalability

| ID | Requirement |
|---|---|
| SCALE-01 | Platform must support 500 concurrent authenticated users at MVP launch |
| SCALE-02 | Platform must support 200 active customer organizations |
| SCALE-03 | Architecture must allow horizontal API scaling without code changes |
| SCALE-04 | Object storage is abstracted — AWS S3 or MinIO interchangeable |

### 9.3 Reliability

| ID | Requirement |
|---|---|
| REL-01 | Target availability: 99.5% uptime during business hours (Mon–Sat, 07:00–20:00 Tunisia time) |
| REL-02 | Database backups: daily automated backup with 30-day retention |
| REL-03 | Background jobs are retried on failure with exponential backoff |
| REL-04 | Health endpoints `/health` and `/ready` are available for monitoring |
| REL-05 | Application errors are captured by Sentry or equivalent |

### 9.4 Usability

| ID | Requirement |
|---|---|
| UX-01 | Primary language is French; all UI strings must support future translation |
| UX-02 | Platform is responsive and usable on mobile browsers (procurement teams use phones) |
| UX-03 | WCAG 2.1 AA accessibility compliance for all core user flows |
| UX-04 | Core procurement workflows (RFQ submission, quote acceptance) completable in ≤ 5 user actions |
| UX-05 | Error messages are human-readable in French; not raw error codes |
| UX-06 | Status badges use color AND text — color alone is not sufficient for accessibility |

### 9.5 Maintainability

| ID | Requirement |
|---|---|
| MAINT-01 | Clean Architecture: no business logic in routers, no database calls in domain layer |
| MAINT-02 | All business lifecycle transitions (RFQ, quote, order) are tested as unit tests |
| MAINT-03 | Database migrations are versioned with Alembic; schema changes are never done manually |
| MAINT-04 | No hardcoded secrets; all configuration via environment variables |
| MAINT-05 | OpenAPI documentation is auto-generated and kept current |

---

## 10. Data Requirements

### 10.1 Data Entities (MVP)

| Entity | Owner | Tenant-Scoped | Soft Delete |
|---|---|---|---|
| Organization | IDS | No (is the tenant) | No — deactivate |
| OrganizationSite | Organization | Yes | No — deactivate |
| User | Organization | Yes | No — deactivate |
| Product | IDS | No (global catalogue) | No — status field |
| ProductCategory | IDS | No | No |
| ProductDocument | IDS | No | No — status field |
| RFQ | Organization | Yes | No — status field |
| RFQItem | RFQ | Yes | No |
| RFQDocument | RFQ | Yes | No |
| Quote | Organization | Yes | No — status field |
| QuoteItem | Quote | Yes | No |
| QuoteDocument | Quote | Yes | No |
| Order | Organization | Yes | No — status field |
| OrderItem | Order | Yes | No |
| OrderEvent | Order | Yes | Never delete |
| ComplianceDocument | Organization | Yes | No — status field |
| CRMActivity | Organization | Yes | No — soft delete |
| Notification | User | Yes | No |
| AuditLog | System | Both | Never delete |

### 10.2 Sensitive Data Fields

The following fields must never appear in customer-facing API responses, never in logs, and never in AI training inputs:

| Field | Model | Reason |
|---|---|---|
| `cost_price` | Product | IDS internal cost |
| `supplier_id`, `supplier_sku` | Product | Supplier identity |
| `total_cost`, `gross_margin` | Quote | IDS margin data |
| `unit_cost`, `line_margin` | QuoteItem | IDS margin data |
| `internal_notes` | Quote, RFQ, Order | IDS private commentary |
| `hashed_password` | User | Auth credential |
| `mfa_secret` | User | Auth credential |
| `refresh_token_hash` | UserSession | Auth credential |

### 10.3 Data Retention

| Data Type | Retention Policy |
|---|---|
| RFQs, Quotes, Orders | Indefinite — required for commercial audit |
| Compliance Documents | 7 years minimum (regulatory obligation) |
| Audit Logs | 5 years minimum |
| User Sessions | Purge expired sessions after 90 days |
| Notifications | Purge read notifications after 90 days |
| Application Logs | 90 days rolling |

### 10.4 Data Portability

- Customer organizations can request a full export of their data (GDPR right to portability)
- Export format: CSV for structured data, zip archive for documents
- IDS_ADMIN can trigger customer data exports
- Export is processed asynchronously as a background job

---

## 11. AI Requirements

AI features are **not required for MVP core workflows**. The platform is designed from day one to support AI capabilities as they are introduced, but AI is explicitly **human-in-the-loop** at every commercial and safety decision point.

### 11.1 AI Principles

| Principle | Rule |
|---|---|
| Human review required | AI may draft, extract, summarize, and recommend. AI cannot finalize quotes, approve commercial terms, or make safety-critical compliance decisions without explicit human confirmation. |
| No cross-tenant data | Customer data from one organization must never appear in AI context for another organization. |
| No internal cost exposure | AI prompts and context must never include cost_price, margin, or supplier data when the output will be seen by customer users. |
| Auditability | All AI interactions that affect business records must be stored with: input context, output, confidence score, and whether a human accepted or rejected the AI output. |
| Provider abstraction | No direct hardcoded calls to OpenAI or any specific vendor inside business logic. All AI calls go through the AI service abstraction layer. |
| Graceful degradation | If the AI service is unavailable, platform workflows continue without AI assistance. AI is an enhancement, not a dependency. |

### 11.2 V2 AI Features (Post-MVP)

| Feature | Description | Human Review Required |
|---|---|---|
| **RFQ extraction** | AI parses email or uploaded PDF/image containing a product list and extracts structured RFQ line items with product matches from the catalogue | Yes — sales rep reviews and confirms before submission |
| **Quote copilot** | AI suggests line items, pricing, and delivery terms for a new quote based on the RFQ and historical quote data | Yes — IDS_SALES reviews, edits, and approves before sending |
| **Product recommendation** | AI recommends complementary or replacement products based on what a customer has ordered or requested | Yes — displayed as suggestions, not auto-added |
| **Compliance assistant** | AI answers questions about compliance documents in the customer's library (e.g., "Is our harness CE certified?") using RAG over approved documents | Yes — output includes source documents and disclaimer |
| **Reorder prediction** | AI predicts which products a customer is likely to reorder based on their order history and consumption patterns | Yes — displayed as suggested RFQs, not auto-submitted |
| **Semantic search** | AI-powered product search that understands descriptions (e.g., "gants résistants aux huiles pour mécanicien") beyond keyword matching | No review needed for search results |

### 11.3 RAG Knowledge Base

The AI's knowledge base draws only from approved IDS content:
- Product datasheets and descriptions (IDS catalogue)
- Approved compliance document content (per tenant — isolated by organization)
- IDS product categories and specifications
- Historical anonymized quote patterns (V3, with explicit consent)

The RAG system must enforce:
- Tenant isolation: customer A's compliance documents cannot appear in customer B's AI context
- Content approval: only documents marked as AI-indexable are included
- Citation: AI responses must cite the source document used

---

## 12. Compliance & Security Requirements

### 12.1 Authentication & Session Security

- Passwords: bcrypt with cost factor ≥ 12
- Sessions: httpOnly, Secure (production), SameSite=Lax cookies
- CSRF: synchronized double-submit token pattern on all state-changing requests
- Tokens: JWT HS256 with short-lived access tokens (30 min) and revocable refresh tokens (7 days)
- Brute force: login rate limited to 10 attempts per minute per IP

### 12.2 Authorization

- RBAC enforced at the API layer via dependency injection — not only at the UI layer
- Tenant isolation: every database query for customer data is filtered by `organization_id`
- Tenant isolation is tested in integration tests — not assumed from code review
- Internal cost and margin data protected by a separate `quote:read:internal` permission that customer roles never hold

### 12.3 Data Protection

- All files stored in object storage with private bucket policy — no public access
- File downloads served via pre-signed URLs with short expiry (default: 15 minutes)
- File uploads validated for MIME type, size, and file name sanitization
- Compliance documents linked to organizations and never accessible cross-tenant
- GDPR-aligned data handling: right to access, right to portability, right to deletion (where legally permissible)

### 12.4 Audit Trail

An immutable audit log records:
- All authentication events (login success/failure, logout, token refresh)
- All user management actions (create, deactivate, role change)
- All RFQ status transitions
- All quote status transitions, including approval and acceptance
- All order status transitions
- All compliance document uploads, downloads, and expirations
- All AI output acceptance or rejection decisions

The audit log is append-only. No application code deletes audit log entries.

### 12.5 Operational Security

- All secrets in environment variables or secrets manager — never in code or version control
- Structured logging with automatic redaction of sensitive fields (passwords, tokens, margins)
- `APP_DEBUG=false` in production
- Sentry or equivalent for error monitoring with PII scrubbing enabled
- Dependency scanning in CI/CD pipeline

### 12.6 Tunisian Regulatory Context

- Product tax: TVA at 19% is the standard rate — stored as a configurable rate per quote, not hardcoded
- Compliance documents must be retained for regulatory audit purposes (7 years minimum for safety certifications)
- No personal health data (HIPAA-equivalent) is processed on this platform

---

## 13. Success Metrics

### 13.1 Platform Adoption

| Metric | Target (6 months post-launch) | Target (12 months post-launch) |
|---|---|---|
| Active customer organizations onboarded | 20 | 60 |
| Customer users with ≥ 1 login in last 30 days | 60 | 200 |
| % of IDS commercial transactions through platform | 30% | 70% |
| Customer portal self-service RFQ rate | 40% | 80% |

### 13.2 Quote Turnaround Time

| Metric | Baseline (pre-platform) | Target (MVP) | Target (V2 with AI) |
|---|---|---|---|
| Average RFQ to quote sent (hours) | 48–72 hours | ≤ 24 hours | ≤ 8 hours |
| Average quote sent to customer response (days) | 3–5 days | ≤ 2 days | ≤ 1 day |
| % of quotes sent within 4 hours of RFQ submission | Unknown | 20% | 60% |

### 13.3 Commercial Performance

| Metric | Baseline | Target (12 months) |
|---|---|---|
| Quote conversion rate (accepted / sent) | ~30% (estimated) | ≥ 45% |
| Repeat order rate within 90 days of delivery | Unknown | ≥ 60% |
| Average orders per active customer per quarter | Unknown | Establish baseline, +20% YoY |
| Revenue processed through the platform | 0 | 30% of IDS total revenue |

### 13.4 Compliance & Subscription

| Metric | Target (12 months) |
|---|---|
| Customers using the compliance document module | 25 |
| Compliance subscription contracts signed | 10 |
| Average compliance documents per active customer | ≥ 15 |
| Compliance document expiry lapses (post-platform) | 0 |

### 13.5 Operational Efficiency

| Metric | Baseline | Target |
|---|---|---|
| Time to create and send a quote (IDS_SALES) | 2–3 hours | ≤ 45 minutes |
| Inbound "where is my order" support calls | Unknown | −40% |
| Quote approval cycle (IDS internal) | Manual, 1–2 days | ≤ 2 hours |
| Overdue follow-ups visible to IDS_MANAGER | Not tracked | 100% surfaced in dashboard |

### 13.6 Managed Inventory (V2 Target)

| Metric | Target (18 months) |
|---|---|
| Managed inventory pilot contracts active | 3 |
| Average monthly automated reorder value per contract | TBD after pilot data |

---

## 14. Risks & Assumptions

### 14.1 Risks

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| **Customer adoption resistance** — procurement teams resistant to using a portal vs. calling | Medium | High | IDS sales reps actively onboard customers; portal saves customer time once habituated |
| **Data quality at launch** — IDS product catalogue is incomplete or inconsistently formatted | High | Medium | CSV import tool; IDS_ENGINEER leads catalogue cleanup before onboarding customers |
| **Quote approval bottleneck** — IDS_MANAGER not available promptly for approvals | Medium | Medium | Configurable approval threshold; low-value quotes auto-approved; manager notification urgency |
| **Email deliverability** — notification emails land in spam for industrial company mail servers | Medium | Medium | Use reputable transactional email provider; SPF/DKIM/DMARC configured |
| **File upload abuse** — customers upload malicious files | Low | High | MIME type validation, size limits, filename sanitization, S3 private bucket |
| **Tenant isolation failure** — bug causes cross-customer data visibility | Low | Critical | Integration tests for tenant isolation; pen testing before launch |
| **AI output misuse** — sales rep sends AI-drafted quote without reviewing | Medium | Medium | UI explicitly flags AI drafts; approval workflow enforced regardless of AI involvement |
| **Loss of institutional knowledge** — platform replaces phone calls, but tribal product knowledge is not captured | Medium | Medium | Product engineer reviews catalogue entries; structured RFQ captures customer intent |

### 14.2 Assumptions

| Assumption | Consequence if Wrong |
|---|---|
| IDS customers have internet access and email at procurement desk | Adoption falls; must provide phone-based submission alternative |
| French is the correct primary language for all customer users | UI must support bilingual (French/Arabic) content earlier than planned |
| IDS has authority to onboard and train customer users | Delays in portal adoption |
| IDS product catalogue data exists and can be imported | Catalogue module launch delayed |
| TVA rate of 19% is the applicable standard rate | Tax calculation module requires updates; stored as configurable field |
| Compliance document renewal is a genuine pain point worth paying for | Compliance subscription revenue model may need repositioning |
| IDS internal team will use the CRM activity module | CRM adoption requires active manager reinforcement; tools alone don't drive behavior |
| Email notifications are a sufficient alerting channel for MVP | May need SMS integration (Twilio or similar) if email is unreliable |

---

## 15. Release Phases

### Phase 0 — Foundation (Milestone 1) ✅ COMPLETE
**Duration:** 2 weeks  
**Deliverables:** Repository structure, database schema, auth system, RBAC, backend API foundation, frontend foundation, documentation.  
**Status:** Complete as of 2026-07-28.

---

### Phase 1 — MVP Core: Organizations, Catalogue, RFQ, Quote (Milestones 2–4)
**Target Duration:** 8–10 weeks  
**User Value:** IDS can onboard first customer organizations; customers can submit RFQs; IDS can send quotes; customers can accept quotes.

**Milestone 2 — Organizations, Users, Products (3 weeks)**
- Organizations & Sites CRUD API + frontend
- User management (invite, deactivate, role assignment)
- Product catalogue API + admin UI
- Product documents upload and download
- IDS portal layout + navigation
- Customer portal layout + navigation
- Auth pages (login, password change)
- Tenant isolation integration tests

**Milestone 3 — RFQ + Quote Workflow (3 weeks)**
- RFQ creation, submission, lifecycle management — customer portal
- RFQ review, assignment, internal notes — IDS portal
- Quote creation, line items, internal cost fields — IDS portal
- Quote approval workflow — IDS_MANAGER approval flow
- Quote sending and customer acceptance — customer portal
- Customer acceptance audit trail
- Notifications for key RFQ/quote events

**Milestone 4 — Orders + Compliance + CRM (2–3 weeks)**
- Order creation from accepted quote
- Order status management — IDS_WAREHOUSE portal
- Order event log + customer tracking view
- Compliance document upload, library, filtering — IDS_ENGINEER
- Compliance document portal — CUSTOMER_HSE view
- Expiry tracking and email alerts
- Basic CRM activity logging

---

### Phase 2 — Internal Launch & Customer Onboarding (Milestone 5)
**Target Duration:** 3–4 weeks  
**User Value:** Real customers are onboarded; real transactions flow through the platform; IDS team is trained.

**Milestone 5 — Background Jobs, Email, Dashboards, Hardening**
- Celery worker infrastructure
- Email notification templates (all key events)
- IDS internal dashboard
- Customer portal dashboard
- Performance testing + query optimization
- Security review (tenant isolation pen testing)
- First customer onboarding (5–10 pilot customers)

---

### Phase 3 — V2: AI + Advanced Features (Milestones 6–8)
**Target Duration:** 12–16 weeks (parallel to Phase 2 customer feedback)  
**User Value:** AI dramatically reduces quote preparation time; managed inventory pilots launch; compliance subscriptions formalized.

**Milestone 6 — AI Infrastructure + RFQ Extraction**
- AI service abstraction layer implementation
- RAG pipeline over approved product documents
- AI RFQ extraction from email/PDF (with human review step)
- AI interaction audit log
- AI confidence scoring

**Milestone 7 — AI Quote Copilot + Product Recommendations**
- AI quote draft suggestion (IDS_SALES reviews and edits)
- AI product recommendation in catalogue search
- Reorder prediction alerts
- Compliance assistant (RAG over customer compliance library)

**Milestone 8 — Managed Inventory V2**
- Managed inventory contract setup
- Minimum stock threshold configuration per product
- Automatic RFQ generation when stock falls below threshold (with customer approval gate)
- Managed inventory dashboard for customer and IDS
- MFA enforcement for IDS internal users
- Invoice generation
- ERP export (CSV/JSON)

---

### Phase 4 — V3: Scale & Expand (Milestones 9+)
**Target Duration:** TBD based on Phase 3 outcomes

- Arabic language interface
- Supplier portal
- Public product catalogue (authenticated-only public pages, not anonymous checkout)
- Mobile-optimized PWA or native app assessment
- Real-time carrier tracking API integration
- Marketplace extension (third-party products listed alongside IDS stock)
- Multi-country expansion (Algeria, Morocco, Libya)

---

*End of IDS SupplyOS Product Requirements Document v1.0*
