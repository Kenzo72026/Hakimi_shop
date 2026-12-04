"""Messages WhatsApp envoyés à l'admin et au client.

Deux mécanismes complémentaires :
1. Lien « wa.me » (toujours disponible, ne demande aucune clé) : affiché au client
   après sa commande pour qu'il l'envoie en un clic à l'admin, et à l'admin dans
   le tableau de gestion pour répondre au client.
2. Envoi automatique côté serveur (optionnel) via CallMeBot ou WhatsApp Cloud API,
   si les variables d'environnement correspondantes sont renseignées.
"""
import json
import logging
import threading
import urllib.parse
import urllib.request

from django.conf import settings
from django.urls import reverse
from django.utils import timezone

log = logging.getLogger("shop")


def fdj(n):
    return f"{n:,}".replace(",", " ") + " FDJ"


def site_base(request=None):
    """Adresse du site pour les liens du message (réglage SHOP_PUBLIC_URL, sinon l'adresse de la requête)."""
    if settings.SHOP_PUBLIC_URL:
        return settings.SHOP_PUBLIC_URL.rstrip("/")
    if request is not None:
        return request.build_absolute_uri("/").rstrip("/")
    return ""


def _stock_tag(it):
    """Pour les coques : précise si l'article est disponible ou à commander."""
    if it.product and it.product.needs_phone_model:
        return " (sur commande)" if it.product.on_order else " (disponible)"
    return ""


NUMS = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]


def order_message_for_admin(order, base=None):
    """La commande complète, envoyée par le client sur le WhatsApp de Hakimi Shop.

    Le message est écrit par le client : il ne contient aucun lien vers l'espace
    de gestion (la référence suffit pour retrouver la commande)."""
    when = timezone.localtime(order.created_at) if order.created_at else timezone.localtime()
    method = order.payment_method.name if order.payment_method else "-"
    lines = ["Bonjour Hakimi Shop 👋", "Je souhaite passer cette commande :", ""]
    items = order.lines
    if order.is_multi:
        for i, it in enumerate(items):
            num = NUMS[i] if i < len(NUMS) else f"{i + 1}."
            qty = f" × {it.quantity}" if it.quantity > 1 else ""
            lines.append(f"{num} *{it.product_name}*{qty}")
            lines.append(f"      {it.details}{_stock_tag(it)} : {fdj(it.total)}")
        lines += ["", f"🛍️ Articles : {order.item_count}", f"💰 Total : *{fdj(order.amount)}*"]
    else:
        it = items[0]
        if it.product and it.product.category_id:
            lines.append(f"🗂️ Rubrique : {it.product.category.name}")
        lines += [f"🛒 Produit : *{it.product_name}*", f"📦 Offre : {it.plan_label}"]
        if it.phone_model:
            lines.append(f"📱 Modèle : *{it.phone_model}*")
        if it.color:
            lines.append(f"🎨 Couleur : *{it.color}*")
        if it.product and it.product.needs_phone_model:
            lines.append(f"🚚 Disponibilité : *{'Sur commande' if it.product.on_order else 'Disponible'}*")
        lines.append(f"💰 Prix : *{fdj(order.amount)}*")
    lines += [
        f"💳 Je paie avec : *{method}*",
        "",
        f"🔖 Référence : *{order.reference}*",
        f"📅 Date : {when:%d/%m/%Y à %H:%M}",
    ]
    if order.customer_name:
        lines.append(f"👤 Nom : {order.customer_name}")
    if order.customer_phone:
        lines.append(f"📱 Téléphone : {order.customer_phone}")
    if order.customer_email:
        lines.append(f"✉️ E-mail : {order.customer_email}")
    if order.note:
        lines.append(f"📝 Précisions : {order.note}")
    lines += ["", f"Merci de m'indiquer comment payer avec {method}."]
    return "\n".join(lines)


def order_message_for_client(order):
    status_lines = {
        "pending": "Nous avons bien reçu votre commande, elle est en cours de vérification.",
        "confirmed": "✅ Votre paiement est confirmé ! Votre abonnement est en cours d'activation.",
        "delivered": "🎉 Votre commande est livrée / activée. Merci pour votre confiance !",
        "rejected": "❌ Nous n'avons pas pu valider votre paiement. Contactez-nous pour régler cela.",
    }
    return (
        f"Bonjour {order.customer_name} 👋\n"
        f"Ici *Hakimi Shop* au sujet de votre commande *{order.reference}* "
        f"({order.product_name} — {order.plan_label}, {fdj(order.amount)}).\n\n"
        f"{status_lines.get(order.status, '')}"
    )


def wa_link(phone_digits, text):
    return f"https://wa.me/{phone_digits}?text={urllib.parse.quote(text)}"


def admin_wa_link(order, base=None):
    return wa_link(settings.SHOP_ADMIN_WHATSAPP, order_message_for_admin(order, base))


def client_wa_link(order):
    return wa_link(order.phone_digits, order_message_for_client(order))


def _send_callmebot(text):
    url = "https://api.callmebot.com/whatsapp.php?" + urllib.parse.urlencode(
        {"phone": "+" + settings.SHOP_ADMIN_WHATSAPP, "text": text, "apikey": settings.CALLMEBOT_APIKEY}
    )
    with urllib.request.urlopen(url, timeout=15) as r:
        r.read()


def _send_cloud_api(text):
    url = f"https://graph.facebook.com/v20.0/{settings.WHATSAPP_CLOUD_PHONE_ID}/messages"
    body = json.dumps(
        {
            "messaging_product": "whatsapp",
            "to": settings.SHOP_ADMIN_WHATSAPP,
            "type": "text",
            "text": {"body": text},
        }
    ).encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Authorization": f"Bearer {settings.WHATSAPP_CLOUD_TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        r.read()


def notify_admin_async(text):
    """Envoie la notification en arrière-plan sans jamais bloquer le client."""

    def run():
        try:
            if settings.WHATSAPP_CLOUD_TOKEN and settings.WHATSAPP_CLOUD_PHONE_ID:
                _send_cloud_api(text)
            elif settings.CALLMEBOT_APIKEY:
                _send_callmebot(text)
            else:
                return
            log.info("Notification WhatsApp envoyée à l'admin")
        except Exception:  # noqa: BLE001
            log.exception("Échec de l'envoi WhatsApp automatique")

    threading.Thread(target=run, daemon=True).start()


def notify_new_order(order, base=None):
    notify_admin_async(order_message_for_admin(order, base))


def notify_new_request(req):
    notify_admin_async(
        "💡 *Demande spéciale — Hakimi Shop*\n"
        f"Produit : {req.app_name}\nClient : {req.name}\nTéléphone : {req.phone}\n"
        f"Message : {req.message or '-'}"
    )
