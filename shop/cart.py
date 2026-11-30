"""Panier du visiteur, gardé dans sa session.

Chaque ligne : une offre (plan), et pour les coques la couleur et le modèle d'iPhone.
Les prix ne sont jamais stockés ici : ils sont relus en base à chaque affichage,
pour que le total corresponde toujours aux prix du catalogue.
"""
from .models import IPHONE_MODEL_NAMES, Plan

KEY = "cart"
MAX_LINES = 30
MAX_QTY = 20


def _raw(request):
    data = request.session.get(KEY, [])
    return data if isinstance(data, list) else []


def _save(request, data):
    request.session[KEY] = data
    request.session.modified = True


def lines(request):
    """Les lignes du panier, résolues avec les produits et les prix actuels."""
    raw = _raw(request)
    ids = {r.get("plan") for r in raw}
    plans = {p.pk: p for p in Plan.objects.filter(pk__in=ids, is_active=True, product__is_active=True)
             .select_related("product", "product__category").prefetch_related("product__colors")}
    out = []
    for i, r in enumerate(raw):
        plan = plans.get(r.get("plan"))
        if not plan:
            continue
        product = plan.product
        color = next((c for c in product.active_colors if c.pk == r.get("color")), None)
        if product.active_colors and not color:
            continue
        qty = max(1, min(MAX_QTY, int(r.get("qty", 1))))
        out.append({
            "index": i, "plan": plan, "product": product, "color": color, "model": r.get("model", ""),
            "qty": qty, "unit": plan.price, "total": plan.price * qty,
            "image": color.thumb_url if color else product.thumb_url,
        })
    return out


def count(request):
    return sum(max(1, int(r.get("qty", 1))) for r in _raw(request))


def validate(plan, color, model):
    """Renvoie un message d'erreur, ou None si la ligne peut aller au panier."""
    product = plan.product
    if product.price_on_request:
        return "Ce produit est sur demande : écrivez-nous sur WhatsApp."
    if product.active_colors and not color:
        return "Choisissez une couleur."
    if product.needs_phone_model and model not in IPHONE_MODEL_NAMES:
        return "Choisissez le modèle de votre iPhone."
    return None


def add(request, plan, color=None, model=""):
    data = _raw(request)
    key = {"plan": plan.pk, "color": color.pk if color else None, "model": model if plan.product.needs_phone_model else ""}
    for r in data:
        if all(r.get(k) == v for k, v in key.items()):
            r["qty"] = min(MAX_QTY, int(r.get("qty", 1)) + 1)
            break
    else:
        if len(data) >= MAX_LINES:
            return False
        data.append({**key, "qty": 1})
    _save(request, data)
    return True


def update(request, index, action):
    data = _raw(request)
    if not 0 <= index < len(data):
        return
    if action == "plus":
        data[index]["qty"] = min(MAX_QTY, int(data[index].get("qty", 1)) + 1)
    elif action == "moins" and int(data[index].get("qty", 1)) > 1:
        data[index]["qty"] = int(data[index].get("qty", 1)) - 1
    elif action in ("moins", "retirer"):
        data.pop(index)
    _save(request, data)


def clear(request):
    _save(request, [])
