from django.conf import settings

import os

from django.db.models import Count, Q

from . import cart
from .models import Announcement, Category, PaymentMethod, Product
from .templatetags.shop_tags import fdj


def _asset_version():
    """Change dès que la feuille de style ou le script change : le navigateur recharge la bonne version."""
    base = settings.BASE_DIR / "static"
    try:
        return int(max(os.path.getmtime(base / "css" / "style.css"), os.path.getmtime(base / "js" / "app.js"),
                       os.path.getmtime(base / "js" / "assistant.js")))
    except OSError:
        return 1


def shop_globals(request):
    if request.path.startswith("/admin/"):
        return {}
    announcements = list(Announcement.objects.filter(is_active=True).select_related("product")[:20])
    ad_products = list(
        Product.objects.filter(is_active=True, category__is_active=True)
        .exclude(poster_static="", poster="")
        .prefetch_related("plans")
        .order_by("order")[:20]
    )
    promo_data = [
        {
            "name": p.name,
            "url": p.get_absolute_url(),
            "img": p.thumb_url,
            "price": f"dès {fdj(p.min_price)} FDJ" if p.min_price and not p.price_on_request else "Prix sur demande",
        }
        for p in ad_products
    ]
    return {
        "ASSET_V": _asset_version(),
        "cart_count": cart.count(request),
        "SHOP_NAME": settings.SHOP_NAME,
        "SHOP_ADMIN_WHATSAPP": settings.SHOP_ADMIN_WHATSAPP,
        "SHOP_PHONE_DISPLAY": settings.SHOP_PHONE_DISPLAY,
        "SHOP_SNAPCHAT": settings.SHOP_SNAPCHAT,
        "SHOP_EMAIL": settings.SHOP_EMAIL,
        "nav_categories": Category.objects.filter(is_active=True).annotate(n=Count("products", filter=Q(products__is_active=True))),
        "pay_methods": PaymentMethod.objects.filter(is_active=True),
        "announcements": announcements,
        "ad_products": ad_products,
        "promo_data": promo_data,
    }
