"""
Email template engine for IDS SupplyOS.

Templates are plain Python string-template functions — no external
template engine required for MVP. Each function returns (html, text)
tuple. HTML is minimal but readable; plain text is the fallback.

Security notes:
  - All template variables are escaped in HTML output.
  - Internal cost/margin fields NEVER appear in any email template.
  - Template functions receive a flat dict payload — never ORM objects.

Design principle:
  - Templates are pure functions: (payload: dict) → (html: str, text: str)
  - No I/O — no file reads, no database calls, no async.
  - Easy to replace with Jinja2 or a proper template engine later.
"""
from __future__ import annotations

import html as html_lib
from typing import Any


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _h(value: Any) -> str:
    """HTML-escape a value."""
    return html_lib.escape(str(value) if value is not None else "")


def _base_html(title: str, body_html: str, cta_url: str | None = None, cta_label: str = "View") -> str:
    cta_block = ""
    if cta_url:
        escaped_url = _h(cta_url)
        escaped_label = _h(cta_label)
        cta_block = f"""
        <div style="margin:32px 0;text-align:center;">
          <a href="{escaped_url}"
             style="background:#1a3a5c;color:#ffffff;padding:12px 24px;
                    border-radius:6px;text-decoration:none;font-weight:bold;
                    font-size:15px;">
            {escaped_label}
          </a>
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{_h(title)}</title>
</head>
<body style="margin:0;padding:0;background:#f5f5f5;font-family:Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f5f5f5;padding:40px 0;">
    <tr>
      <td align="center">
        <table width="600" cellpadding="0" cellspacing="0"
               style="background:#ffffff;border-radius:8px;overflow:hidden;
                      box-shadow:0 2px 8px rgba(0,0,0,0.08);">
          <!-- Header -->
          <tr>
            <td style="background:#1a3a5c;padding:24px 32px;">
              <span style="color:#ffffff;font-size:20px;font-weight:bold;">
                IDS SupplyOS
              </span>
            </td>
          </tr>
          <!-- Body -->
          <tr>
            <td style="padding:32px;">
              <h2 style="margin:0 0 16px;color:#1a3a5c;font-size:20px;">{_h(title)}</h2>
              {body_html}
              {cta_block}
            </td>
          </tr>
          <!-- Footer -->
          <tr>
            <td style="background:#f9f9f9;padding:16px 32px;border-top:1px solid #eee;">
              <p style="margin:0;color:#888;font-size:12px;text-align:center;">
                IDS — Industrial Distribution Solutions<br>
                Tunis, Tunisie &nbsp;|&nbsp; contact@ids.tn<br>
                Vous recevez cet email car vous êtes inscrit sur IDS SupplyOS.
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def _base_text(title: str, body_text: str, cta_url: str | None = None) -> str:
    footer = (
        f"\n\n→ {cta_url}\n" if cta_url else ""
    )
    return (
        f"IDS SupplyOS\n"
        f"{'=' * 60}\n"
        f"{title}\n"
        f"{'-' * 60}\n"
        f"{body_text}"
        f"{footer}\n"
        f"{'=' * 60}\n"
        f"IDS — Industrial Distribution Solutions\n"
        f"Tunis, Tunisie | contact@ids.tn\n"
    )


# ------------------------------------------------------------------ #
# Template functions — (payload: dict) → (html: str, text: str)
# ------------------------------------------------------------------ #

def rfq_submitted(payload: dict) -> tuple[str, str]:
    ref = payload.get("reference_number", "N/A")
    org = payload.get("organization_name", "")
    subject = payload.get("subject", "")
    item_count = payload.get("item_count", 0)
    url = payload.get("action_url")

    body_html = f"""
    <p style="color:#444;line-height:1.6;">
      Un nouveau devis a été soumis par <strong>{_h(org)}</strong>.
    </p>
    <table style="width:100%;border-collapse:collapse;margin:16px 0;">
      <tr><td style="padding:6px 0;color:#888;width:40%;">Référence</td>
          <td style="padding:6px 0;color:#222;font-weight:bold;">{_h(ref)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Objet</td>
          <td style="padding:6px 0;color:#222;">{_h(subject)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Articles</td>
          <td style="padding:6px 0;color:#222;">{_h(item_count)}</td></tr>
    </table>
    <p style="color:#444;">Veuillez examiner cette demande et contacter le client.</p>
    """
    body_text = (
        f"Nouveau devis soumis par {org}.\n"
        f"Référence: {ref}\n"
        f"Objet: {subject}\n"
        f"Articles: {item_count}\n"
        f"Veuillez examiner cette demande.\n"
    )
    return (
        _base_html("Nouvelle Demande de Devis", body_html, url, "Voir la demande"),
        _base_text("Nouvelle Demande de Devis", body_text, url),
    )


def quote_sent(payload: dict) -> tuple[str, str]:
    ref = payload.get("reference_number", "N/A")
    org = payload.get("organization_name", "")
    total = payload.get("total", "")
    currency = payload.get("currency", "TND")
    expires = payload.get("expires_at", "")
    url = payload.get("action_url")

    body_html = f"""
    <p style="color:#444;line-height:1.6;">
      Votre devis <strong>{_h(ref)}</strong> est disponible pour examen.
    </p>
    <table style="width:100%;border-collapse:collapse;margin:16px 0;">
      <tr><td style="padding:6px 0;color:#888;width:40%;">Référence</td>
          <td style="padding:6px 0;color:#222;font-weight:bold;">{_h(ref)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Montant Total</td>
          <td style="padding:6px 0;color:#222;font-weight:bold;">{_h(total)} {_h(currency)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Valable jusqu'au</td>
          <td style="padding:6px 0;color:#222;">{_h(expires)}</td></tr>
    </table>
    <p style="color:#e44;font-size:14px;">
      ⚠ Ce devis expire le <strong>{_h(expires)}</strong>. Veuillez répondre avant cette date.
    </p>
    """
    body_text = (
        f"Votre devis {ref} est disponible.\n"
        f"Montant: {total} {currency}\n"
        f"Valide jusqu'au: {expires}\n"
        f"Veuillez accepter ou refuser avant la date d'expiration.\n"
    )
    return (
        _base_html("Votre Devis est Disponible", body_html, url, "Consulter le devis"),
        _base_text("Votre Devis est Disponible", body_text, url),
    )


def quote_accepted(payload: dict) -> tuple[str, str]:
    ref = payload.get("reference_number", "N/A")
    org = payload.get("organization_name", "")
    order_ref = payload.get("order_reference", "")
    url = payload.get("action_url")

    body_html = f"""
    <p style="color:#444;line-height:1.6;">
      ✅ Le devis <strong>{_h(ref)}</strong> a été <strong>accepté</strong>
      par <strong>{_h(org)}</strong>.
    </p>
    <table style="width:100%;border-collapse:collapse;margin:16px 0;">
      <tr><td style="padding:6px 0;color:#888;width:40%;">Devis</td>
          <td style="padding:6px 0;color:#222;font-weight:bold;">{_h(ref)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Commande créée</td>
          <td style="padding:6px 0;color:#228833;font-weight:bold;">{_h(order_ref)}</td></tr>
    </table>
    <p style="color:#444;">Une commande a été automatiquement créée. Veuillez confirmer la commande.</p>
    """
    body_text = (
        f"Le devis {ref} a été accepté par {org}.\n"
        f"Commande créée: {order_ref}\n"
        f"Veuillez confirmer et traiter la commande.\n"
    )
    return (
        _base_html("Devis Accepté — Commande Créée", body_html, url, "Voir la commande"),
        _base_text("Devis Accepté — Commande Créée", body_text, url),
    )


def quote_rejected(payload: dict) -> tuple[str, str]:
    ref = payload.get("reference_number", "N/A")
    org = payload.get("organization_name", "")
    reason = payload.get("rejection_reason", "Non précisé")
    url = payload.get("action_url")

    body_html = f"""
    <p style="color:#444;line-height:1.6;">
      ❌ Le devis <strong>{_h(ref)}</strong> a été <strong>refusé</strong>
      par <strong>{_h(org)}</strong>.
    </p>
    <p style="color:#888;font-size:14px;">
      Motif: <em>{_h(reason)}</em>
    </p>
    """
    body_text = (
        f"Le devis {ref} a été refusé par {org}.\n"
        f"Motif: {reason}\n"
    )
    return (
        _base_html("Devis Refusé", body_html, url, "Voir le devis"),
        _base_text("Devis Refusé", body_text, url),
    )


def compliance_expiring(payload: dict) -> tuple[str, str]:
    title = payload.get("item_title", "")
    req_type = payload.get("requirement_type", "")
    expiry = payload.get("expiry_date", "")
    days = payload.get("days_until_expiry", "")
    site = payload.get("site_name", "")
    url = payload.get("action_url")

    urgency_color = "#e44" if isinstance(days, int) and days <= 30 else "#e87000"
    urgency_label = "⛔ EXPIRÉ" if isinstance(days, int) and days < 0 else f"⚠ Expire dans {days} jours"

    body_html = f"""
    <p style="color:{urgency_color};font-weight:bold;font-size:16px;">{urgency_label}</p>
    <p style="color:#444;line-height:1.6;">
      Un document de conformité nécessite votre attention.
    </p>
    <table style="width:100%;border-collapse:collapse;margin:16px 0;">
      <tr><td style="padding:6px 0;color:#888;width:40%;">Document</td>
          <td style="padding:6px 0;color:#222;font-weight:bold;">{_h(title)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Type</td>
          <td style="padding:6px 0;color:#222;">{_h(req_type)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Date d'expiration</td>
          <td style="padding:6px 0;color:{urgency_color};font-weight:bold;">{_h(expiry)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Site</td>
          <td style="padding:6px 0;color:#222;">{_h(site)}</td></tr>
    </table>
    """
    body_text = (
        f"{urgency_label}\n"
        f"Document: {title}\n"
        f"Type: {req_type}\n"
        f"Expiration: {expiry}\n"
        f"Site: {site}\n"
        f"Veuillez renouveler ce document dès que possible.\n"
    )
    return (
        _base_html("Alerte Conformité", body_html, url, "Voir la conformité"),
        _base_text("Alerte Conformité", body_text, url),
    )


def low_stock(payload: dict) -> tuple[str, str]:
    product_name = payload.get("product_name", "")
    location_name = payload.get("location_name", "")
    current = payload.get("current_quantity", "")
    min_q = payload.get("min_quantity", "")
    reorder = payload.get("reorder_quantity", "")
    uom = payload.get("unit_of_measure", "pcs")
    url = payload.get("action_url")

    body_html = f"""
    <p style="color:#e87000;font-weight:bold;font-size:16px;">⚠ Stock Faible</p>
    <p style="color:#444;line-height:1.6;">
      Le stock d'un produit est en dessous du seuil minimum.
    </p>
    <table style="width:100%;border-collapse:collapse;margin:16px 0;">
      <tr><td style="padding:6px 0;color:#888;width:40%;">Produit</td>
          <td style="padding:6px 0;color:#222;font-weight:bold;">{_h(product_name)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Emplacement</td>
          <td style="padding:6px 0;color:#222;">{_h(location_name)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Stock actuel</td>
          <td style="padding:6px 0;color:#e87000;font-weight:bold;">{_h(current)} {_h(uom)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Minimum</td>
          <td style="padding:6px 0;color:#222;">{_h(min_q)} {_h(uom)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Quantité à commander</td>
          <td style="padding:6px 0;color:#222;">{_h(reorder)} {_h(uom)}</td></tr>
    </table>
    """
    body_text = (
        f"⚠ Stock Faible\n"
        f"Produit: {product_name}\n"
        f"Emplacement: {location_name}\n"
        f"Stock actuel: {current} {uom} (minimum: {min_q} {uom})\n"
        f"Quantité à commander: {reorder} {uom}\n"
    )
    return (
        _base_html("Alerte Stock Faible", body_html, url, "Voir l'inventaire"),
        _base_text("Alerte Stock Faible", body_text, url),
    )


def task_assigned(payload: dict) -> tuple[str, str]:
    assignee_name = payload.get("assignee_name", "")
    task_description = payload.get("task_description", "")
    entity_ref = payload.get("entity_reference", "")
    url = payload.get("action_url")

    body_html = f"""
    <p style="color:#444;line-height:1.6;">
      Une tâche vous a été assignée : <strong>{_h(task_description)}</strong>
    </p>
    <p style="color:#888;">Référence : {_h(entity_ref)}</p>
    """
    body_text = (
        f"Tâche assignée: {task_description}\n"
        f"Référence: {entity_ref}\n"
    )
    return (
        _base_html("Tâche Assignée", body_html, url, "Voir la tâche"),
        _base_text("Tâche Assignée", body_text, url),
    )


def welcome(payload: dict) -> tuple[str, str]:
    name = payload.get("full_name", "")
    org = payload.get("organization_name", "")
    url = payload.get("action_url")

    body_html = f"""
    <p style="color:#444;line-height:1.6;">
      Bienvenue sur <strong>IDS SupplyOS</strong>, {_h(name)} !
    </p>
    <p style="color:#444;line-height:1.6;">
      Vous avez été inscrit(e) au nom de <strong>{_h(org)}</strong>.
      Votre compte est maintenant actif.
    </p>
    <p style="color:#444;">Connectez-vous pour explorer le catalogue, soumettre des demandes de devis et suivre vos commandes.</p>
    """
    body_text = (
        f"Bienvenue sur IDS SupplyOS, {name}!\n"
        f"Organisation: {org}\n"
        f"Votre compte est actif. Connectez-vous dès maintenant.\n"
    )
    return (
        _base_html("Bienvenue sur IDS SupplyOS", body_html, url, "Se connecter"),
        _base_text("Bienvenue sur IDS SupplyOS", body_text, url),
    )


def order_confirmed(payload: dict) -> tuple[str, str]:
    ref = payload.get("reference_number", "N/A")
    total = payload.get("total", "")
    currency = payload.get("currency", "TND")
    url = payload.get("action_url")

    body_html = f"""
    <p style="color:#228833;font-weight:bold;font-size:16px;">✅ Commande Confirmée</p>
    <p style="color:#444;line-height:1.6;">
      Votre commande <strong>{_h(ref)}</strong> a été confirmée.
    </p>
    <table style="width:100%;border-collapse:collapse;margin:16px 0;">
      <tr><td style="padding:6px 0;color:#888;width:40%;">Référence</td>
          <td style="padding:6px 0;color:#222;font-weight:bold;">{_h(ref)}</td></tr>
      <tr><td style="padding:6px 0;color:#888;">Total</td>
          <td style="padding:6px 0;color:#222;">{_h(total)} {_h(currency)}</td></tr>
    </table>
    """
    body_text = (
        f"Commande confirmée: {ref}\n"
        f"Total: {total} {currency}\n"
        f"Nous traitons votre commande et vous informerons lors de l'expédition.\n"
    )
    return (
        _base_html("Commande Confirmée", body_html, url, "Suivre la commande"),
        _base_text("Commande Confirmée", body_text, url),
    )


def order_shipped(payload: dict) -> tuple[str, str]:
    ref = payload.get("reference_number", "N/A")
    tracking = payload.get("tracking_number", "")
    carrier = payload.get("carrier", "")
    url = payload.get("action_url")

    tracking_info = f"N° de suivi: {tracking} ({carrier})" if tracking else ""
    body_html = f"""
    <p style="color:#1a6bcc;font-weight:bold;font-size:16px;">🚚 Commande Expédiée</p>
    <p style="color:#444;line-height:1.6;">
      Votre commande <strong>{_h(ref)}</strong> a été expédiée.
    </p>
    {"<p style='color:#444;'>" + _h(tracking_info) + "</p>" if tracking_info else ""}
    """
    body_text = (
        f"Commande expédiée: {ref}\n"
        f"{tracking_info}\n"
    )
    return (
        _base_html("Commande Expédiée", body_html, url, "Suivre la livraison"),
        _base_text("Commande Expédiée", body_text, url),
    )


# ------------------------------------------------------------------ #
# Registry
# ------------------------------------------------------------------ #

TEMPLATE_REGISTRY: dict[str, Any] = {
    "rfq_submitted":           rfq_submitted,
    "rfq_assigned":            task_assigned,  # reuse task_assigned layout
    "quote_sent":              quote_sent,
    "quote_accepted":          quote_accepted,
    "quote_rejected":          quote_rejected,
    "quote_expiring":          quote_sent,     # same layout, different payload
    "compliance_expiring":     compliance_expiring,
    "compliance_expired":      compliance_expiring,
    "low_stock":               low_stock,
    "replenishment_generated": low_stock,      # similar layout
    "task_assigned":           task_assigned,
    "welcome":                 welcome,
    "order_confirmed":         order_confirmed,
    "order_shipped":           order_shipped,
}


def render_email(notification_type: str, payload: dict) -> tuple[str, str]:
    """
    Render email (html, text) for a notification type.
    Falls back to a generic template if the type has no dedicated template.
    Returns (html_body, text_body).
    """
    fn = TEMPLATE_REGISTRY.get(notification_type)
    if fn is None:
        title = payload.get("title", notification_type)
        body = payload.get("body", "")
        url = payload.get("action_url")
        html = _base_html(title, f"<p>{_h(body)}</p>", url)
        text = _base_text(title, body, url)
        return html, text
    return fn(payload)
