"""
Quote PDF generation — structured, replaceable implementation.

Architecture:
  - `QuotePDFGenerator` is a pure-Python class with no FastAPI dependency.
  - `generate_quote_pdf()` is the public entry point called by QuoteService.
  - The current implementation produces a clean UTF-8 structured text PDF
    using the built-in `reportlab` if available, falling back to a
    well-structured plain-text bytes payload that can be stored as .txt
    and later re-generated as a real PDF.
  - To swap in a real PDF library (WeasyPrint, ReportLab, etc.) replace
    only this module — the interface `generate_quote_pdf(quote) -> bytes`
    stays stable.

Security rules:
  - PDFs generated here contain ONLY customer-visible fields.
  - unit_cost, line_margin, gross_margin, total_cost, internal_notes are
    NEVER included — not even as comments in the file.
  - Caller (QuoteService) is responsible for uploading the bytes and
    recording the file_key via DocumentService/StorageAdapter.
"""
from __future__ import annotations

import textwrap
from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.infrastructure.database.models.quote import Quote


def generate_quote_pdf(quote: "Quote") -> bytes:
    """
    Generate a PDF (or structured text) byte payload for the quote.

    Returns raw bytes suitable for uploading to object storage.
    MIME type is application/pdf if reportlab is available,
    text/plain otherwise (stored under a .txt extension).

    The caller must handle storage upload and DocumentRecord creation.
    """
    try:
        return _generate_with_reportlab(quote)
    except ImportError:
        return _generate_structured_text(quote)


def _generate_with_reportlab(quote: "Quote") -> bytes:
    """Generate a real PDF using ReportLab."""
    from io import BytesIO
    from reportlab.lib import colors  # type: ignore[import-not-found]
    from reportlab.lib.pagesizes import A4  # type: ignore[import-not-found]
    from reportlab.lib.styles import getSampleStyleSheet  # type: ignore[import-not-found]
    from reportlab.lib.units import mm  # type: ignore[import-not-found]
    from reportlab.platypus import (  # type: ignore[import-not-found]
        SimpleDocTemplate,
        Table,
        TableStyle,
        Paragraph,
        Spacer,
    )

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title=f"Quote {quote.reference_number}",
        author="IDS SupplyOS",
    )
    styles = getSampleStyleSheet()
    story = []

    # Header
    story.append(Paragraph(f"<b>IDS SupplyOS — Devis Commercial</b>", styles["Title"]))
    story.append(Spacer(1, 6 * mm))
    story.append(Paragraph(f"<b>Référence:</b> {quote.reference_number}", styles["Normal"]))
    if quote.customer_reference:
        story.append(Paragraph(f"<b>Réf. client:</b> {quote.customer_reference}", styles["Normal"]))
    story.append(Paragraph(
        f"<b>Date:</b> {datetime.now(tz=timezone.utc).strftime('%Y-%m-%d')}",
        styles["Normal"],
    ))
    if quote.expires_at:
        story.append(Paragraph(
            f"<b>Valable jusqu'au:</b> {quote.expires_at.strftime('%Y-%m-%d')}",
            styles["Normal"],
        ))
    story.append(Spacer(1, 8 * mm))

    # Terms
    if quote.payment_terms:
        story.append(Paragraph(f"<b>Conditions de paiement:</b> {quote.payment_terms}", styles["Normal"]))
    if quote.delivery_terms:
        story.append(Paragraph(f"<b>Conditions de livraison:</b> {quote.delivery_terms}", styles["Normal"]))
    if quote.delivery_days:
        story.append(Paragraph(f"<b>Délai de livraison:</b> {quote.delivery_days} jours", styles["Normal"]))
    story.append(Spacer(1, 6 * mm))

    # Line items table
    table_data = [["#", "Description", "Qté", "U/M", "Prix Unit.", "Remise", "Total"]]
    for i, item in enumerate(sorted(quote.items, key=lambda x: x.sort_order), start=1):
        table_data.append([
            str(i),
            item.product_description,
            str(item.quantity.normalize()),
            item.unit_of_measure,
            f"{item.unit_price:.4f} {quote.currency}",
            f"{item.discount_pct * 100:.1f}%",
            f"{item.line_total:.4f} {quote.currency}",
        ])

    t = Table(table_data, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a3a5c")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5f5")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
    ]))
    story.append(t)
    story.append(Spacer(1, 6 * mm))

    # Totals
    story.append(Paragraph(f"<b>Sous-total HT:</b> {quote.subtotal:.4f} {quote.currency}", styles["Normal"]))
    story.append(Paragraph(
        f"<b>TVA ({float(quote.tax_rate) * 100:.0f}%):</b> {quote.tax_amount:.4f} {quote.currency}",
        styles["Normal"],
    ))
    story.append(Paragraph(f"<b>Total TTC:</b> {quote.total:.4f} {quote.currency}", styles["Heading2"]))
    story.append(Spacer(1, 6 * mm))

    if quote.notes_to_customer:
        story.append(Paragraph(f"<b>Notes:</b> {quote.notes_to_customer}", styles["Normal"]))

    # Footer
    story.append(Spacer(1, 10 * mm))
    story.append(Paragraph(
        "Ce devis est établi par IDS (Industrial Distribution Solutions) — Tunis, Tunisie. "
        "Tous les prix sont en TND sauf indication contraire.",
        styles["Italic"],
    ))

    doc.build(story)
    return buf.getvalue()


def _generate_structured_text(quote: "Quote") -> bytes:
    """
    Fallback: produce a structured UTF-8 plain-text representation.

    This format is human-readable and machine-parseable. It's stored
    as bytes in object storage under a .txt extension when ReportLab
    is not available. A Celery task can convert it to a real PDF later.

    SECURITY: Only customer-visible fields are emitted. Internal fields
    (unit_cost, line_margin, gross_margin, total_cost, internal_notes)
    are never included.
    """
    lines: list[str] = []

    def _add(label: str, value: str | None) -> None:
        if value:
            lines.append(f"{label}: {value}")

    lines.append("=" * 70)
    lines.append("IDS SUPPLYOS — DEVIS COMMERCIAL / COMMERCIAL QUOTE")
    lines.append("=" * 70)
    lines.append("")
    _add("Référence / Reference", quote.reference_number)
    _add("Réf. client / Customer Ref", quote.customer_reference)
    _add("Date", datetime.now(tz=timezone.utc).strftime("%Y-%m-%d"))
    if quote.expires_at:
        _add("Valable jusqu'au / Valid until", quote.expires_at.strftime("%Y-%m-%d"))
    _add("Conditions de paiement", quote.payment_terms)
    _add("Conditions de livraison", quote.delivery_terms)
    if quote.delivery_days:
        lines.append(f"Délai de livraison / Lead time: {quote.delivery_days} jours")
    lines.append("")

    # Line items
    lines.append("-" * 70)
    lines.append(f"{'#':<4} {'Description':<35} {'Qté':>8} {'U/M':<6} {'P.Unit':>12} {'Rem%':>6} {'Total':>14}")
    lines.append("-" * 70)

    for i, item in enumerate(sorted(quote.items, key=lambda x: x.sort_order), start=1):
        desc = item.product_description[:34]
        qty = str(item.quantity.normalize())
        price = f"{item.unit_price:.4f}"
        disc = f"{float(item.discount_pct) * 100:.1f}%"
        total = f"{item.line_total:.4f}"
        lines.append(f"{i:<4} {desc:<35} {qty:>8} {item.unit_of_measure:<6} {price:>12} {disc:>6} {total:>14}")

    lines.append("-" * 70)
    lines.append("")
    lines.append(f"{'Sous-total HT / Subtotal:':<45} {quote.subtotal:.4f} {quote.currency}")
    tax_pct = float(quote.tax_rate) * 100
    lines.append(f"{'TVA / Tax ' + f'({tax_pct:.0f}%):':<45} {quote.tax_amount:.4f} {quote.currency}")
    lines.append(f"{'TOTAL TTC / Grand Total:':<45} {quote.total:.4f} {quote.currency}")
    lines.append("")

    if quote.notes_to_customer:
        lines.append("Notes:")
        for chunk in textwrap.wrap(quote.notes_to_customer, width=70):
            lines.append(f"  {chunk}")
        lines.append("")

    lines.append("=" * 70)
    lines.append("IDS — Industrial Distribution Solutions")
    lines.append("Tunis, Tunisie | contact@ids.tn | www.ids.tn")
    lines.append(
        "Ce devis est généré automatiquement par IDS SupplyOS. "
        "Les prix sont en TND sauf indication contraire."
    )
    lines.append("=" * 70)

    return "\n".join(lines).encode("utf-8")


def quote_pdf_mime_type() -> str:
    """Return the MIME type that generate_quote_pdf() will produce."""
    try:
        import reportlab  # noqa: F401
        return "application/pdf"
    except ImportError:
        return "text/plain"


def quote_pdf_extension() -> str:
    """Return the file extension for the generated quote document."""
    try:
        import reportlab  # noqa: F401
        return ".pdf"
    except ImportError:
        return ".txt"
