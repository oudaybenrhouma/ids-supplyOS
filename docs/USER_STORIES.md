# IDS SupplyOS — User Personas, User Stories & Acceptance Criteria

> **Version:** 1.0  
> **Status:** Active — aligned with PRD v1.0  
> **Created:** 2026-07-28  
> **Last Updated:** 2026-07-28  
> **Owner:** IDS Product & Engineering  

---

## Priority Labels

| Label | Meaning |
|---|---|
| **MVP** | Required for first production release — core commercial workflow |
| **V1** | Required before broad customer onboarding — enhances MVP baseline |
| **V2** | Post-launch: AI, advanced features, managed inventory |
| **Future** | Long-term roadmap — depends on V2 data and business validation |

---

## Table of Contents

1. [Persona Profiles](#1-persona-profiles)
2. [Module 1 — Authentication & Account Access](#2-module-1--authentication--account-access)
3. [Module 2 — Customer Account & Site Management](#3-module-2--customer-account--site-management)
4. [Module 3 — Product Catalogue](#4-module-3--product-catalogue)
5. [Module 4 — RFQ Submission](#5-module-4--rfq-submission)
6. [Module 5 — Quote Review & Acceptance](#6-module-5--quote-review--acceptance)
7. [Module 6 — Order Tracking](#7-module-6--order-tracking)
8. [Module 7 — Product Document & Certificate Access](#8-module-7--product-document--certificate-access)
9. [Module 8 — Compliance Tracking](#9-module-8--compliance-tracking)
10. [Module 9 — Managed Inventory](#10-module-9--managed-inventory)
11. [Module 10 — Internal CRM](#11-module-10--internal-crm)
12. [Module 11 — Admin Dashboards](#12-module-11--admin-dashboards)
13. [Module 12 — AI-Assisted Workflows](#13-module-12--ai-assisted-workflows)
14. [Story Summary Index](#14-story-summary-index)

---

## 1. Persona Profiles

The following personas represent the primary user archetypes for IDS SupplyOS. Each persona maps to one or more platform roles. Stories are written from these personas' perspectives.

---

### Persona P-01 — Karim · Procurement Manager

| Attribute | Detail |
|---|---|
| **Name** | Karim Mansouri |
| **Company type** | Medium-sized food processing plant, ~450 employees, ISO 22000 certified, Tunis region |
| **Platform role(s)** | `CUSTOMER_BUYER`, `CUSTOMER_ADMIN` |
| **Education / Background** | Licence en gestion, 8 years in industrial procurement |
| **Tech comfort** | Moderate — uses Excel daily, familiar with web portals, does not code |
| **Language** | French (primary), some Arabic |
| **Device** | Desktop at desk; mobile for quick status checks |
| **Key motivations** | Reduce time chasing suppliers; have a single record of all orders and quotes; never miss a delivery date |
| **Key frustrations** | Sending RFQ emails that disappear; calling IDS to ask "where is my quote"; starting repeat orders from scratch every month |
| **What success looks like** | All MRO RFQs submitted digitally; quote responses arrive within 24 hours; past orders reorderable in one action |
| **Quote** | *"Je passe plus de temps à relancer les fournisseurs qu'à faire mon travail. J'ai besoin de voir en temps réel où en est ma demande."* |

---

### Persona P-02 — Riadh · Maintenance Engineer

| Attribute | Detail |
|---|---|
| **Name** | Riadh Trabelsi |
| **Company type** | Textile manufacturing facility, ~600 employees, Monastir |
| **Platform role(s)** | `CUSTOMER_MAINTENANCE` |
| **Education / Background** | Technicien supérieur en maintenance industrielle |
| **Tech comfort** | Low-to-moderate — comfortable with email and forms, not spreadsheets |
| **Language** | French and Arabic |
| **Device** | Mobile phone on the factory floor; desktop occasionally in the office |
| **Key motivations** | Get spare parts and consumables fast when machines break down; stop relying on the phone to reach IDS |
| **Key frustrations** | Doesn't always know the exact part number; production stops cost money every minute; has no visibility on whether his request is being processed |
| **What success looks like** | Submit an RFQ from his phone with a description and photo; receive a quote within hours; know the part is on its way |
| **Quote** | *"Quand une machine tombe en panne, j'ai pas le temps d'envoyer un email et d'attendre 3 jours. Il me faut une réponse rapide."* |

---

### Persona P-03 — Sana · HSE / Compliance Officer

| Attribute | Detail |
|---|---|
| **Name** | Sana Belhaj |
| **Company type** | Petrochemical processing facility, ~1,200 employees, Sfax |
| **Platform role(s)** | `CUSTOMER_HSE` |
| **Education / Background** | Ingénieure HSE, 6 years in industrial safety |
| **Tech comfort** | High — uses compliance management tools, familiar with document portals |
| **Language** | French (primary), English for technical standards |
| **Device** | Desktop — needs to print and review documents in detail |
| **Key motivations** | Zero compliance lapses; audit-ready document trail at all times; expiry alerts before problems occur |
| **Key frustrations** | Certificates scattered across email and shared drives; no automatic expiry alerts; has to chase IDS for updated certificates after each order |
| **What success looks like** | One dashboard showing all compliance documents with expiry dates; alerts 30–60 days in advance; audit package downloadable in minutes |
| **Quote** | *"L'an dernier on a raté un audit à cause d'un certificat expiré. Personne n'avait remarqué. Je ne veux plus jamais revivre ça."* |

---

### Persona P-04 — Mehdi · Factory General Manager / Commercial Approver

| Attribute | Detail |
|---|---|
| **Name** | Mehdi Chahed |
| **Company type** | Construction materials manufacturer, ~800 employees, Sousse |
| **Platform role(s)** | `CUSTOMER_APPROVER` |
| **Education / Background** | Ingénieur, MBA, 15 years in industrial management |
| **Tech comfort** | Moderate — uses mobile for email and approvals; expects simplicity |
| **Language** | French (primary) |
| **Device** | Mobile phone — approves on the go |
| **Key motivations** | Quick, clear view of quotes needing his approval; trust that what he approves is complete and accurate |
| **Key frustrations** | Called by procurement to approve a quote he hasn't seen yet; complex PDF attachments that require downloading and opening separately |
| **What success looks like** | Receive a notification when a quote needs approval; view line items and total in the portal; accept or reject in two taps |
| **Quote** | *"Mon rôle c'est d'approuver les achats importants. Je veux voir clairement ce que j'achète, le montant total, et donner mon accord en 30 secondes."* |

---

### Persona P-05 — Mohamed · IDS Sales Representative

| Attribute | Detail |
|---|---|
| **Name** | Mohamed Ayari |
| **Company type** | IDS (internal) — Tunis region |
| **Platform role(s)** | `IDS_SALES` |
| **Education / Background** | BTS commercial, 5 years in industrial distribution sales |
| **Tech comfort** | Moderate — currently uses Excel, email, and WhatsApp for everything |
| **Language** | French and Arabic |
| **Device** | Laptop at the office; mobile for field visits |
| **Key motivations** | Process more quotes faster; know immediately when a client accepts; reduce time on admin |
| **Key frustrations** | Creating quotes in Excel takes hours; no record of which quotes were accepted or rejected; has to check with the warehouse manually for each order |
| **What success looks like** | Quote builder that auto-populates product details from the catalogue; instant notification when a client accepts; CRM log accessible from anywhere |
| **Quote** | *"Je gère 35 clients. Chaque devis me prend 2h dans Excel. Si je pouvais faire ça en 30 minutes avec tous les prix déjà là, je pourrais doubler mon volume."* |

---

### Persona P-06 — Yasmine · IDS Application / Technical Engineer

| Attribute | Detail |
|---|---|
| **Name** | Yasmine Khelifi |
| **Company type** | IDS (internal) — Technical support and catalogue |
| **Platform role(s)** | `IDS_ENGINEER` |
| **Education / Background** | Ingénieure en génie industriel |
| **Tech comfort** | High — manages technical data, specifications, compliance documents |
| **Language** | French, English (for technical documentation) |
| **Device** | Desktop — works with large files and detailed data |
| **Key motivations** | Maintain an accurate, complete product catalogue; ensure compliance documents are always current for customers |
| **Key frustrations** | Product data inconsistency; no centralised place for compliance documents — currently saved in email and local folders |
| **What success looks like** | Upload datasheets and certificates once; they are immediately accessible to all relevant customers and IDS team members |
| **Quote** | *"Les fiches techniques, les certificats CE, les SDS — c'est moi qui les gère. Mais aujourd'hui ça part dans des emails et les clients les perdent. J'ai besoin d'un endroit centralisé."* |

---

### Persona P-07 — Amine · IDS Warehouse & Logistics Operator

| Attribute | Detail |
|---|---|
| **Name** | Amine Baccar |
| **Company type** | IDS (internal) — Warehouse and logistics |
| **Platform role(s)** | `IDS_WAREHOUSE` |
| **Education / Background** | BTS logistique, 4 years in warehouse operations |
| **Tech comfort** | Low-to-moderate — uses barcodes and paper manifests today |
| **Language** | French and Arabic |
| **Device** | Desktop terminal in warehouse; mobile for quick lookups |
| **Key motivations** | Know which orders to prepare and when; update order status without needing to call or email sales |
| **Key frustrations** | Gets orders by paper or email; can't update status efficiently; customers call IDS sales asking about shipments that Amine knows about but can't communicate |
| **What success looks like** | See his order queue in the system; update status to "shipped" and add tracking number in two clicks; customer automatically notified |
| **Quote** | *"Quand je prépare une commande et elle part, je veux pouvoir noter le numéro de suivi directement. Comme ça le client est prévenu et Mohamed n'a pas à m'appeler pour demander."* |

---

### Persona P-08 — Leila · IDS Operations Manager / Admin

| Attribute | Detail |
|---|---|
| **Name** | Leila Ferchichi |
| **Company type** | IDS (internal) — Operations and sales management |
| **Platform role(s)** | `IDS_MANAGER`, `IDS_ADMIN` |
| **Education / Background** | Master en management, 10 years at IDS |
| **Tech comfort** | High — comfortable with dashboards and data |
| **Language** | French (primary) |
| **Device** | Desktop — uses dashboards and reports; also mobile for approvals |
| **Key motivations** | Full pipeline visibility without manual reporting; approve high-value quotes quickly; spot performance issues early |
| **Key frustrations** | No consolidated view of activity across the team; finds out about problems too late; no reliable data on quote conversion rates |
| **What success looks like** | Real-time dashboard of open RFQs, quotes pending approval, orders in transit; ability to approve quotes from mobile; weekly pipeline summary |
| **Quote** | *"Je suis la seule à voir toute l'image, mais je n'ai pas les bons outils. Je reçois des mises à jour uniquement quand quelqu'un m'appelle. Ça doit changer."* |

---

## 2. Module 1 — Authentication & Account Access

---

### US-AUTH-01 · Login with email and password
**Priority:** MVP  
**Actor:** Any user (all roles)  
**Persona:** All personas

> **As** a platform user,  
> **I want** to log in securely with my professional email address and password,  
> **so that** I can access the platform features for my role without sharing credentials with colleagues.

**Acceptance Criteria:**
- [ ] Login form accepts email and password fields
- [ ] Password field is masked by default; show/hide toggle is available
- [ ] Successful login redirects the user to their role-appropriate dashboard
- [ ] On failure, an error message is shown: *"Identifiants incorrects. Veuillez réessayer."* — no indication of which field is wrong (security)
- [ ] After 5 consecutive failures, a rate-limit message is shown and the attempt is delayed
- [ ] Login event (success and failure) is recorded in the audit log with timestamp and IP address
- [ ] Session is established via httpOnly cookie; access token expires in 30 minutes
- [ ] Refresh token silently refreshes the session without requiring re-login for 7 days of activity
- [ ] A deactivated user receives: *"Votre compte a été désactivé. Contactez votre administrateur."*

---

### US-AUTH-02 · Log out and end session
**Priority:** MVP  
**Actor:** Any authenticated user  
**Persona:** All personas

> **As** an authenticated user,  
> **I want** to log out of the platform explicitly,  
> **so that** my session is closed and my data is not accessible if someone uses my device.

**Acceptance Criteria:**
- [ ] A "Déconnexion" action is accessible from the user menu in the navigation bar
- [ ] Clicking logout calls the logout API endpoint, which revokes the current refresh token server-side
- [ ] All auth cookies (`ids_access`, `ids_refresh`, `ids_csrf`) are cleared on logout
- [ ] User is redirected to the login page immediately after logout
- [ ] After logout, navigating back does not restore the session (cookies are gone, tokens are revoked)
- [ ] Logout event is recorded in the audit log

---

### US-AUTH-03 · Change my own password
**Priority:** MVP  
**Actor:** Any authenticated user  
**Persona:** All personas

> **As** an authenticated user,  
> **I want** to change my account password,  
> **so that** I can maintain account security and comply with my company's password policy.

**Acceptance Criteria:**
- [ ] "Modifier le mot de passe" option is available in the user profile or account settings page
- [ ] Form requires: current password, new password, confirm new password
- [ ] Current password is verified before the change is accepted
- [ ] New password must be ≥ 8 characters, contain at least one uppercase letter and one digit
- [ ] If the new passwords do not match, a clear validation error is shown before submission
- [ ] On success, a confirmation message is displayed: *"Mot de passe modifié avec succès."*
- [ ] After password change, all other active sessions (refresh tokens) are revoked
- [ ] Password change event is recorded in the audit log

---

### US-AUTH-04 · View and edit my profile
**Priority:** MVP  
**Actor:** Any authenticated user  
**Persona:** All personas

> **As** an authenticated user,  
> **I want** to view and update my profile details,  
> **so that** my name, job title, and contact information are accurate in the system.

**Acceptance Criteria:**
- [ ] A "Mon profil" page shows: first name, last name, email (read-only), job title, phone, preferred language, organization name (read-only), role (read-only)
- [ ] User can edit: first name, last name, job title, phone, preferred language
- [ ] Email and role cannot be changed by the user themselves
- [ ] Save triggers a PATCH request; success shows a toast confirmation
- [ ] If the request fails, an error message is shown without losing unsaved data

---

### US-AUTH-05 · IDS admin creates a new user account
**Priority:** MVP  
**Actor:** `IDS_ADMIN`  
**Persona:** Leila (P-08)

> **As** an IDS administrator,  
> **I want** to create user accounts for IDS staff and customer contacts,  
> **so that** they can access the platform with the correct role and organization.

**Acceptance Criteria:**
- [ ] `IDS_ADMIN` can access a "Créer un utilisateur" form from the user management section
- [ ] Form fields: first name, last name, email, role (dropdown of all valid roles), organization (searchable dropdown), job title (optional), phone (optional), site assignment (optional, for customer roles)
- [ ] Only `IDS_ADMIN` can assign IDS-internal roles (`IDS_SALES`, `IDS_ENGINEER`, etc.)
- [ ] If email already exists, an error is returned: *"Un compte avec cet email existe déjà."*
- [ ] On success, the new user account is created in `is_active = true` state
- [ ] An invitation email is sent to the new user with a secure link to set their password (V1 — temporary password used in MVP)
- [ ] User creation is recorded in the audit log with the creating admin's ID
- [ ] Non-admin users cannot access this form (API returns 403 if attempted)

---

### US-AUTH-06 · IDS admin deactivates a user account
**Priority:** MVP  
**Actor:** `IDS_ADMIN`  
**Persona:** Leila (P-08)

> **As** an IDS administrator,  
> **I want** to deactivate a user account when a staff member or customer contact leaves,  
> **so that** they can no longer access the platform without deleting their historical data.

**Acceptance Criteria:**
- [ ] User detail page has a "Désactiver le compte" action, visible only to `IDS_ADMIN`
- [ ] A confirmation modal is shown before the action is executed
- [ ] After deactivation: `is_active = false`, all active sessions are revoked immediately
- [ ] The deactivated user's historical records (RFQs, quotes, orders) remain intact and visible
- [ ] A deactivated user attempting to log in sees: *"Votre compte a été désactivé."*
- [ ] Deactivation is recorded in the audit log
- [ ] `IDS_ADMIN` can reactivate a deactivated account using a "Réactiver" action

---

### US-AUTH-07 · Customer admin manages their own organization's users
**Priority:** V1  
**Actor:** `CUSTOMER_ADMIN`  
**Persona:** Karim (P-01)

> **As** a customer administrator,  
> **I want** to view and manage the user accounts in my company's portal,  
> **so that** I can onboard new colleagues and remove access for staff who have left.

**Acceptance Criteria:**
- [ ] `CUSTOMER_ADMIN` can view a list of all users belonging to their own organization
- [ ] List shows: name, email, role, site assignment (if any), active/inactive status
- [ ] `CUSTOMER_ADMIN` can deactivate a user within their own organization (not IDS users)
- [ ] `CUSTOMER_ADMIN` can change the role of users within allowed customer roles only (`CUSTOMER_BUYER`, `CUSTOMER_APPROVER`, `CUSTOMER_HSE`, `CUSTOMER_MAINTENANCE`)
- [ ] `CUSTOMER_ADMIN` cannot see or modify users from other organizations
- [ ] All user management actions are recorded in the audit log

---

## 3. Module 2 — Customer Account & Site Management

---

### US-ORG-01 · IDS creates a new customer organization
**Priority:** MVP  
**Actor:** `IDS_ADMIN`, `IDS_MANAGER`  
**Persona:** Leila (P-08)

> **As** an IDS manager,  
> **I want** to create a new customer organization record on the platform,  
> **so that** that customer's users, RFQs, quotes, and compliance documents are properly scoped and isolated.

**Acceptance Criteria:**
- [ ] "Créer une organisation" form accessible from the customer management section (IDS portal only)
- [ ] Required fields: organization name, country (default: TN)
- [ ] Optional fields: tax ID (MF), industry, city, address, website, phone, assigned IDS sales rep, notes
- [ ] A unique URL-friendly slug is auto-generated from the organization name (editable)
- [ ] Duplicate detection: if a slug or tax ID already exists, a clear error is shown
- [ ] On creation, the organization is `is_active = true`
- [ ] The creating user's ID is stored in the audit log
- [ ] Customer users accessing any other organization's data receive a 403 response

---

### US-ORG-02 · IDS adds a factory site to a customer organization
**Priority:** MVP  
**Actor:** `IDS_ADMIN`, `IDS_MANAGER`, `IDS_SALES`  
**Persona:** Mohamed (P-05)

> **As** an IDS sales representative,  
> **I want** to add a specific factory or site to a customer organization record,  
> **so that** RFQs, orders, and compliance documents can be linked to the correct physical location.

**Acceptance Criteria:**
- [ ] "Ajouter un site" action is available on the customer organization detail page
- [ ] Required fields: site name; optional: site code, address, city, postal code, site contact name/email/phone, notes
- [ ] A customer organization can have multiple sites (no maximum enforced in MVP)
- [ ] Sites are listed on the organization detail page with name, address, and status
- [ ] Sites can be deactivated without deleting records linked to them
- [ ] Customer users see only sites belonging to their own organization

---

### US-ORG-03 · Customer admin views their organization profile
**Priority:** MVP  
**Actor:** `CUSTOMER_ADMIN`, `CUSTOMER_BUYER`  
**Persona:** Karim (P-01)

> **As** a customer portal user,  
> **I want** to view my company's profile including sites and assigned IDS contact,  
> **so that** I know who to contact and can confirm our delivery addresses.

**Acceptance Criteria:**
- [ ] "Mon organisation" page shows: company name, tax ID, address, industry, phone, website, assigned IDS sales rep name and email
- [ ] Page lists all active factory sites for the organization
- [ ] Customer users cannot edit the organization profile (IDS manages this)
- [ ] Assigned IDS sales rep email is shown as a clickable `mailto:` link
- [ ] Users from a different organization cannot access this page (API enforces `organization_id` scope)

---

### US-ORG-04 · IDS assigns a sales representative to a customer account
**Priority:** MVP  
**Actor:** `IDS_ADMIN`, `IDS_MANAGER`  
**Persona:** Leila (P-08)

> **As** an IDS manager,  
> **I want** to assign a primary sales representative to each customer organization,  
> **so that** RFQ assignments, notifications, and CRM activities route correctly.

**Acceptance Criteria:**
- [ ] Organization edit form includes an "IDS Sales Rep" field (searchable dropdown of active `IDS_SALES` and `IDS_MANAGER` users)
- [ ] Only one primary sales rep is assigned per organization
- [ ] When a new RFQ is submitted without an assignee, it is notified to the organization's assigned sales rep
- [ ] Compliance document expiry alerts copy the organization's assigned sales rep
- [ ] Reassigning to a different sales rep is logged in the audit log

---

## 4. Module 3 — Product Catalogue

---

### US-CAT-01 · Customer browses and searches the product catalogue
**Priority:** MVP  
**Actor:** `CUSTOMER_BUYER`, `CUSTOMER_MAINTENANCE`, `CUSTOMER_HSE`, `CUSTOMER_ADMIN`  
**Persona:** Karim (P-01), Riadh (P-02)

> **As** a customer portal user,  
> **I want** to search and browse IDS's product catalogue,  
> **so that** I can find the products I need, reference them in my RFQ, and access technical information.

**Acceptance Criteria:**
- [ ] Catalogue page is accessible to all authenticated customer users
- [ ] Products with visibility `internal_only`, `inactive`, or `discontinued` are **never** returned to customer-facing API calls (enforced at API layer, not only UI)
- [ ] Customer sees only products with visibility `public` or `customer_visible`
- [ ] Search bar performs full-text search on: product name, SKU, brand, short description
- [ ] Filters available: category (hierarchical), brand, availability (in-stock indication where known)
- [ ] Each product card shows: name, SKU, brand, category, primary image, short description, unit of measure
- [ ] If `is_quote_based = true` and no list price is set, the card shows *"Sur devis"* instead of a price
- [ ] Clicking a product opens a detail page with full description, specifications, and documents tab
- [ ] Search returns results within 500ms for typical queries
- [ ] Paginated results: 25 per page by default

---

### US-CAT-02 · IDS engineer creates a new product
**Priority:** MVP  
**Actor:** `IDS_ENGINEER`, `IDS_ADMIN`  
**Persona:** Yasmine (P-06)

> **As** an IDS technical engineer,  
> **I want** to create new product entries in the catalogue,  
> **so that** sales reps can reference them in quotes and customers can find them when browsing.

**Acceptance Criteria:**
- [ ] "Nouveau produit" form accessible from IDS internal catalogue management
- [ ] Required fields: product name, SKU (must be unique), unit of measure, status (`draft` by default), visibility (`internal_only` by default)
- [ ] Optional fields: short description, full description, brand, manufacturer part number, category, list price, cost price, tags, primary image, weight
- [ ] SKU uniqueness validated on submit — error shown if duplicate
- [ ] Cost price field is visible only to IDS internal users; stored in database; never returned in customer-facing API responses
- [ ] A product created with status `draft` is not visible to any users until set to `active`
- [ ] A product with visibility `internal_only` is visible to IDS users but not customers, regardless of status
- [ ] Product creation is logged in the audit log with the creator's ID

---

### US-CAT-03 · IDS engineer edits and publishes a product
**Priority:** MVP  
**Actor:** `IDS_ENGINEER`, `IDS_ADMIN`  
**Persona:** Yasmine (P-06)

> **As** an IDS technical engineer,  
> **I want** to update product details and publish the product to customers,  
> **so that** the catalogue remains accurate and customers see the most current information.

**Acceptance Criteria:**
- [ ] All fields on the product are editable by `IDS_ENGINEER` and `IDS_ADMIN`
- [ ] Status can be changed: `draft → active → archived`
- [ ] Visibility can be changed: `internal_only → customer_visible → public` (and back)
- [ ] Changing visibility to `customer_visible` or `public` on an `inactive` product is blocked with an error
- [ ] Archived products are hidden from all new searches but remain accessible on historical quotes and orders
- [ ] All edits are logged in the audit log with the editor's ID and timestamp

---

### US-CAT-04 · IDS engineer uploads products in bulk via CSV
**Priority:** V1  
**Actor:** `IDS_ENGINEER`, `IDS_ADMIN`  
**Persona:** Yasmine (P-06)

> **As** an IDS technical engineer,  
> **I want** to upload a CSV file of new products,  
> **so that** I can migrate our existing product catalogue into the platform without entering each product manually.

**Acceptance Criteria:**
- [ ] A "Importer CSV" action is available on the product list page for `IDS_ENGINEER` and `IDS_ADMIN`
- [ ] Downloadable CSV template is provided showing all supported column headers
- [ ] Upload validates each row: required fields present, SKU uniqueness, valid category slug, valid visibility and status values
- [ ] Validation errors are returned as a downloadable error report with row numbers and messages — the import is not partially applied if validation fails
- [ ] A successful import creates products in `draft` / `internal_only` state by default; products must be explicitly published
- [ ] Import is processed asynchronously; user receives an in-app notification when complete
- [ ] Maximum file size: 10 MB; maximum rows per import: 2,000

---

### US-CAT-05 · IDS engineer attaches a document to a product
**Priority:** MVP  
**Actor:** `IDS_ENGINEER`, `IDS_ADMIN`  
**Persona:** Yasmine (P-06)

> **As** an IDS technical engineer,  
> **I want** to attach datasheets, safety data sheets, and certificates to product records,  
> **so that** customers and IDS staff can access accurate technical documentation without emailing files back and forth.

*(See also Module 7 — Product Document Access)*

**Acceptance Criteria:**
- [ ] A "Documents" tab on the product detail page lists all attached documents
- [ ] `IDS_ENGINEER` and `IDS_ADMIN` can upload files to a product
- [ ] Supported document types: `datasheet`, `safety_data_sheet`, `manual`, `certificate`, `test_report`, `declaration_of_conformity`, `calibration_certificate`, `other`
- [ ] Each document has: title, document type, language, optional version, visibility (public or customer-authenticated)
- [ ] Accepted file formats: PDF, JPG, PNG, DOCX, XLSX; maximum 25 MB per file
- [ ] File is stored in object storage (MinIO/S3); a pre-signed URL with 15-minute expiry is used for downloads
- [ ] Documents marked `is_public = false` are not accessible without authentication
- [ ] Upload is logged in the audit log

---

## 5. Module 4 — RFQ Submission

---

### US-RFQ-01 · Customer creates and submits an RFQ
**Priority:** MVP  
**Actor:** `CUSTOMER_BUYER`, `CUSTOMER_MAINTENANCE`, `CUSTOMER_ADMIN`  
**Persona:** Karim (P-01), Riadh (P-02)

> **As** a customer buyer,  
> **I want** to submit a structured request for quotation to IDS,  
> **so that** IDS has all the information they need to respond quickly without additional back-and-forth.

**Acceptance Criteria:**
- [ ] "Nouvelle demande de devis" button is prominent on the customer dashboard and RFQ list page
- [ ] RFQ form requires: subject line, at least one line item
- [ ] Optional RFQ fields: description/context, required delivery date, delivery address (pre-filled from organization address if set), special requirements
- [ ] Each line item requires: product description (free text); optional: link to a catalogue product, manufacturer part number, quantity (default 1), unit of measure (default: pcs), target price
- [ ] Minimum 1 line item; up to 50 line items per RFQ (V1: no hard limit)
- [ ] Customer can save as `draft` at any point and return later to complete
- [ ] On "Soumettre", status changes from `draft` to `submitted`; the action is confirmed with a modal: *"Confirmer la soumission de votre demande ?"*
- [ ] After submission, the customer is shown the RFQ reference number (e.g., `RFQ-2026-001847`)
- [ ] An in-app and email notification is sent to the IDS sales rep assigned to this customer
- [ ] A submitted RFQ cannot be edited (the edit form is read-only; a cancel option is shown)
- [ ] RFQ reference numbers are auto-generated, unique, and sequential within the year

---

### US-RFQ-02 · Customer attaches supporting documents to an RFQ
**Priority:** MVP  
**Actor:** `CUSTOMER_BUYER`, `CUSTOMER_MAINTENANCE`, `CUSTOMER_ADMIN`  
**Persona:** Riadh (P-02)

> **As** a maintenance engineer,  
> **I want** to attach a photo or technical drawing to my RFQ,  
> **so that** IDS can identify the exact part I need even if I don't have the catalogue reference number.

**Acceptance Criteria:**
- [ ] Attachments section is available on the RFQ form (both draft and before submission)
- [ ] Supported formats: PDF, JPG, PNG, WEBP; maximum 25 MB per file; maximum 10 files per RFQ
- [ ] Drag-and-drop and click-to-upload both supported
- [ ] Upload progress indicator is shown for each file
- [ ] Each attachment shows: filename, file size, upload date; delete button before submission
- [ ] After submission, attachments are visible to both the customer and IDS users but cannot be deleted
- [ ] Uploads stored in object storage; served via pre-signed URLs

---

### US-RFQ-03 · Customer monitors the status of their RFQs
**Priority:** MVP  
**Actor:** `CUSTOMER_BUYER`, `CUSTOMER_ADMIN`, `CUSTOMER_APPROVER`  
**Persona:** Karim (P-01)

> **As** a customer buyer,  
> **I want** to see the current status of all my organization's RFQs in one place,  
> **so that** I don't have to call IDS to find out what is happening with my requests.

**Acceptance Criteria:**
- [ ] "Mes demandes" page lists all RFQs belonging to the user's organization, sorted by most recent first
- [ ] Each row shows: reference number, subject, status badge (with color and text label), creation date, number of line items
- [ ] Status labels in French: Brouillon, Soumis, En cours d'examen, Devisé, Converti, Annulé
- [ ] Filter bar: by status, by date range, by search on reference number or subject
- [ ] Clicking an RFQ opens its detail view: header info, all line items, attachments, status history timeline
- [ ] Status history timeline shows each transition with timestamp (without IDS internal notes or reasons unless IDS chose to share)
- [ ] Customer receives an email and in-app notification each time the RFQ status changes

---

### US-RFQ-04 · Customer cancels an RFQ in draft or submitted state
**Priority:** MVP  
**Actor:** `CUSTOMER_BUYER`, `CUSTOMER_ADMIN`  
**Persona:** Karim (P-01)

> **As** a customer buyer,  
> **I want** to cancel an RFQ I submitted in error or that is no longer needed,  
> **so that** IDS doesn't waste time processing it.

**Acceptance Criteria:**
- [ ] "Annuler cette demande" action is available on the RFQ detail page when status is `draft` or `submitted`
- [ ] A confirmation modal is shown with: *"Êtes-vous sûr de vouloir annuler cette demande ? Cette action est irréversible."*
- [ ] On confirmation, status changes to `cancelled`; the RFQ is locked and read-only
- [ ] If the RFQ is in `in_review` state, the customer cannot cancel directly — they see a message: *"Cette demande est en cours de traitement. Contactez votre commercial IDS pour l'annuler."*
- [ ] IDS sales rep receives an in-app notification when a customer cancels an RFQ

---

### US-RFQ-05 · IDS sales rep reviews a submitted RFQ and assigns it
**Priority:** MVP  
**Actor:** `IDS_SALES`, `IDS_MANAGER`  
**Persona:** Mohamed (P-05)

> **As** an IDS sales representative,  
> **I want** to receive, review, and claim or assign submitted RFQs,  
> **so that** every RFQ is owned by a named person and does not fall through the cracks.

**Acceptance Criteria:**
- [ ] IDS internal RFQ list shows all RFQs across all organizations, filterable by: status, organization, assignee, date range
- [ ] Unassigned RFQs are visually highlighted (e.g., "Non assigné" badge) and sorted to the top of the default view
- [ ] "Prendre en charge" button changes the RFQ status to `in_review` and assigns it to the current user
- [ ] Alternatively, `IDS_MANAGER` can assign any RFQ to another IDS user via a "Assigner à" dropdown
- [ ] IDS user assigned receives an in-app notification immediately upon assignment
- [ ] The assignee name is visible on the RFQ detail and on the RFQ list

---

### US-RFQ-06 · IDS sales rep adds internal notes to an RFQ
**Priority:** MVP  
**Actor:** `IDS_SALES`, `IDS_ENGINEER`, `IDS_MANAGER`  
**Persona:** Mohamed (P-05)

> **As** an IDS sales representative,  
> **I want** to add internal notes to an RFQ visible only to IDS staff,  
> **so that** I can document technical considerations, supplier availability, and pricing strategies without the customer seeing them.

**Acceptance Criteria:**
- [ ] An "Notes internes" section is visible on the RFQ detail page only when the logged-in user is IDS internal
- [ ] Notes are stored as a text field; `IDS_SALES`, `IDS_ENGINEER`, `IDS_MANAGER`, and `IDS_ADMIN` can write and edit internal notes
- [ ] Internal notes are **never** included in any customer-facing API response — tested at the API level
- [ ] Notes are displayed with the last-edited timestamp and editor name (for IDS users)
- [ ] The customer sees no "Notes internes" section on their RFQ view

---

### US-RFQ-07 · IDS cancels an RFQ with a reason
**Priority:** MVP  
**Actor:** `IDS_SALES`, `IDS_MANAGER`  
**Persona:** Mohamed (P-05)

> **As** an IDS sales representative,  
> **I want** to cancel an RFQ I cannot fulfil,  
> **so that** the customer is informed and can seek alternatives.

**Acceptance Criteria:**
- [ ] "Annuler la demande" action available on IDS RFQ detail when status is `submitted` or `in_review`
- [ ] A cancellation reason text field is required before confirming
- [ ] On confirmation, status → `cancelled`; the reason is stored (visible to IDS team)
- [ ] Customer receives an email and in-app notification with a message: *"Votre demande [RFQ-ref] a été annulée. Contactez votre commercial pour plus d'informations."*
- [ ] Cancellation reason is NOT shown to the customer (only visible to IDS team), preventing accidental disclosure of supplier or pricing information
- [ ] Cancellation is logged in the audit log

---

## 6. Module 5 — Quote Review & Acceptance

---

### US-QUOT-01 · IDS sales rep creates a quote from an RFQ
**Priority:** MVP  
**Actor:** `IDS_SALES`, `IDS_ENGINEER`  
**Persona:** Mohamed (P-05)

> **As** an IDS sales representative,  
> **I want** to create a structured quote from a customer RFQ,  
> **so that** I can respond professionally, accurately, and quickly without rebuilding a spreadsheet every time.

**Acceptance Criteria:**
- [ ] "Créer un devis" button is available on an RFQ detail page when status is `in_review`
- [ ] Quote is pre-linked to the source RFQ; RFQ line items are offered as a starting template (user can accept, modify, or add lines)
- [ ] Quote form: customer organization (auto-filled from RFQ), linked RFQ reference, currency (default TND), validity period (default 30 days), payment terms, delivery terms, delivery days, notes to customer
- [ ] Line item form: product (searchable from catalogue), product description, quantity, UOM, unit price, discount %, line total (auto-calculated)
- [ ] Internal cost fields (unit cost, line margin): visible and editable **only** by IDS internal users; never returned in customer-facing API responses
- [ ] Subtotal, TVA (19%), and total are calculated automatically as line items are entered
- [ ] Quote is created in `draft` status; does not go to customer until explicitly sent through the approval flow
- [ ] Quote reference number is auto-generated (`QT-2026-004231`)
- [ ] When the quote is created and linked to the RFQ, the RFQ status changes to `quoted`
- [ ] Quote creation is logged in the audit log

---

### US-QUOT-02 · IDS manager approves a quote before it is sent
**Priority:** MVP  
**Actor:** `IDS_MANAGER`, `IDS_ADMIN`  
**Persona:** Leila (P-08)

> **As** an IDS manager,  
> **I want** to review and approve quotes above the approval threshold before they reach the customer,  
> **so that** pricing decisions are commercially sound and no quote goes out unchecked.

**Acceptance Criteria:**
- [ ] When a quote is submitted for approval (`draft → pending_internal_approval`), all `IDS_MANAGER` and `IDS_ADMIN` users receive an in-app and email notification
- [ ] The quote approval queue is surfaced on the IDS manager dashboard
- [ ] Approver sees: customer name, quote reference, total amount, all line items including internal cost and margin fields, notes, validity period
- [ ] Approver can: approve (status → `approved`), return to draft with a comment (status → `draft`), or cancel
- [ ] A quote with status `draft` or `pending_internal_approval` cannot be sent to the customer — the "Envoyer" button is disabled or absent
- [ ] Quotes below the configured approval threshold are automatically marked `approved` on submission (threshold is configurable by `IDS_ADMIN`, default: 0 TND meaning all quotes require approval in MVP)
- [ ] Approval action is logged in the audit log with approver ID and timestamp

---

### US-QUOT-03 · IDS sales rep sends an approved quote to the customer
**Priority:** MVP  
**Actor:** `IDS_SALES`, `IDS_MANAGER`  
**Persona:** Mohamed (P-05)

> **As** an IDS sales representative,  
> **I want** to send an approved quote to the customer directly from the platform,  
> **so that** the customer receives it instantly and I have a confirmed record of when it was sent.

**Acceptance Criteria:**
- [ ] "Envoyer au client" button is available only when quote status is `approved`
- [ ] Clicking "Envoyer" triggers a confirmation modal showing: customer name, quote reference, total, expiry date
- [ ] On confirmation, quote status → `sent`; `sent_at` timestamp is recorded
- [ ] Customer (`CUSTOMER_APPROVER`, `CUSTOMER_ADMIN`) receives an email notification with subject: *"Votre devis [QT-ref] est disponible"*, containing a direct link to the quote in the portal
- [ ] An in-app notification is created for all customer approver/admin users of that organization
- [ ] The quote page in the customer portal shows: all line items, quantities, unit prices, discounts, line totals, subtotal, TVA, total, payment terms, delivery terms, notes to customer — **no** cost price or margin fields
- [ ] Expiry countdown is shown: *"Ce devis est valable jusqu'au [date] — [N] jours restants"*

---

### US-QUOT-04 · Customer approver accepts a quote
**Priority:** MVP  
**Actor:** `CUSTOMER_APPROVER`, `CUSTOMER_ADMIN`  
**Persona:** Mehdi (P-04)

> **As** a commercial approver at my company,  
> **I want** to accept a quote from IDS within the platform,  
> **so that** IDS can begin processing the order immediately and I have a clear acceptance record.

**Acceptance Criteria:**
- [ ] "Accepter ce devis" button is visible on the quote detail page for `CUSTOMER_APPROVER` and `CUSTOMER_ADMIN` when status is `sent`
- [ ] A confirmation modal shows a summary: quote reference, total amount, delivery terms, and the statement: *"En acceptant ce devis, vous confirmez la commande selon les conditions indiquées."*
- [ ] On confirmation, quote status → `accepted`; `accepted_at` timestamp, `accepted_by` user ID, and `acceptance_ip` are recorded (audit trail for commercial commitment)
- [ ] An order is automatically created from the accepted quote
- [ ] IDS sales rep and assigned team receive an in-app and email notification: *"Le devis [QT-ref] a été accepté par [Customer name]."*
- [ ] The customer is redirected to the newly created order page
- [ ] An accepted quote cannot be un-accepted — it is immutable

---

### US-QUOT-05 · Customer rejects a quote with a reason
**Priority:** MVP  
**Actor:** `CUSTOMER_APPROVER`, `CUSTOMER_ADMIN`  
**Persona:** Mehdi (P-04)

> **As** a commercial approver,  
> **I want** to reject a quote and provide a reason,  
> **so that** IDS understands why and can revise or compete more effectively next time.

**Acceptance Criteria:**
- [ ] "Refuser ce devis" button is available next to "Accepter" on the quote detail page when status is `sent`
- [ ] A rejection modal requires a written reason (minimum 10 characters, maximum 1,000 characters)
- [ ] On confirmation, quote status → `rejected`; `rejected_at` and `rejection_reason` are recorded
- [ ] IDS sales rep receives notification: *"Le devis [QT-ref] a été refusé."* with the rejection reason visible
- [ ] Rejection reason is stored and visible to IDS internal users on the quote detail page
- [ ] The rejection reason is NOT shown to other customer users — it is commercial feedback for IDS

---

### US-QUOT-06 · Quote expires automatically after validity period
**Priority:** MVP  
**Actor:** System (automated)  
**Persona:** Mohamed (P-05), Karim (P-01)

> **As** an IDS sales representative,  
> **I want** quotes to automatically expire after the validity period if not accepted,  
> **so that** pricing stays current and I am not bound by outdated commercial terms indefinitely.

**Acceptance Criteria:**
- [ ] A background job runs daily to check for quotes where `expires_at < now()` and `status = sent`
- [ ] Such quotes are automatically transitioned to `expired` status
- [ ] Customer receives an email notification: *"Votre devis [QT-ref] a expiré. Contactez IDS pour une nouvelle offre."*
- [ ] IDS sales rep receives an in-app notification for each expired quote
- [ ] An expired quote cannot be accepted — the "Accepter" button is absent; a message reads: *"Ce devis a expiré le [date]."*
- [ ] Expiry transition is logged in the audit log

---

### US-QUOT-07 · Customer reorders from a previous quote
**Priority:** V1  
**Actor:** `CUSTOMER_BUYER`, `CUSTOMER_ADMIN`  
**Persona:** Karim (P-01)

> **As** a customer buyer,  
> **I want** to initiate a new RFQ pre-filled with the items from a previous accepted quote,  
> **so that** I can reorder recurring supplies without re-entering all the details manually.

**Acceptance Criteria:**
- [ ] "Commander à nouveau" button is available on any quote with status `accepted` or any order with status `delivered`
- [ ] Clicking this creates a new RFQ in `draft` status, pre-filled with: the same line items (product descriptions, quantities, UOM), same delivery address, and a note: *"Réapprovisionnement basé sur [QT-ref]"*
- [ ] The customer can edit any pre-filled field before submitting
- [ ] The new RFQ is a completely independent record — changes do not affect the original quote or order
- [ ] The action is logged in the audit log

---

## 7. Module 6 — Order Tracking

---

### US-ORD-01 · Customer views the status and details of their orders
**Priority:** MVP  
**Actor:** `CUSTOMER_BUYER`, `CUSTOMER_ADMIN`, `CUSTOMER_APPROVER`  
**Persona:** Karim (P-01)

> **As** a customer buyer,  
> **I want** to see the current status, line items, and expected delivery of all my company's orders,  
> **so that** I can plan production and stop calling IDS for updates.

**Acceptance Criteria:**
- [ ] "Mes commandes" page lists all orders for the user's organization, sorted by most recent first
- [ ] Each row shows: order reference, customer PO (if set), status badge, total amount, creation date, confirmed delivery date (if set)
- [ ] Filter options: status, date range, search by reference or PO number
- [ ] Order detail page shows: all line items (description, qty, UOM, unit price, line total), subtotal, TVA, total, delivery address, requested/confirmed/actual delivery dates, tracking number and carrier (if added), notes from IDS
- [ ] Internal IDS fields (cost, margin, internal notes) are **never** shown on the customer-facing order page — enforced at API level
- [ ] Customer users can only view orders belonging to their own organization

---

### US-ORD-02 · Customer follows the order event timeline
**Priority:** MVP  
**Actor:** `CUSTOMER_BUYER`, `CUSTOMER_ADMIN`  
**Persona:** Karim (P-01)

> **As** a customer buyer,  
> **I want** to see a chronological timeline of events on my order,  
> **so that** I know exactly what stage it is at without needing to contact anyone.

**Acceptance Criteria:**
- [ ] Order detail page includes a vertical timeline section titled *"Historique de la commande"*
- [ ] Each event shows: event description (in French), timestamp, and optionally carrier/tracking number
- [ ] Events marked `is_customer_visible = true` appear on the timeline; internal IDS events do not
- [ ] Example events (in French): *"Commande créée"*, *"Commande confirmée"*, *"En préparation"*, *"Expédiée — [carrier] [tracking]"*, *"Livrée"*
- [ ] The most recent event is highlighted at the top
- [ ] Customer receives an email notification each time a new customer-visible event is added

---

### US-ORD-03 · IDS warehouse updates order status
**Priority:** MVP  
**Actor:** `IDS_WAREHOUSE`, `IDS_SUPPORT`  
**Persona:** Amine (P-07)

> **As** a warehouse operator,  
> **I want** to update the status of an order and add tracking information,  
> **so that** customers are automatically informed and the sales team doesn't have to manually relay updates.

**Acceptance Criteria:**
- [ ] IDS warehouse users see an order management queue: list of orders with status `confirmed`, `processing`, `partially_shipped`
- [ ] On each order: "Mettre à jour le statut" button opens a form with: new status (dropdown — only valid transitions shown), event description (pre-filled default, editable), tracking number (optional), carrier (optional), `is_customer_visible` toggle
- [ ] Only valid status transitions are offered in the dropdown (e.g., from `confirmed` only `processing` and `cancelled` are shown)
- [ ] On save, a new `OrderEvent` record is created; if `is_customer_visible = true`, the customer receives an email and in-app notification
- [ ] If tracking number is added, it appears in the customer-facing order detail
- [ ] Status update is logged in the audit log with the operator's ID

---

### US-ORD-04 · IDS warehouse records actual delivery date
**Priority:** MVP  
**Actor:** `IDS_WAREHOUSE`  
**Persona:** Amine (P-07)

> **As** a warehouse operator,  
> **I want** to record when an order has been delivered,  
> **so that** the order record is closed correctly and compliance documents can be linked to the delivered order.

**Acceptance Criteria:**
- [ ] When transitioning an order to `delivered` status, a date field "Date de livraison effective" is presented (default: today's date)
- [ ] Actual delivery date is stored as `actual_delivery_date` on the Order record
- [ ] Order status → `delivered`; `delivered_at` timestamp is set
- [ ] Customer receives a notification: *"Votre commande [ref] a été livrée le [date]."*
- [ ] A `delivered` order is no longer editable by warehouse

---

## 8. Module 7 — Product Document & Certificate Access

---

### US-DOC-01 · Customer downloads a product datasheet or certificate
**Priority:** MVP  
**Actor:** `CUSTOMER_BUYER`, `CUSTOMER_MAINTENANCE`, `CUSTOMER_HSE`, `CUSTOMER_ADMIN`  
**Persona:** Sana (P-03), Riadh (P-02)

> **As** a customer portal user,  
> **I want** to download technical datasheets and certificates directly from the product page,  
> **so that** I don't have to email IDS every time I need a specification document.

**Acceptance Criteria:**
- [ ] Product detail page has a "Documents" tab listing all documents attached to the product
- [ ] Documents with `is_public = false` are visible only to authenticated customer users
- [ ] Each document entry shows: title, document type, language, version (if set), file size, upload date
- [ ] "Télécharger" button generates a pre-signed URL with 15-minute expiry and initiates download in a new tab
- [ ] If the user is not authenticated, they are redirected to login before the download proceeds
- [ ] Download event is logged in the audit log (user ID, document ID, timestamp, IP)
- [ ] Documents with `is_public = true` can be accessed via a direct link without authentication (for sharing with third parties)

---

### US-DOC-02 · IDS engineer updates a product document
**Priority:** MVP  
**Actor:** `IDS_ENGINEER`, `IDS_ADMIN`  
**Persona:** Yasmine (P-06)

> **As** an IDS technical engineer,  
> **I want** to upload a new version of a product document,  
> **so that** customers always access the most current specification or certificate.

**Acceptance Criteria:**
- [ ] `IDS_ENGINEER` can upload a new file to replace an existing document
- [ ] The upload form allows updating: title, document type, language, version number, visibility
- [ ] The old file is not deleted — it is archived; historical download links in audit logs remain valid
- [ ] The new file is immediately available to download after upload
- [ ] Version history is displayed in the Documents tab (collapsed by default)
- [ ] Upload event is logged in the audit log

---

### US-DOC-03 · Customer maintenance engineer accesses datasheets from the product search
**Priority:** MVP  
**Actor:** `CUSTOMER_MAINTENANCE`  
**Persona:** Riadh (P-02)

> **As** a maintenance engineer,  
> **I want** to search for a product and immediately access its technical datasheet,  
> **so that** I can verify compatibility before submitting an RFQ, even if I'm on the factory floor.

**Acceptance Criteria:**
- [ ] From the product detail page, the "Documents" tab is accessible without having to navigate away
- [ ] Safety data sheets (SDS/MSDS) are visually differentiated from other document types (icon + label)
- [ ] The page is fully functional on a mobile browser (responsive layout)
- [ ] If a product has no documents attached, the tab shows: *"Aucun document disponible pour ce produit. Contactez IDS pour plus d'information."*
- [ ] Customer cannot upload documents to product pages

---

## 9. Module 8 — Compliance Tracking

---

### US-COMP-01 · HSE officer views the compliance document library
**Priority:** MVP  
**Actor:** `CUSTOMER_HSE`, `CUSTOMER_ADMIN`  
**Persona:** Sana (P-03)

> **As** an HSE officer,  
> **I want** to see all compliance documents for my organization in one searchable library,  
> **so that** I have instant access to certificates, test reports, and safety data sheets for any audit.

**Acceptance Criteria:**
- [ ] "Documents de conformité" section is accessible from the customer portal navigation for `CUSTOMER_HSE` and `CUSTOMER_ADMIN`
- [ ] Library lists all compliance documents for the user's organization, grouped by status: Active, Expirant bientôt, Expiré, Archivé
- [ ] Each document entry shows: title, type, reference number, issuing body, issue date, expiry date, status badge, associated product/site (if linked)
- [ ] Filter options: document type, status, site, expiry date range, search by title or reference
- [ ] Documents from other organizations are never returned (API enforces `organization_id` filter)
- [ ] Results paginated: 25 per page

---

### US-COMP-02 · HSE officer downloads a compliance document
**Priority:** MVP  
**Actor:** `CUSTOMER_HSE`, `CUSTOMER_ADMIN`, `CUSTOMER_BUYER`  
**Persona:** Sana (P-03)

> **As** an HSE officer,  
> **I want** to download a compliance certificate directly from the library,  
> **so that** I can provide it to auditors or internal safety reviewers immediately.

**Acceptance Criteria:**
- [ ] "Télécharger" button is available on each document entry in the library and on the document detail page
- [ ] Download generates a pre-signed URL with 15-minute expiry; download starts in a new tab
- [ ] Download event is logged in the audit log (user, document, timestamp, IP)
- [ ] Documents with status `expired` or `archived` are still downloadable — historical records must remain accessible
- [ ] Expired documents display a warning banner: *"Ce document a expiré le [date]. Un renouvellement peut être nécessaire."*

---

### US-COMP-03 · HSE officer sees which documents are expiring soon
**Priority:** MVP  
**Actor:** `CUSTOMER_HSE`, `CUSTOMER_ADMIN`  
**Persona:** Sana (P-03)

> **As** an HSE officer,  
> **I want** to see a clear view of compliance documents expiring in the next 30, 60, or 90 days,  
> **so that** I can initiate renewals before they lapse.

**Acceptance Criteria:**
- [ ] A "Expirant bientôt" filter/tab on the compliance library shows documents where `expiry_date` is within the next 90 days and status is `active`
- [ ] Documents expiring within 30 days are highlighted with an orange warning badge
- [ ] Documents already expired are highlighted with a red expired badge
- [ ] Sorting options: by expiry date ascending (soonest first) is the default
- [ ] The customer portal dashboard widget shows a count of documents expiring in < 30 days with a link to the library
- [ ] Customer sees this for their organization's documents only

---

### US-COMP-04 · System sends expiry alerts automatically
**Priority:** MVP  
**Actor:** System (automated background job), `CUSTOMER_HSE`, `IDS_SALES`  
**Persona:** Sana (P-03), Mohamed (P-05)

> **As** an HSE officer,  
> **I want** to receive an automated email alert before a compliance document expires,  
> **so that** I never miss a renewal deadline even if I don't log into the platform every day.

**Acceptance Criteria:**
- [ ] A background job runs daily (scheduled, not per-request) to check all compliance documents
- [ ] For each document with `expiry_date - today() <= renewal_reminder_days` and status `active`, an alert is triggered
- [ ] Alert email is sent to: all `CUSTOMER_HSE` users of the organization AND the organization's assigned IDS sales rep
- [ ] Email subject: *"[Alerte] Document de conformité expirant bientôt — [document title]"*
- [ ] Email body includes: document title, reference number, expiry date, direct link to the document in the portal
- [ ] `last_reminder_sent_at` is updated; if already sent within the last 7 days for the same document, the alert is suppressed (no spam)
- [ ] If document expires without renewal, status is automatically updated to `expired` and a final notification is sent
- [ ] Alert sending is logged in the audit log

---

### US-COMP-05 · IDS engineer uploads a compliance document for a customer
**Priority:** MVP  
**Actor:** `IDS_ENGINEER`, `IDS_ADMIN`  
**Persona:** Yasmine (P-06)

> **As** an IDS technical engineer,  
> **I want** to upload compliance documents on behalf of a customer and link them to the relevant product or order,  
> **so that** the customer's compliance library is always complete and traceable.

**Acceptance Criteria:**
- [ ] `IDS_ENGINEER` and `IDS_ADMIN` can access a "Nouveau document de conformité" form from the IDS internal compliance management area
- [ ] Required fields: organization (searchable dropdown), title, document type, file upload
- [ ] Optional fields: reference number, issuing body, standard, language, site (dropdown of organization's sites), product (catalogue search), order (order reference lookup), issue date, expiry date, renewal reminder days (default: 30), notes
- [ ] File formats accepted: PDF, JPG, PNG, DOCX; maximum 25 MB
- [ ] `uploaded_by` is set to the uploading IDS user's ID and stored in the record
- [ ] Document is immediately visible in the customer's compliance library after upload
- [ ] Upload is logged in the audit log

---

### US-COMP-06 · IDS engineer marks a compliance document as reviewed
**Priority:** V1  
**Actor:** `IDS_ENGINEER`, `IDS_MANAGER`  
**Persona:** Yasmine (P-06)

> **As** an IDS technical engineer,  
> **I want** to mark a compliance document as reviewed after checking its validity,  
> **so that** customers see which documents have been verified by IDS experts.

**Acceptance Criteria:**
- [ ] Document detail page (IDS internal view) has a "Marquer comme vérifié" action
- [ ] On action: `reviewed_by` (IDS user ID) and `reviewed_at` (timestamp) are saved; status may be updated from `pending_review` to `active`
- [ ] Documents marked as reviewed display a "Vérifié par IDS" indicator visible to customer HSE users
- [ ] Review action is logged in the audit log
- [ ] Only IDS users can trigger this action — customer users cannot self-verify documents

---

## 10. Module 9 — Managed Inventory

> ⚠️ **All stories in this module are V2 or Future.** Managed inventory is explicitly out of scope for MVP. These stories are defined to guide the V2 design direction.

---

### US-INV-01 · IDS proposes a managed inventory contract to a customer
**Priority:** V2  
**Actor:** `IDS_SALES`, `IDS_MANAGER`  
**Persona:** Mohamed (P-05), Leila (P-08)

> **As** an IDS sales representative,  
> **I want** to propose a managed inventory agreement to a customer for their high-consumption products,  
> **so that** IDS maintains agreed stock levels at the customer's site and we generate recurring revenue.

**Acceptance Criteria:**
- [ ] `IDS_SALES` can create a managed inventory proposal for an organization with: product list, minimum stock levels, review frequency, pricing model, contract start date
- [ ] Proposal has status: `proposed → active → paused → cancelled`
- [ ] `CUSTOMER_ADMIN` receives a notification and can review the proposal in the portal
- [ ] `CUSTOMER_ADMIN` or `CUSTOMER_APPROVER` must explicitly approve the managed inventory contract before it becomes `active`
- [ ] Active managed inventory contracts are visible on both IDS and customer dashboards
- [ ] All managed inventory actions are logged in the audit log

---

### US-INV-02 · System generates a reorder RFQ when stock falls below threshold
**Priority:** V2  
**Actor:** System (automated), `CUSTOMER_BUYER`, `CUSTOMER_ADMIN`  
**Persona:** Karim (P-01)

> **As** a customer buyer under a managed inventory contract,  
> **I want** the platform to automatically propose a reorder when stock drops below my agreed minimum,  
> **so that** I never run out of critical consumables without manual intervention.

**Acceptance Criteria:**
- [ ] System monitors declared stock levels for products under active managed inventory contracts
- [ ] When stock falls to or below `minimum_threshold`, a draft RFQ is automatically created
- [ ] The auto-generated RFQ is created in `draft` status — it does **not** auto-submit (customer must review and submit)
- [ ] `CUSTOMER_BUYER` and `CUSTOMER_ADMIN` receive a notification: *"Réapprovisionnement suggéré pour [product]"* with link to the draft RFQ
- [ ] Customer can edit the draft (change quantities, add products) or cancel it
- [ ] System never auto-submits an RFQ without customer action (human-in-the-loop principle)

---

### US-INV-03 · Customer reports current stock level for managed inventory
**Priority:** Future  
**Actor:** `CUSTOMER_BUYER`, `CUSTOMER_MAINTENANCE`  
**Persona:** Riadh (P-02)

> **As** a maintenance engineer,  
> **I want** to update the current stock count for a managed product,  
> **so that** IDS and I have an accurate picture of what remains and when a reorder is needed.

**Acceptance Criteria:**
- [ ] Managed inventory dashboard shows a list of managed products with last-reported stock level and date
- [ ] "Mettre à jour le stock" action allows inputting the current count and an optional note
- [ ] Stock update is timestamped and associated with the user who reported it
- [ ] If updated stock is below the minimum threshold, a reorder suggestion is triggered immediately
- [ ] Stock history is viewable as a time-series chart (Future — V3)

---

## 11. Module 10 — Internal CRM

---

### US-CRM-01 · IDS sales rep logs a customer interaction
**Priority:** MVP  
**Actor:** `IDS_SALES`, `IDS_MANAGER`  
**Persona:** Mohamed (P-05)

> **As** an IDS sales representative,  
> **I want** to log calls, visits, and follow-ups against a customer account,  
> **so that** I have a complete history of my relationship with that customer and my manager can see my activity.

**Acceptance Criteria:**
- [ ] "Ajouter une activité" button is available on the customer organization detail page (IDS portal)
- [ ] Activity form: type (dropdown: `call`, `email`, `visit`, `demo`, `follow_up`, `note`, `other`), subject (required, max 500 chars), description (optional), outcome (optional), activity date (default: today, editable), follow-up date (optional)
- [ ] Optional: link the activity to a specific RFQ, quote, or order (searchable dropdowns)
- [ ] On save, the activity appears in the customer's CRM activity timeline sorted by date descending
- [ ] Activity creation is logged in the audit log
- [ ] Customer users **cannot** see or access CRM activity data — API returns 403 for any customer role

---

### US-CRM-02 · IDS manager views a customer's full interaction history
**Priority:** MVP  
**Actor:** `IDS_MANAGER`, `IDS_SALES`  
**Persona:** Leila (P-08), Mohamed (P-05)

> **As** an IDS manager,  
> **I want** to see the full CRM activity history for any customer account,  
> **so that** I can understand the relationship context and the sales rep's engagement level.

**Acceptance Criteria:**
- [ ] Customer detail page in the IDS portal includes a "Activités CRM" tab
- [ ] Timeline shows all activities for that organization sorted by date descending
- [ ] Each activity shows: type icon, subject, actor name (sales rep who logged it), date, description/outcome (expandable)
- [ ] Linked RFQ/quote/order references are clickable deep links
- [ ] Filter options: by activity type, by date range, by IDS user (actor)
- [ ] `IDS_MANAGER` and `IDS_ADMIN` can view activities logged by any sales rep
- [ ] `IDS_SALES` can view activities for any customer (not restricted to their assigned accounts)

---

### US-CRM-03 · IDS sales rep tracks and acts on overdue follow-ups
**Priority:** MVP  
**Actor:** `IDS_SALES`  
**Persona:** Mohamed (P-05)

> **As** an IDS sales representative,  
> **I want** to see a list of activities where my follow-up date has passed and no action was taken,  
> **so that** I don't let important customer relationships slip through the cracks.

**Acceptance Criteria:**
- [ ] IDS dashboard includes a "Relances en retard" widget listing all activities where `follow_up_date < today` and no follow-up activity has been logged
- [ ] Each item shows: customer name, activity subject, follow-up date (in red if overdue), days overdue
- [ ] "Marquer comme traité" action on each item dismisses it from the overdue list (logs a follow-up note)
- [ ] Clicking the item opens the original activity and the associated customer record
- [ ] Widget count is updated in real-time (client-side polling or invalidation on action)
- [ ] `IDS_MANAGER` sees all overdue follow-ups across the entire team; `IDS_SALES` sees only their own

---

### US-CRM-04 · IDS manager identifies inactive customer accounts
**Priority:** V1  
**Actor:** `IDS_MANAGER`, `IDS_ADMIN`  
**Persona:** Leila (P-08)

> **As** an IDS manager,  
> **I want** to identify customer accounts that have had no RFQs, orders, or CRM activity in 60 or 90 days,  
> **so that** I can direct sales reps to re-engage before we lose the relationship.

**Acceptance Criteria:**
- [ ] Customer list page in the IDS portal includes an "Inactif depuis" filter with options: 30 days, 60 days, 90 days
- [ ] Inactivity is defined as: no submitted RFQ, no accepted quote, no delivered order, and no logged CRM activity within the selected period
- [ ] Inactive customers are shown with a badge indicating days since last activity
- [ ] `IDS_MANAGER` can assign a follow-up task (CRM activity with follow-up date) directly from this list
- [ ] List is exportable to CSV for offline use

---

## 12. Module 11 — Admin Dashboards

---

### US-DASH-01 · IDS sales rep views their personal work dashboard
**Priority:** MVP  
**Actor:** `IDS_SALES`  
**Persona:** Mohamed (P-05)

> **As** an IDS sales representative,  
> **I want** to see my open work items as soon as I log in,  
> **so that** I can prioritize my day without searching through multiple lists.

**Acceptance Criteria:**
- [ ] IDS sales rep dashboard shows, by default, items assigned to the logged-in user:
  - Open RFQs assigned to me (count + list of most recent 5, sorted by age)
  - Quotes pending my action (drafts I created, sent quotes with no response in > 7 days)
  - Orders in transit for my accounts (status: `confirmed`, `processing`, `shipped`)
  - Overdue follow-ups (see US-CRM-03)
  - Compliance documents expiring in < 30 days for my accounts
- [ ] Each widget is a clickable card linking to the full filtered list
- [ ] Widget counts are refreshed on page load; no manual refresh required
- [ ] Dashboard loads in < 3 seconds on a standard connection

---

### US-DASH-02 · IDS manager views the full team pipeline
**Priority:** MVP  
**Actor:** `IDS_MANAGER`, `IDS_ADMIN`  
**Persona:** Leila (P-08)

> **As** an IDS manager,  
> **I want** to see the overall commercial pipeline and team activity at a glance,  
> **so that** I can identify bottlenecks, approve pending quotes, and intervene where needed.

**Acceptance Criteria:**
- [ ] Manager dashboard includes all widgets from the sales rep dashboard (but across all accounts, not just assigned)
- [ ] Additional manager-only widgets:
  - Quotes pending my approval (count + list)
  - Pipeline summary (current month): total RFQs received, quotes sent, quote conversion rate, orders confirmed
  - Customer activity heatmap: customers by last activity date (grouped: active < 30d, needs attention 30–60d, at risk > 60d)
  - Team activity: list of IDS team members with count of their open RFQs, sent quotes, and this-week CRM activities
- [ ] Clicking "Quotes pending approval" opens the approval queue directly
- [ ] Pipeline summary data covers the current calendar month and previous month for comparison
- [ ] All data is scoped to IDS internal view — cost and margin data is visible on this dashboard for IDS_MANAGER

---

### US-DASH-03 · Customer buyer views their portal dashboard
**Priority:** MVP  
**Actor:** `CUSTOMER_BUYER`, `CUSTOMER_ADMIN`  
**Persona:** Karim (P-01)

> **As** a customer buyer,  
> **I want** a dashboard that shows me everything requiring my attention,  
> **so that** I can see at a glance whether I need to submit an RFQ, accept a quote, or track an order.

**Acceptance Criteria:**
- [ ] Customer portal dashboard shows:
  - My open RFQs (draft + submitted + in_review) with status badges and age
  - Quotes awaiting my acceptance (status: `sent`) — highlighted prominently
  - Recent orders with status and expected delivery date (last 5)
  - Compliance documents expiring in < 30 days (count + link to library)
- [ ] No IDS-internal data is shown (no cost, margin, sales rep notes)
- [ ] "Nouvelle demande" button is prominent and accessible from the dashboard without scrolling
- [ ] Dashboard is fully usable on a mobile browser

---

### US-DASH-04 · Customer HSE officer views compliance dashboard
**Priority:** MVP  
**Actor:** `CUSTOMER_HSE`  
**Persona:** Sana (P-03)

> **As** an HSE officer,  
> **I want** a dashboard focused on compliance document status,  
> **so that** I have an immediate view of my organization's compliance health without wading through procurement data.

**Acceptance Criteria:**
- [ ] `CUSTOMER_HSE` dashboard prioritizes the compliance section:
  - Total active documents
  - Documents expiring in next 30 days (highlighted in orange)
  - Documents already expired (highlighted in red)
  - Recent uploads (last 5 documents added)
- [ ] Quick link to the full compliance library
- [ ] No RFQ or quote data on this dashboard (not in HSE's role scope)
- [ ] Order history is accessible but not prominently featured

---

### US-DASH-05 · IDS admin monitors platform health and user activity
**Priority:** V1  
**Actor:** `IDS_ADMIN`  
**Persona:** Leila (P-08)

> **As** an IDS platform administrator,  
> **I want** to see platform-level activity metrics and system health,  
> **so that** I can identify adoption issues, onboard new users effectively, and ensure the platform is being used as intended.

**Acceptance Criteria:**
- [ ] Admin dashboard includes:
  - Total active organizations (with new this month)
  - Total active users (with new this month)
  - Portal logins in last 7 days (total and by organization)
  - RFQs submitted this month (total)
  - Quotes created and sent this month (total)
  - Platform health check link: `/health` and `/ready` endpoints
- [ ] List of organizations with 0 logins in the last 30 days (adoption risk list)
- [ ] No financial data (margin, cost) on admin platform dashboard — that's for manager

---

## 13. Module 12 — AI-Assisted Workflows

> ⚠️ **All stories in this module are V2 or Future.** AI features are not required for MVP. All AI features listed below include mandatory human review steps. AI cannot finalize quotes, auto-submit RFQs, or make compliance decisions without human confirmation.

---

### US-AI-01 · IDS sales rep uses AI to extract RFQ line items from an email or document
**Priority:** V2  
**Actor:** `IDS_SALES`, `IDS_ENGINEER`  
**Persona:** Mohamed (P-05)

> **As** an IDS sales representative,  
> **I want** to paste or upload a customer email or PDF containing a product list and have the AI extract structured RFQ line items,  
> **so that** I can process customer requests that arrive via email without manually re-typing every item.

**Acceptance Criteria:**
- [ ] An "Importer depuis email / document" option is available on the RFQ creation page (IDS internal view only)
- [ ] User can paste text or upload a PDF/image
- [ ] AI parses the content and proposes structured line items: product description, quantity, UOM, optional MPN match from catalogue
- [ ] AI confidence score is displayed per line item (e.g., 92% match to "Gants nitrile XL — ref TG-450")
- [ ] User **must** review all AI-proposed line items before the RFQ is created — there is no auto-create
- [ ] User can accept, edit, or delete any AI-proposed line item
- [ ] AI extraction result (input, output, confidence scores) is stored in the audit log
- [ ] If AI service is unavailable, the manual RFQ form is shown with a message: *"Le service d'extraction IA est temporairement indisponible. Veuillez saisir les lignes manuellement."*

---

### US-AI-02 · IDS sales rep uses AI to draft a quote
**Priority:** V2  
**Actor:** `IDS_SALES`  
**Persona:** Mohamed (P-05)

> **As** an IDS sales representative,  
> **I want** the AI to suggest a draft quote based on the RFQ and historical pricing,  
> **so that** I can respond faster to routine requests without starting from a blank quote form.

**Acceptance Criteria:**
- [ ] "Générer un brouillon IA" button appears on the RFQ review page when the RFQ is `in_review`
- [ ] AI suggests: matching products from the catalogue, unit prices (based on historical quote data for that customer), delivery terms (based on customer history)
- [ ] The AI draft is clearly labelled: *"Brouillon généré par IA — à vérifier avant envoi"* with a distinct visual treatment
- [ ] AI draft is created in `draft` status — it is **never** automatically submitted for approval or sent to the customer
- [ ] IDS_SALES must review every line, adjust pricing, and proceed through the normal approval workflow
- [ ] AI draft includes: input context used (RFQ reference, historical quotes referenced), output, confidence score per line
- [ ] All AI draft interactions are stored in the `ai_draft_data` field on the quote and in the audit log
- [ ] User acceptance or rejection of the AI draft is recorded
- [ ] AI must not include cost price, margin, or supplier data in any content visible to customer users

---

### US-AI-03 · Customer uses AI compliance assistant to query their document library
**Priority:** V2  
**Actor:** `CUSTOMER_HSE`, `CUSTOMER_ADMIN`  
**Persona:** Sana (P-03)

> **As** an HSE officer,  
> **I want** to ask a question about my compliance documents in natural language,  
> **so that** I can get instant answers during an audit without manually searching through hundreds of files.

**Acceptance Criteria:**
- [ ] A "Recherche intelligente" or "Assistant conformité" interface is available in the compliance document library
- [ ] Customer types a question (e.g., *"Nos harnais de sécurité sont-ils certifiés EN 361 ?"*)
- [ ] AI searches only documents belonging to the user's organization — cross-tenant access is enforced at the retrieval layer
- [ ] AI response includes: a plain-language answer, citations of the specific documents used (title, expiry date, link to download)
- [ ] Response includes a disclaimer: *"Cette réponse est générée automatiquement à partir de vos documents. Vérifiez toujours les documents originaux pour les décisions réglementaires."*
- [ ] AI does **not** make compliance decisions — it only surfaces information from uploaded documents
- [ ] If no relevant document is found: *"Aucun document correspondant trouvé dans votre bibliothèque. Contactez IDS pour obtenir ce document."*
- [ ] AI interaction is stored (question, documents used, answer) but not displayed to other users
- [ ] AI service unavailability falls back to standard keyword search with a message

---

### US-AI-04 · Platform suggests reorder when consumption pattern indicates need
**Priority:** V2  
**Actor:** System (automated), `CUSTOMER_BUYER`  
**Persona:** Karim (P-01)

> **As** a customer buyer,  
> **I want** to receive a proactive reorder suggestion when my order history suggests I'll need to restock soon,  
> **so that** I can plan procurement in advance and avoid last-minute emergency orders.

**Acceptance Criteria:**
- [ ] AI reorder prediction model runs weekly (not real-time) on customers with ≥ 3 historical orders for a product
- [ ] When a reorder is predicted within the next 14 days, a suggestion is created in the customer's portal: *"Réapprovisionnement suggéré — [product] (commandé toutes les ~[N] semaines)"*
- [ ] Suggestion displays: product, suggested quantity (based on average past orders), link to create a pre-filled RFQ
- [ ] Customer must actively click "Créer une demande" to create an RFQ — the system never auto-submits
- [ ] Customer can dismiss the suggestion ("Ne plus suggérer pour ce produit")
- [ ] Suggestion is dismissed automatically once the customer submits an RFQ for that product
- [ ] No pricing, cost, or margin data is included in reorder suggestions

---

### US-AI-05 · AI recommends related products on product detail page
**Priority:** V2  
**Actor:** `CUSTOMER_BUYER`, `CUSTOMER_MAINTENANCE`  
**Persona:** Riadh (P-02)

> **As** a customer user browsing the product catalogue,  
> **I want** to see related or complementary products on a product page,  
> **so that** I can discover products I need but didn't know to search for.

**Acceptance Criteria:**
- [ ] "Produits associés" section appears at the bottom of the product detail page
- [ ] Recommendations are based on: products frequently quoted or ordered together, products in the same category, technical compatibility (when specified in product attributes)
- [ ] Maximum 6 recommendations are shown
- [ ] Recommendations only show products with visibility `public` or `customer_visible` and status `active`
- [ ] No pricing or cost data from one customer's orders is used in recommendations for another customer
- [ ] If no recommendations are available, the section is hidden (not an empty widget)
- [ ] Recommendations are generated by a background job and cached — they do not affect page load time

---

## 14. Story Summary Index

| Story ID | Module | Actor(s) | Priority | Title |
|---|---|---|---|---|
| US-AUTH-01 | Authentication | All | **MVP** | Login with email and password |
| US-AUTH-02 | Authentication | All | **MVP** | Log out and end session |
| US-AUTH-03 | Authentication | All | **MVP** | Change my own password |
| US-AUTH-04 | Authentication | All | **MVP** | View and edit my profile |
| US-AUTH-05 | Authentication | `IDS_ADMIN` | **MVP** | IDS admin creates a new user account |
| US-AUTH-06 | Authentication | `IDS_ADMIN` | **MVP** | IDS admin deactivates a user account |
| US-AUTH-07 | Authentication | `CUSTOMER_ADMIN` | V1 | Customer admin manages their own users |
| US-ORG-01 | Org Management | `IDS_ADMIN`, `IDS_MANAGER` | **MVP** | IDS creates a new customer organization |
| US-ORG-02 | Org Management | `IDS_SALES`, `IDS_MANAGER` | **MVP** | IDS adds a factory site to a customer |
| US-ORG-03 | Org Management | `CUSTOMER_ADMIN`, `CUSTOMER_BUYER` | **MVP** | Customer views their organization profile |
| US-ORG-04 | Org Management | `IDS_ADMIN`, `IDS_MANAGER` | **MVP** | IDS assigns a sales rep to a customer account |
| US-CAT-01 | Product Catalogue | Customer roles | **MVP** | Customer browses and searches the catalogue |
| US-CAT-02 | Product Catalogue | `IDS_ENGINEER`, `IDS_ADMIN` | **MVP** | IDS engineer creates a new product |
| US-CAT-03 | Product Catalogue | `IDS_ENGINEER`, `IDS_ADMIN` | **MVP** | IDS engineer edits and publishes a product |
| US-CAT-04 | Product Catalogue | `IDS_ENGINEER`, `IDS_ADMIN` | V1 | IDS engineer uploads products via CSV |
| US-CAT-05 | Product Catalogue | `IDS_ENGINEER`, `IDS_ADMIN` | **MVP** | IDS engineer attaches a document to a product |
| US-RFQ-01 | RFQ Submission | `CUSTOMER_BUYER`, `CUSTOMER_MAINTENANCE` | **MVP** | Customer creates and submits an RFQ |
| US-RFQ-02 | RFQ Submission | `CUSTOMER_BUYER`, `CUSTOMER_MAINTENANCE` | **MVP** | Customer attaches documents to an RFQ |
| US-RFQ-03 | RFQ Submission | `CUSTOMER_BUYER`, `CUSTOMER_ADMIN` | **MVP** | Customer monitors the status of their RFQs |
| US-RFQ-04 | RFQ Submission | `CUSTOMER_BUYER`, `CUSTOMER_ADMIN` | **MVP** | Customer cancels an RFQ |
| US-RFQ-05 | RFQ Submission | `IDS_SALES`, `IDS_MANAGER` | **MVP** | IDS sales rep reviews and assigns an RFQ |
| US-RFQ-06 | RFQ Submission | `IDS_SALES`, `IDS_ENGINEER` | **MVP** | IDS sales rep adds internal notes to an RFQ |
| US-RFQ-07 | RFQ Submission | `IDS_SALES`, `IDS_MANAGER` | **MVP** | IDS cancels an RFQ with a reason |
| US-QUOT-01 | Quote Workflow | `IDS_SALES`, `IDS_ENGINEER` | **MVP** | IDS sales rep creates a quote from an RFQ |
| US-QUOT-02 | Quote Workflow | `IDS_MANAGER`, `IDS_ADMIN` | **MVP** | IDS manager approves a quote before sending |
| US-QUOT-03 | Quote Workflow | `IDS_SALES`, `IDS_MANAGER` | **MVP** | IDS sales rep sends an approved quote |
| US-QUOT-04 | Quote Workflow | `CUSTOMER_APPROVER`, `CUSTOMER_ADMIN` | **MVP** | Customer approver accepts a quote |
| US-QUOT-05 | Quote Workflow | `CUSTOMER_APPROVER`, `CUSTOMER_ADMIN` | **MVP** | Customer rejects a quote with a reason |
| US-QUOT-06 | Quote Workflow | System | **MVP** | Quote expires automatically after validity period |
| US-QUOT-07 | Quote Workflow | `CUSTOMER_BUYER`, `CUSTOMER_ADMIN` | V1 | Customer reorders from a previous quote |
| US-ORD-01 | Order Tracking | Customer roles | **MVP** | Customer views order status and details |
| US-ORD-02 | Order Tracking | Customer roles | **MVP** | Customer follows the order event timeline |
| US-ORD-03 | Order Tracking | `IDS_WAREHOUSE` | **MVP** | IDS warehouse updates order status |
| US-ORD-04 | Order Tracking | `IDS_WAREHOUSE` | **MVP** | IDS warehouse records actual delivery date |
| US-DOC-01 | Product Documents | Customer roles | **MVP** | Customer downloads a product document |
| US-DOC-02 | Product Documents | `IDS_ENGINEER`, `IDS_ADMIN` | **MVP** | IDS engineer updates a product document |
| US-DOC-03 | Product Documents | `CUSTOMER_MAINTENANCE` | **MVP** | Customer maintenance engineer accesses datasheets |
| US-COMP-01 | Compliance | `CUSTOMER_HSE`, `CUSTOMER_ADMIN` | **MVP** | HSE officer views the compliance library |
| US-COMP-02 | Compliance | `CUSTOMER_HSE`, `CUSTOMER_ADMIN` | **MVP** | HSE officer downloads a compliance document |
| US-COMP-03 | Compliance | `CUSTOMER_HSE`, `CUSTOMER_ADMIN` | **MVP** | HSE officer sees expiring documents |
| US-COMP-04 | Compliance | System | **MVP** | System sends expiry alerts automatically |
| US-COMP-05 | Compliance | `IDS_ENGINEER`, `IDS_ADMIN` | **MVP** | IDS engineer uploads a compliance document |
| US-COMP-06 | Compliance | `IDS_ENGINEER`, `IDS_MANAGER` | V1 | IDS engineer marks a document as reviewed |
| US-INV-01 | Managed Inventory | `IDS_SALES`, `IDS_MANAGER` | V2 | IDS proposes a managed inventory contract |
| US-INV-02 | Managed Inventory | System, `CUSTOMER_BUYER` | V2 | System generates reorder RFQ on threshold breach |
| US-INV-03 | Managed Inventory | `CUSTOMER_MAINTENANCE` | Future | Customer reports current stock level |
| US-CRM-01 | CRM | `IDS_SALES`, `IDS_MANAGER` | **MVP** | IDS sales rep logs a customer interaction |
| US-CRM-02 | CRM | `IDS_MANAGER`, `IDS_SALES` | **MVP** | IDS manager views full interaction history |
| US-CRM-03 | CRM | `IDS_SALES` | **MVP** | IDS sales rep tracks overdue follow-ups |
| US-CRM-04 | CRM | `IDS_MANAGER`, `IDS_ADMIN` | V1 | IDS manager identifies inactive accounts |
| US-DASH-01 | Dashboards | `IDS_SALES` | **MVP** | IDS sales rep views personal work dashboard |
| US-DASH-02 | Dashboards | `IDS_MANAGER`, `IDS_ADMIN` | **MVP** | IDS manager views full team pipeline |
| US-DASH-03 | Dashboards | `CUSTOMER_BUYER`, `CUSTOMER_ADMIN` | **MVP** | Customer buyer views portal dashboard |
| US-DASH-04 | Dashboards | `CUSTOMER_HSE` | **MVP** | Customer HSE officer views compliance dashboard |
| US-DASH-05 | Dashboards | `IDS_ADMIN` | V1 | IDS admin monitors platform health |
| US-AI-01 | AI Workflows | `IDS_SALES`, `IDS_ENGINEER` | V2 | AI extracts RFQ line items from email/document |
| US-AI-02 | AI Workflows | `IDS_SALES` | V2 | AI drafts a quote (copilot) |
| US-AI-03 | AI Workflows | `CUSTOMER_HSE`, `CUSTOMER_ADMIN` | V2 | AI compliance assistant answers document queries |
| US-AI-04 | AI Workflows | System, `CUSTOMER_BUYER` | V2 | AI suggests proactive reorder |
| US-AI-05 | AI Workflows | Customer roles | V2 | AI recommends related products in catalogue |

---

**Total stories: 60**  
**MVP stories: 40**  
**V1 stories: 6**  
**V2 stories: 11**  
**Future stories: 3**

---

*End of IDS SupplyOS User Stories & Acceptance Criteria v1.0*
