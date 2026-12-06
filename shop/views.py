import json
from itertools import zip_longest
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.conf import settings
from django.db.models import Count, Prefetch, Q, Sum
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET, require_POST

from . import assistant as assistant_ai
from . import cart, notifications
from .forms import CustomRequestForm, LoginForm, SignupForm, TrackForm
from .models import IPHONE_MODEL_NAMES, IPHONE_MODELS, Arrival, Category, CustomRequest, Order, OrderItem, PaymentMethod, Plan, Product
from .universes import BY_KEY as UNIVERSE_BY_KEY
from .universes import with_products as universes_with_products
from .utils import rate_limited

RATE_MSG = "Trop d'envois en peu de temps. Patientez quelques minutes ou écrivez-nous sur WhatsApp."

ACTIVE_PLANS = Prefetch("plans", queryset=Plan.objects.filter(is_active=True))


def _products():
    return (Product.objects.filter(is_active=True, category__is_active=True)
            .select_related("category").prefetch_related(ACTIVE_PLANS, "colors"))


def _pick_color(product, value):
    """La couleur choisie par le client (ou la première disponible)."""
    colors = product.active_colors
    if not colors:
        return None
    return next((c for c in colors if str(c.pk) == str(value)), colors[0])


def home(request):
    # intro animée : à la première visite (le navigateur s'en souvient), ou quand on la redemande
    force_welcome = request.session.pop("show_welcome", False)
    show_welcome = force_welcome or not request.session.get("welcomed")
    request.session["welcomed"] = True
    categories = Category.objects.filter(is_active=True).annotate(n=Count("products", filter=Q(products__is_active=True)))
    featured = _products().filter(is_featured=True)[:12]
    posters = list(_products().filter(category__slug="abonnements").exclude(poster_static="", poster="").order_by("order"))
    coques = _products().filter(category__slug="coques").exclude(poster_static="", poster="").order_by("order")
    cases = [p for p in coques if p.on_order]  # coques sur commande (plusieurs couleurs)
    stock = [p for p in coques if not p.on_order]  # coques en stock (un iPhone précis)
    # la vitrine : les abonnements en vedette, avec des coques glissées entre eux
    subs = ([p for p in posters if p.is_featured] + [p for p in posters if not p.is_featured])[:5]
    spotlight = subs[:2] + cases[:1] + subs[2:4] + stock[:1] + subs[4:5] + cases[1:2] + stock[1:2]
    # l'étagère animée : abonnements, coques sur commande et coques en stock mélangés
    shelf = [x for group in zip_longest(posters, cases, stock) for x in group if x]
    # les iPhone pour lesquels on a des coques en stock
    stock_models = [m for m in IPHONE_MODEL_NAMES if any(m in p.compatible_models for p in stock)]
    arrivals = list(Arrival.objects.filter(is_active=True))
    return render(
        request,
        "shop/home.html",
        {"categories": categories, "featured": featured, "show_welcome": show_welcome, "force_welcome": force_welcome, "spotlight": spotlight,
         "posters": posters, "cases": cases, "stock": stock, "stock_models": stock_models, "arrivals": arrivals, "shelf": shelf, "universes": universes_with_products(posters)},
    )


def soon(request):
    """Pour bientôt : tout ce qui va arriver."""
    arrivals = list(Arrival.objects.filter(is_active=True))
    for a in arrivals:
        a.wa = notifications.wa_link(
            settings.SHOP_ADMIN_WHATSAPP,
            f"Bonjour Hakimi Shop, je suis intéressé par « {a.title} ». Pouvez-vous me prévenir dès son arrivée ?\nMon téléphone : ",
        )
    return render(request, "shop/soon.html", {"arrivals": arrivals})


def welcome(request):
    """Rejoue l'animation de bienvenue."""
    request.session["show_welcome"] = True
    return redirect("shop:home")


def category(request, slug):
    cat = get_object_or_404(Category, slug=slug, is_active=True)
    products = _products().filter(category=cat)
    q = request.GET.get("q", "").strip()
    if q:
        products = products.filter(Q(name__icontains=q) | Q(tagline__icontains=q) | Q(description__icontains=q))
    universe = UNIVERSE_BY_KEY.get(request.GET.get("u", ""))
    if universe:
        products = products.filter(slug__in=universe["slugs"])
    sort = request.GET.get("tri", "")
    products = list(products)
    if sort in ("prix", "-prix"):
        # les produits « prix sur demande » restent à la fin
        priced = [p for p in products if p.min_price and not p.price_on_request]
        others = [p for p in products if p not in priced]
        priced.sort(key=lambda p: p.min_price, reverse=sort == "-prix")
        products = priced + others
    sorts = [("", "Populaires"), ("prix", "Prix croissant"), ("-prix", "Prix décroissant")]
    ctx = {"category": cat, "products": products, "q": q, "sort": sort, "sorts": sorts, "universe": universe}
    if cat.slug == "coques":
        ctx.update(_coques_context(request, products))
    return render(request, "shop/category.html", ctx)


def _coques_context(request, products):
    """Rubrique Coques : coques en stock / sur commande, et filtre « Mon iPhone »."""
    stock_all = [p for p in products if not p.on_order]
    order_all = [p for p in products if p.on_order]
    kind = request.GET.get("type", "")
    kind = kind if kind in ("stock", "commande") else ""
    iphone = request.GET.get("iphone", "")
    models_with_stock = [m for m in IPHONE_MODEL_NAMES if any(m in p.compatible_models for p in stock_all)]
    iphone = iphone if iphone in models_with_stock else ""
    stock = [p for p in stock_all if not iphone or iphone in p.compatible_models]
    keep = {k: v for k, v in (request.GET.items()) if k in ("q", "tri", "u") and v}

    def url(**kw):
        params = {**keep, **{k: v for k, v in {"type": kind, "iphone": iphone}.items() if v}}
        for k, v in kw.items():
            if v:
                params[k] = v
            else:
                params.pop(k, None)
        return "?" + urlencode(params) if params else request.path

    tabs = [
        {"label": "Tout", "count": len(stock_all) + len(order_all), "url": url(type=""), "on": not kind},
        {"label": "Disponibles", "count": len(stock_all), "url": url(type="stock"), "on": kind == "stock"},
        {"label": "Sur commande", "count": len(order_all), "url": url(type="commande", iphone=""), "on": kind == "commande"},
    ]
    chips = [{"name": m, "short": m.replace("iPhone ", ""), "url": url(iphone=m, type=kind if kind != "commande" else ""), "on": m == iphone,
              "count": sum(1 for p in stock_all if m in p.compatible_models)} for m in models_with_stock]
    return {
        "coques": True, "kind": kind, "iphone": iphone, "tabs": tabs, "model_chips": chips, "clear_iphone": url(iphone=""),
        "stock_list": [] if kind == "commande" else stock,
        "order_list": [] if (kind == "stock" or iphone) else order_all,
        "stock_count": len(stock_all),
        "keep": urlencode({k: v for k, v in {"type": kind, "iphone": iphone}.items() if v}),
    }


def search(request):
    q = request.GET.get("q", "").strip()
    products = _products().filter(Q(name__icontains=q) | Q(tagline__icontains=q)) if q else _products().none()
    return render(request, "shop/search.html", {"products": products, "q": q})


@require_GET
def suggest(request):
    """Résultats instantanés de la barre de recherche (JSON)."""
    q = request.GET.get("q", "").strip()
    if len(q) < 2:
        return JsonResponse({"results": []})
    items = _products().filter(Q(name__icontains=q) | Q(tagline__icontains=q))[:6]
    return JsonResponse(
        {
            "results": [
                {
                    "name": p.name,
                    "url": p.get_absolute_url(),
                    "img": p.thumb_url if p.poster_url else "",
                    "initial": p.initial,
                    "color": p.color,
                    "category": p.category.name,
                    "price": f"dès {p.min_price:,} FDJ".replace(",", "\u202f") if p.min_price and not p.price_on_request else "Prix sur demande",
                }
                for p in items
            ]
        }
    )


@require_POST
def assistant_chat(request):
    """Assistant du site : reçoit la conversation (JSON), renvoie la réponse."""
    if rate_limited(request, "assistant", limit=60, window=600):
        return JsonResponse({"reply": "Vous écrivez très vite ! Patientez une minute ou " + assistant_ai._wa_md("écrivez-nous sur WhatsApp") + ".",
                             "source": "limit"}, status=429)
    try:
        data = json.loads(request.body[:20000] or b"{}")
    except ValueError:
        return JsonResponse({"error": "Requête illisible."}, status=400)
    history = assistant_ai.clean_history(data.get("messages") if isinstance(data, dict) else None)
    if not history or history[-1]["role"] != "user":
        return JsonResponse({"error": "Message vide."}, status=400)
    reply, source = assistant_ai.answer(
        history, ai_allowed=lambda: not rate_limited(request, "assistant-ai", limit=settings.AI_PER_IP, window=600))
    return JsonResponse({"reply": reply, "source": source})


def product(request, slug):
    prod = get_object_or_404(_products(), slug=slug)
    plan_id = request.GET.get("plan", "")
    if plan_id.isdigit() and prod.plans.filter(pk=plan_id, is_active=True).exists():
        return redirect("shop:checkout_method", plan_id=int(plan_id))
    related = _products().filter(category=prod.category).exclude(pk=prod.pk).order_by("?")[:6]
    return render(request, "shop/product.html", {"product": prod, "related": related, "iphone_models": IPHONE_MODELS})


def checkout_method(request, plan_id):
    plan = get_object_or_404(Plan.objects.select_related("product", "product__category").prefetch_related("product__colors"), pk=plan_id, is_active=True, product__is_active=True)
    methods = PaymentMethod.objects.filter(is_active=True)
    color = _pick_color(plan.product, request.GET.get("couleur"))
    phone_model = request.GET.get("modele", "")
    if plan.product.needs_phone_model and phone_model not in plan.product.allowed_models:
        messages.error(request, "Choisissez d'abord le modèle de votre iPhone.")
        return redirect(plan.product.get_absolute_url() + "#modele")
    return render(request, "shop/checkout_method.html", {"plan": plan, "product": plan.product, "methods": methods,
                                                          "color": color, "phone_model": phone_model if plan.product.needs_phone_model else ""})


@require_POST
def checkout_send(request, plan_id, method_slug):
    """Le client choisit son moyen de paiement : la commande est enregistrée
    puis envoyée telle quelle sur le WhatsApp de Hakimi Shop. Le paiement se règle
    ensuite dans la conversation : rien n'est payé sur le site."""
    plan = get_object_or_404(Plan.objects.select_related("product", "product__category").prefetch_related("product__colors"), pk=plan_id, is_active=True, product__is_active=True)
    method = get_object_or_404(PaymentMethod, slug=method_slug, is_active=True)
    if rate_limited(request, "order", limit=15):
        messages.error(request, RATE_MSG)
        return redirect("shop:checkout_method", plan_id=plan.id)
    phone_model = request.POST.get("modele", "")
    if plan.product.needs_phone_model and phone_model not in plan.product.allowed_models:
        messages.error(request, "Choisissez d'abord le modèle de votre iPhone.")
        return redirect(plan.product.get_absolute_url() + "#modele")
    user = request.user if request.user.is_authenticated else None
    color = _pick_color(plan.product, request.POST.get("couleur"))
    order = Order.objects.create(
        user=user,
        product=plan.product,
        plan=plan,
        product_name=plan.product.name,
        plan_label=f"{plan.label} ({plan.get_period_display()})",
        amount=plan.price,
        color=color.name if color else "",
        phone_model=phone_model if plan.product.needs_phone_model else "",
        payment_method=method,
        paid_to_number=method.merchant_number,
        customer_name=(user.get_full_name() or user.first_name) if user else "",
        customer_email=user.email if user else "",
    )
    notifications.notify_new_order(order, notifications.site_base(request))
    mine = request.session.get("my_orders", [])
    request.session["my_orders"] = ([order.reference] + mine)[:30]
    request.session["just_ordered"] = order.reference
    return redirect(order.get_absolute_url())


# ------------------------------------------------------------------ panier
def _wants_json(request):
    return request.headers.get("x-requested-with") == "fetch" or "application/json" in request.headers.get("accept", "")


@require_POST
def cart_add(request):
    """Ajoute une offre au panier (avec couleur et modèle d'iPhone pour les coques)."""
    plan_id = request.POST.get("plan", "")
    plan = get_object_or_404(Plan.objects.select_related("product", "product__category").prefetch_related("product__colors"),
                             pk=int(plan_id) if plan_id.isdigit() else 0, is_active=True, product__is_active=True)
    color = _pick_color(plan.product, request.POST.get("couleur"))
    model = request.POST.get("modele", "")
    error = cart.validate(plan, color, model) or (None if cart.add(request, plan, color, model) else "Votre panier est plein.")
    if _wants_json(request):
        if error:
            return JsonResponse({"ok": False, "error": error}, status=400)
        return JsonResponse({"ok": True, "count": cart.count(request), "name": plan.product.name})
    if error:
        messages.error(request, error)
        return redirect(plan.product.get_absolute_url())
    messages.success(request, f"{plan.product.name} ajouté au panier.")
    return redirect("shop:cart")


def cart_view(request):
    items = cart.lines(request)
    return render(request, "shop/cart.html", {
        "items": items, "total": sum(i["total"] for i in items), "count": sum(i["qty"] for i in items),
        "methods": PaymentMethod.objects.filter(is_active=True),
    })


@require_POST
def cart_update(request):
    index = request.POST.get("ligne", "")
    if index.isdigit():
        cart.update(request, int(index), request.POST.get("action", ""))
    return redirect("shop:cart")


@require_POST
def cart_checkout(request, method_slug):
    """Le client touche son moyen de paiement : tout le panier part sur WhatsApp."""
    method = get_object_or_404(PaymentMethod, slug=method_slug, is_active=True)
    items = cart.lines(request)
    if not items:
        messages.error(request, "Votre panier est vide.")
        return redirect("shop:cart")
    if rate_limited(request, "order", limit=15):
        messages.error(request, RATE_MSG)
        return redirect("shop:cart")
    user = request.user if request.user.is_authenticated else None
    first = items[0]
    count = sum(i["qty"] for i in items)
    single = len(items) == 1
    order = Order.objects.create(
        user=user,
        product=first["product"] if single else None,
        plan=first["plan"] if single else None,
        product_name=first["product"].name if single else f"Panier de {count} articles",
        plan_label=(f"{first['plan'].label} ({first['plan'].get_period_display()})" if single
                    else ", ".join(i["product"].name for i in items))[:120],
        amount=sum(i["total"] for i in items),
        color=first["color"].name if single and first["color"] else "",
        phone_model=first["model"] if single else "",
        payment_method=method,
        paid_to_number=method.merchant_number,
        customer_name=(user.get_full_name() or user.first_name) if user else "",
        customer_email=user.email if user else "",
    )
    OrderItem.objects.bulk_create([
        OrderItem(order=order, product=i["product"], plan=i["plan"], product_name=i["product"].name,
                  plan_label=f"{i['plan'].label} ({i['plan'].get_period_display()})",
                  color=i["color"].name if i["color"] else "", phone_model=i["model"],
                  unit_price=i["unit"], quantity=i["qty"])
        for i in items
    ])
    cart.clear(request)
    notifications.notify_new_order(order, notifications.site_base(request))
    mine = request.session.get("my_orders", [])
    request.session["my_orders"] = ([order.reference] + mine)[:30]
    request.session["just_ordered"] = order.reference
    return redirect(order.get_absolute_url())


def _can_see_order(request, order):
    return (
        request.user.is_staff
        or (request.user.is_authenticated and order.user_id == request.user.id)
        or order.reference in request.session.get("my_orders", [])
    )


def order_done(request, reference):
    order = get_object_or_404(Order.objects.select_related("payment_method", "product"), reference=reference)
    if not _can_see_order(request, order):
        messages.info(request, "Entrez votre numéro pour voir cette commande.")
        return redirect(reverse("shop:track") + f"?reference={reference}")
    just = request.session.pop("just_ordered", None) == reference
    base = notifications.site_base(request)
    return render(
        request,
        "shop/order_done.html",
        {
            "order": order,
            "just_ordered": just,
            "admin_wa": notifications.admin_wa_link(order, base),
            "admin_message": notifications.order_message_for_admin(order, base),
        },
    )


@require_GET
def order_status(request, reference):
    """Statut en JSON : la page de confirmation se met à jour toute seule."""
    order = get_object_or_404(Order, reference=reference)
    if not _can_see_order(request, order):
        raise Http404
    return JsonResponse(
        {
            "status": order.status,
            "label": order.get_status_display(),
            "step": order.status_step,
            "note": order.admin_note if order.status != "pending" else "",
        }
    )


def track(request):
    form = TrackForm(request.POST or None, initial={"reference": request.GET.get("reference", "")})
    if request.method == "POST" and form.is_valid():
        ref = form.cleaned_data["reference"].strip().upper()
        digits = "".join(c for c in form.cleaned_data["phone"] if c.isdigit())[-8:]
        order = Order.objects.filter(reference=ref).first()
        phone_ok = order and (order.phone_digits.endswith(digits) if order.customer_phone else True)
        if order and digits and phone_ok:
            mine = request.session.get("my_orders", [])
            if ref not in mine:
                request.session["my_orders"] = ([ref] + mine)[:30]
            return redirect(order.get_absolute_url())
        messages.error(request, "Aucune commande ne correspond à cette référence et ce numéro.")
    return render(request, "shop/track.html", {"form": form})


def my_orders(request):
    refs = request.session.get("my_orders", [])
    q = Q(reference__in=refs)
    if request.user.is_authenticated:
        q |= Q(user=request.user)
    orders = Order.objects.filter(q).select_related("payment_method", "product") if (refs or request.user.is_authenticated) else []
    return render(request, "shop/my_orders.html", {"orders": orders})


def custom_request(request):
    form = CustomRequestForm(request.POST or None, request.FILES or None, initial={"app_name": request.GET.get("app", "")})
    if request.method == "POST" and form.is_valid() and rate_limited(request, "request", limit=6):
        form.add_error(None, RATE_MSG)
    elif request.method == "POST" and form.is_valid():
        req = form.save()
        notifications.notify_new_request(req)
        messages.success(request, "Demande envoyée ! On vous répond très vite sur WhatsApp avec le meilleur prix.")
        return redirect("shop:custom_request")
    return render(request, "shop/custom_request.html", {"form": form})


# ---------------------------------------------------------------- comptes
def signup(request):
    if request.user.is_authenticated:
        return redirect("shop:home")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        request.session["show_welcome"] = True
        messages.success(request, f"Bienvenue {user.first_name} ! Votre compte est créé.")
        return redirect("shop:home")
    return render(request, "shop/auth.html", {"form": form, "mode": "signup"})


class ShopLoginView(LoginView):
    template_name = "shop/auth.html"
    authentication_form = LoginForm
    extra_context = {"mode": "login"}

    def form_valid(self, form):
        resp = super().form_valid(form)
        self.request.session["show_welcome"] = True
        return resp


@require_POST
def logout_view(request):
    logout(request)
    return redirect("shop:home")


# ---------------------------------------------------------------- gestion (admin)
@staff_member_required
def manage(request):
    status = request.GET.get("status", "pending")
    orders = Order.objects.select_related("payment_method", "product")
    if status != "all":
        orders = orders.filter(status=status)
    q = request.GET.get("q", "").strip()
    if q:
        orders = orders.filter(
            Q(reference__icontains=q) | Q(customer_name__icontains=q) | Q(customer_phone__icontains=q) | Q(product_name__icontains=q)
        )
    stats = {
        "pending": Order.objects.filter(status="pending").count(),
        "confirmed": Order.objects.filter(status="confirmed").count(),
        "delivered": Order.objects.filter(status="delivered").count(),
        "revenue": Order.objects.filter(status__in=["confirmed", "delivered"]).aggregate(s=Sum("amount"))["s"] or 0,
        "requests": CustomRequest.objects.filter(handled=False).count(),
    }
    return render(
        request,
        "shop/manage.html",
        {"orders": orders[:200], "status": status, "q": q, "stats": stats, "statuses": Order.STATUSES},
    )


@staff_member_required
def manage_order(request, reference):
    order = get_object_or_404(Order.objects.select_related("payment_method", "product", "user"), reference=reference)
    if request.method == "POST":
        new_status = request.POST.get("status")
        if new_status in dict(Order.STATUSES):
            order.status = new_status
        order.admin_note = request.POST.get("admin_note", order.admin_note)
        order.save()
        messages.success(request, f"Commande {order.reference} mise à jour : {order.get_status_display()}.")
        if request.POST.get("notify") == "1":
            return redirect(notifications.client_wa_link(order))
        return redirect("shop:manage_order", reference=order.reference)
    return render(
        request,
        "shop/manage_order.html",
        {"order": order, "client_wa": notifications.client_wa_link(order), "statuses": Order.STATUSES},
    )


@staff_member_required
def private_file(request, kind, pk):
    """Sert une capture de paiement / photo client, uniquement à l'admin."""
    if kind == "commande":
        f = get_object_or_404(Order, pk=pk).screenshot
    elif kind == "demande":
        f = get_object_or_404(CustomRequest, pk=pk).photo
    else:
        raise Http404
    if not f:
        raise Http404
    try:
        return FileResponse(f.open("rb"), content_type="image/jpeg")
    except FileNotFoundError:
        raise Http404


@staff_member_required
@cache_control(no_store=True)
def manage_pulse(request):
    """Petit point d'API interrogé par /gestion pour signaler les nouvelles commandes."""
    latest = Order.objects.order_by("-id").values_list("id", flat=True).first() or 0
    return JsonResponse({"pending": Order.objects.filter(status="pending").count(), "latest": latest})


def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /gestion/",
        "Disallow: /commander/",
        "Disallow: /commande/",
        f"Sitemap: {request.build_absolute_uri(reverse('sitemap'))}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")
