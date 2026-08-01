#!/usr/bin/env python3
"""
IDS SupplyOS — Development Seed Script

Creates:
  - IDS organisation (is_ids_tenant=True)
  - IDS users (one per IDS role)
  - Demo customer organisation
  - Demo customer users (one per customer role)
  - Product categories (3 root + sub-categories)
  - Sample products (10 products across categories)
  - Sample compliance documents (for demo customer)

Run: python infra/scripts/seed_dev.py
Requires: DB migrations applied, DB reachable at DATABASE_URL.

WARNING: This script is for local development only.
         Never run against staging or production.
"""
from __future__ import annotations

import asyncio
import os
import sys
import uuid
from datetime import date, timedelta

# Ensure app package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../apps/api"))

import structlog
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

log = structlog.get_logger("seed_dev")

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://ids_user:ids_local_dev_password@localhost:5432/ids_supplyos",
)

DEV_PASSWORD = "DevPassword1!"  # All seed accounts use this password


async def _hash(plain: str) -> str:
    """Hash using bcrypt — same as app/core/security.py."""
    try:
        import bcrypt
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(plain.encode("utf-8"), salt).decode("utf-8")
    except ImportError:
        from passlib.context import CryptContext
        ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return ctx.hash(plain)


async def seed(session: AsyncSession) -> None:
    from sqlalchemy import text

    log.info("seed_starting")

    # -- Check tables exist
    result = await session.execute(text("SELECT COUNT(*) FROM organizations"))
    if result.scalar() > 0:
        log.info("seed_skipped", reason="organizations table already has data")
        print("  ⚠  Database already has data — skipping seed.")
        print("     Run `make infra-clean` then `make infra` to reset.")
        return

    # ---- IDS Organisation
    ids_org_id = uuid.uuid4()
    await session.execute(text("""
        INSERT INTO organizations (id, name, slug, country, is_ids_tenant, is_active)
        VALUES (:id, 'IDS Tunisia', 'ids', 'TN', true, true)
    """), {"id": ids_org_id})
    log.info("created_org", name="IDS Tunisia")

    # ---- IDS Users
    ids_users = [
        ("admin@ids.tn", "Admin", "IDS", "IDS_ADMIN"),
        ("manager@ids.tn", "Leila", "Ferchichi", "IDS_MANAGER"),
        ("sales@ids.tn", "Mohamed", "Ayari", "IDS_SALES"),
        ("engineer@ids.tn", "Yasmine", "Khelifi", "IDS_ENGINEER"),
        ("warehouse@ids.tn", "Amine", "Baccar", "IDS_WAREHOUSE"),
        ("support@ids.tn", "Support", "IDS", "IDS_SUPPORT"),
    ]
    for email, first, last, role in ids_users:
        await session.execute(text("""
            INSERT INTO users
              (id, organization_id, email, hashed_password,
               first_name, last_name, role, is_active, is_email_verified, preferred_language)
            VALUES
              (:id, :org_id, :email, :pw, :first, :last, :role, true, true, 'fr')
        """), {
            "id": uuid.uuid4(), "org_id": ids_org_id,
            "email": email, "pw": await _hash(DEV_PASSWORD),
            "first": first, "last": last, "role": role,
        })
    log.info("created_ids_users", count=len(ids_users))

    # ---- Demo Customer Organisation
    demo_org_id = uuid.uuid4()
    await session.execute(text("""
        INSERT INTO organizations
          (id, name, slug, tax_id, industry, country, city, address, is_ids_tenant, is_active)
        VALUES
          (:id, 'Sfax Petrochemical (Démo)', 'sfax-petro-demo',
           '1234567A/P/M/000', 'Pétrochimie', 'TN', 'Sfax',
           'Zone industrielle Thyna, Sfax 3000', false, true)
    """), {"id": demo_org_id})
    log.info("created_org", name="Sfax Petrochemical (Démo)")

    # ---- Demo Site
    demo_site_id = uuid.uuid4()
    await session.execute(text("""
        INSERT INTO organization_sites
          (id, organization_id, name, site_code, city, contact_name, contact_email, is_active)
        VALUES
          (:id, :org_id, 'Site Principal', 'SFX-01', 'Sfax',
           'Karim Mansouri', 'karim@sfax-petro.tn', true)
    """), {"id": demo_site_id, "org_id": demo_org_id})

    # ---- Demo Customer Users
    cust_users = [
        ("admin@demo-client.tn", "Karim", "Mansouri", "CUSTOMER_ADMIN"),
        ("buyer@demo-client.tn", "Karim", "Mansouri", "CUSTOMER_BUYER"),
        ("approver@demo-client.tn", "Mehdi", "Chahed", "CUSTOMER_APPROVER"),
        ("hse@demo-client.tn", "Sana", "Belhaj", "CUSTOMER_HSE"),
        ("maintenance@demo-client.tn", "Riadh", "Trabelsi", "CUSTOMER_MAINTENANCE"),
    ]
    for email, first, last, role in cust_users:
        await session.execute(text("""
            INSERT INTO users
              (id, organization_id, email, hashed_password,
               first_name, last_name, role, is_active, is_email_verified, preferred_language)
            VALUES
              (:id, :org_id, :email, :pw, :first, :last, :role, true, true, 'fr')
        """), {
            "id": uuid.uuid4(), "org_id": demo_org_id,
            "email": email, "pw": await _hash(DEV_PASSWORD),
            "first": first, "last": last, "role": role,
        })
    log.info("created_customer_users", count=len(cust_users))

    # ---- Product Categories
    cat_securite = uuid.uuid4()
    cat_epi = uuid.uuid4()
    cat_casques = uuid.uuid4()
    cat_outillage = uuid.uuid4()
    cat_maintenance = uuid.uuid4()

    await session.execute(text("""
        INSERT INTO product_categories (id, name, slug, sort_order, is_active)
        VALUES (:id, 'Sécurité & EPI', 'securite-epi', 1, true)
    """), {"id": cat_securite})
    await session.execute(text("""
        INSERT INTO product_categories (id, parent_id, name, slug, sort_order, is_active)
        VALUES (:id, :pid, 'EPI — Équipements de Protection', 'epi', 1, true)
    """), {"id": cat_epi, "pid": cat_securite})
    await session.execute(text("""
        INSERT INTO product_categories (id, parent_id, name, slug, sort_order, is_active)
        VALUES (:id, :pid, 'Casques et Protection de la tête', 'casques', 1, true)
    """), {"id": cat_casques, "pid": cat_epi})
    await session.execute(text("""
        INSERT INTO product_categories (id, name, slug, sort_order, is_active)
        VALUES (:id, 'Outillage', 'outillage', 2, true)
    """), {"id": cat_outillage})
    await session.execute(text("""
        INSERT INTO product_categories (id, name, slug, sort_order, is_active)
        VALUES (:id, 'Maintenance & MRO', 'maintenance-mro', 3, true)
    """), {"id": cat_maintenance})
    log.info("created_categories", count=5)

    # ---- Sample Products
    products = [
        ("PPE-HLM-3M-H700", "Casque de protection 3M H-700", "casque-protection-3m-h700",
         cat_casques, "3M", "H-700", 24.5, 16.8, "pcs", "customer_visible", "active"),
        ("PPE-GLV-NIL-L", "Gants nitrile résistants aux huiles — Taille L", "gants-nitrile-oil-l",
         cat_epi, "Portwest", "A140", None, 3.2, "paires", "customer_visible", "active"),
        ("PPE-COMB-CAT3-M", "Combinaison de protection chimique Catégorie 3 — Taille M",
         "combinaison-chimique-cat3-m", cat_epi, "DuPont", "TY198T", 85.0, 52.0,
         "pcs", "customer_visible", "active"),
        ("PPE-HRN-PET-L", "Harnais de sécurité anti-chute — Taille L", "harnais-securite-l",
         cat_epi, "Petzl", "C071BA02", 145.0, 89.0, "pcs", "customer_visible", "active"),
        ("OUT-CLE-DYNT-19", "Clé dynamométrique 3/8\" 19mm", "cle-dynamometrique-38-19",
         cat_outillage, "Stanley", "STHT0-82326", 42.0, 25.0, "pcs", "customer_visible", "active"),
        ("MRO-FLT-HYD-46", "Filtre hydraulique ISO VG 46 — 10L", "filtre-hydraulique-vg46-10l",
         cat_maintenance, "Total", "HLP46", None, 28.5, "litres", "customer_visible", "active"),
        ("MRO-PAD-ABR-P120", "Disques abrasifs P120 — lot de 25", "disques-abrasifs-p120-25",
         cat_maintenance, "3M", "WetorDry", 18.0, 9.5, "lot", "customer_visible", "active"),
        ("PPE-LNY-REF-5M", "Longe de retenue réfléchissante 5m", "longe-retenue-reflex-5m",
         cat_epi, "Tractel", "LR5", 65.0, 38.0, "pcs", "customer_visible", "active"),
        ("INT-SKU-DRAFT-01", "Produit interne (brouillon)", "produit-interne-draft-01",
         cat_outillage, None, None, None, 10.0, "pcs", "internal_only", "draft"),
        ("OUT-GRD-ANG-115", "Meuleuse angulaire 115mm 850W", "meuleuse-angulaire-115",
         cat_outillage, "Bosch", "GWS850", 189.0, 110.0, "pcs", "customer_visible", "active"),
    ]

    for (sku, name, slug, cat_id, brand, mpn, list_price, cost_price,
         uom, visibility, status) in products:
        await session.execute(text("""
            INSERT INTO products
              (id, sku, name, slug, category_id, brand, manufacturer_part_number,
               unit_of_measure, list_price, cost_price, currency,
               is_quote_based, status, visibility)
            VALUES
              (:id, :sku, :name, :slug, :cat, :brand, :mpn,
               :uom, :lp, :cp, 'TND',
               :qb, :status, :vis)
        """), {
            "id": uuid.uuid4(), "sku": sku, "name": name, "slug": slug,
            "cat": cat_id, "brand": brand, "mpn": mpn,
            "uom": uom, "lp": list_price, "cp": cost_price,
            "qb": list_price is None, "status": status, "vis": visibility,
        })
    log.info("created_products", count=len(products))

    # ---- Sample Compliance Documents (metadata only — no real files)
    docs = [
        ("Certificat CE — Casque 3M H-700", "certificate", "active",
         "CERT-CE-2024-0047", "Bureau Veritas", "EN 397:2012",
         date(2024, 3, 15), date(2026, 9, 15), 30),
        ("Fiche de Données de Sécurité — Huile hydraulique ISO 46",
         "safety_data_sheet", "active",
         "FDS-HYD-46-2024", "Total Energies", "Règlement (CE) n° 1907/2006",
         date(2024, 1, 1), None, 30),
        ("Certificat d'étalonnage — Élingue chaîne 5T",
         "calibration_certificate", "active",
         "CAL-EL-2023-0891", "APAVE Tunisie", "EN 818-4",
         date(2023, 8, 20), date.today() + timedelta(days=25), 30),  # expiring soon
        ("Rapport de conformité — Harnais anti-chute",
         "compliance_report", "active",
         "RPT-HARN-2024-001", "IDS Ingénierie", "EN 361:2002",
         date(2024, 6, 1), date.today() - timedelta(days=5), 30),  # already expired
    ]

    for (title, doc_type, status, ref, issuer, std,
         issued, expiry, reminder) in docs:
        await session.execute(text("""
            INSERT INTO compliance_documents
              (id, organization_id, site_id, document_type, status,
               title, reference_number, issuing_body, standard, language,
               file_key, file_name, issued_date, expiry_date, renewal_reminder_days)
            VALUES
              (:id, :org_id, :site_id, :dt, :st,
               :title, :ref, :issuer, :std, 'fr',
               :fkey, :fname, :issued, :expiry, :reminder)
        """), {
            "id": uuid.uuid4(), "org_id": demo_org_id, "site_id": demo_site_id,
            "dt": doc_type, "st": status,
            "title": title, "ref": ref, "issuer": issuer, "std": std,
            "fkey": f"ids-documents/seed/demo/{ref.lower().replace('-', '_')}.pdf",
            "fname": f"{ref}.pdf",
            "issued": issued, "expiry": expiry, "reminder": reminder,
        })
    log.info("created_compliance_docs", count=len(docs))

    await session.commit()
    log.info("seed_complete")


async def main() -> None:
    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = async_sessionmaker(engine, expire_on_commit=False)

    print()
    print("  IDS SupplyOS — Development Seed")
    print(f"  Database: {DATABASE_URL.split('@')[-1]}")
    print()

    async with async_session() as session:
        await seed(session)

    await engine.dispose()

    print()
    print("  ✓ Seed complete!")
    print()
    print("  IDS accounts:")
    print("    admin@ids.tn / DevPassword1!  (IDS_ADMIN)")
    print("    sales@ids.tn / DevPassword1!  (IDS_SALES)")
    print("    manager@ids.tn / DevPassword1!  (IDS_MANAGER)")
    print()
    print("  Customer accounts:")
    print("    buyer@demo-client.tn / DevPassword1!  (CUSTOMER_BUYER)")
    print("    hse@demo-client.tn / DevPassword1!    (CUSTOMER_HSE)")
    print()


if __name__ == "__main__":
    asyncio.run(main())
