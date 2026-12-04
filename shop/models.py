import secrets
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.templatetags.static import static
from django.urls import reverse


def private_storage():
    """Stockage hors du dossier public : les captures de paiement ne sont jamais
    servies directement, seulement via une vue réservée à l'admin."""
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


def upload_payment(instance, filename):
    # nom aléatoire : impossible à deviner, et sans les données du nom d'origine
    return f"paiements/{uuid.uuid4().hex}.jpg"


def upload_request(instance, filename):
    return f"demandes/{uuid.uuid4().hex}.jpg"

# Modèles d'iPhone proposés pour les coques (du plus récent au plus ancien)
IPHONE_MODELS = [
    ("iPhone 18", ["iPhone 18 Pro Max", "iPhone 18 Pro", "iPhone 18"]),
    ("iPhone 17", ["iPhone 17 Pro Max", "iPhone 17 Pro", "iPhone Air", "iPhone 17"]),
    ("iPhone 16", ["iPhone 16 Pro Max", "iPhone 16 Pro", "iPhone 16 Plus", "iPhone 16", "iPhone 16e"]),
    ("iPhone 15", ["iPhone 15 Pro Max", "iPhone 15 Pro", "iPhone 15 Plus", "iPhone 15"]),
    ("iPhone 14", ["iPhone 14 Pro Max", "iPhone 14 Pro", "iPhone 14 Plus", "iPhone 14"]),
    ("iPhone 13", ["iPhone 13 Pro Max", "iPhone 13 Pro", "iPhone 13", "iPhone 13 mini"]),
    ("iPhone 12", ["iPhone 12 Pro Max", "iPhone 12 Pro", "iPhone 12", "iPhone 12 mini"]),
    ("iPhone 11", ["iPhone 11 Pro Max", "iPhone 11 Pro", "iPhone 11"]),
    ("iPhone X et XS", ["iPhone XS Max", "iPhone XS", "iPhone XR", "iPhone X"]),
    ("iPhone SE, 8 et 7", ["iPhone SE (2022)", "iPhone SE (2020)", "iPhone 8 Plus", "iPhone 8", "iPhone 7 Plus", "iPhone 7"]),
]
IPHONE_MODEL_NAMES = [m for _, group in IPHONE_MODELS for m in group]

PERIOD_MONTHS = {"mois": 1, "2mois": 2, "3mois": 3, "6mois": 6, "an": 12}


class Category(models.Model):
    """Les grandes rubriques : Abonnements, Coques, Appareils mobiles."""

    name = models.CharField("Nom", max_length=80)
    slug = models.SlugField(unique=True)
    tagline = models.CharField("Accroche", max_length=160, blank=True)
    description = models.TextField(blank=True)
    icon = models.CharField("Icône (emoji)", max_length=8, default="✨")
    cover = models.ImageField("Image de couverture", upload_to="categories/", blank=True)
    cover_static = models.CharField("Image statique", max_length=200, blank=True)
    color_from = models.CharField("Couleur 1", max_length=9, default="#1d4ed8")
    color_to = models.CharField("Couleur 2", max_length=9, default="#f5c542")
    order = models.PositiveIntegerField("Ordre", default=0)
    is_active = models.BooleanField("Active", default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Rubrique"

    def __str__(self):
        return self.name

    @property
    def cover_url(self):
        if self.cover:
            return self.cover.url
        return static(self.cover_static) if self.cover_static else ""

    def get_absolute_url(self):
        return reverse("shop:category", args=[self.slug])


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="products", verbose_name="Rubrique")
    name = models.CharField("Nom", max_length=120)
    slug = models.SlugField(unique=True)
    tagline = models.CharField("Accroche", max_length=180, blank=True)
    description = models.TextField(blank=True)
    features = models.TextField("Avantages (un par ligne)", blank=True)
    icon = models.CharField("Icône (emoji/lettre)", max_length=8, blank=True)
    poster = models.ImageField("Affiche", upload_to="products/", blank=True)
    poster_static = models.CharField("Affiche statique", max_length=200, blank=True)
    poster2 = models.ImageField("Affiche promo", upload_to="products/", blank=True)
    poster2_static = models.CharField("Affiche promo statique", max_length=200, blank=True)
    color = models.CharField("Couleur principale", max_length=9, default="#3b82f6")
    color2 = models.CharField("Couleur secondaire", max_length=9, default="#0b1020")
    badge = models.CharField("Badge", max_length=30, blank=True, help_text="ex: Populaire, Promo, Nouveau")
    promo_text = models.CharField("Texte promo", max_length=220, blank=True)
    price_on_request = models.BooleanField("Prix sur demande", default=False)
    on_order = models.BooleanField("Sur commande", default=False, help_text="Article commandé pour le client (délai de livraison)")
    phone_models = models.TextField("iPhone compatibles", blank=True,
                                    help_text="Coques disponibles : un modèle par ligne (ex. iPhone 16 Pro). Vide = tous les iPhone.")
    is_featured = models.BooleanField("En vedette", default=False)
    is_active = models.BooleanField("Actif", default=True)
    order = models.PositiveIntegerField("Ordre", default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Produit"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("shop:product", args=[self.slug])

    @property
    def poster_url(self):
        if self.poster:
            return self.poster.url
        return static(self.poster_static) if self.poster_static else ""

    def _variant(self, folder, suffix=""):
        """Déclinaisons générées par `optimize_images` (vignettes 1x/2x, HD)."""
        if self.poster:
            return self.poster.url
        if self.poster_static.startswith("img/coques/"):
            # photos de coques : grande image + vignette « -sm »
            return static(self.poster_static.replace(".webp", "-sm.webp")) if folder == "thumbs" and not suffix else self.poster_url
        if self.poster_static.startswith("img/posters/"):
            stem = self.poster_static.rsplit("/", 1)[1].rsplit(".", 1)[0]
            return static(f"img/{folder}/{stem}{suffix}.webp")
        return self.poster_url

    @property
    def thumb_url(self):
        return self._variant("thumbs")

    @property
    def thumb2x_url(self):
        return self._variant("thumbs", "@2x")

    @property
    def hd_url(self):
        return self._variant("hd")

    @property
    def poster2_hd_url(self):
        if self.poster2_static.startswith("img/posters/"):
            stem = self.poster2_static.rsplit("/", 1)[1].rsplit(".", 1)[0]
            return static(f"img/hd/{stem}.webp")
        return self.poster2_url

    @property
    def vt_name(self):
        """Nom de transition partagé entre la carte et la page produit."""
        return "p-" + self.slug

    @property
    def poster2_url(self):
        if self.poster2:
            return self.poster2.url
        return static(self.poster2_static) if self.poster2_static else ""

    @property
    def feature_list(self):
        return [f.strip() for f in self.features.splitlines() if f.strip()]

    @property
    def compatible_models(self):
        """Les iPhone pour lesquels cette coque existe (liste vide = tous)."""
        return [m.strip() for m in self.phone_models.splitlines() if m.strip()]

    @property
    def allowed_models(self):
        return self.compatible_models or IPHONE_MODEL_NAMES

    @property
    def in_stock(self):
        """Coque déjà disponible (par opposition à une coque commandée pour le client)."""
        return self.category.slug == "coques" and not self.on_order

    @property
    def needs_phone_model(self):
        """Les coques sont faites pour un modèle précis d'iPhone."""
        return self.category.slug == "coques"

    @property
    def active_colors(self):
        return [c for c in self.colors.all() if c.is_active]

    @property
    def active_plans(self):
        return [p for p in self.plans.all() if p.is_active]

    @property
    def min_price(self):
        prices = [p.price for p in self.active_plans]
        return min(prices) if prices else None

    @property
    def initial(self):
        return self.icon or self.name[:1].upper()


class ProductColor(models.Model):
    """Une couleur d'un produit (coques) : le client la choisit, la photo change."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="colors", verbose_name="Produit")
    name = models.CharField("Couleur", max_length=60)
    hex = models.CharField("Teinte", max_length=9, default="#cccccc")
    hex2 = models.CharField("Seconde teinte", max_length=9, blank=True, help_text="Pour les coques bicolores")
    image = models.ImageField("Photo", upload_to="couleurs/", blank=True)
    image_static = models.CharField("Photo statique", max_length=200, blank=True)
    is_active = models.BooleanField("Disponible", default=True)
    order = models.PositiveIntegerField("Ordre", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Couleur"

    def __str__(self):
        return f"{self.product.name} — {self.name}"

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        return static(self.image_static) if self.image_static else ""

    @property
    def thumb_url(self):
        if self.image:
            return self.image.url
        return static(self.image_static.replace(".webp", "-sm.webp")) if self.image_static else ""

    @property
    def swatch(self):
        """Fond CSS de la pastille (deux teintes pour les bicolores)."""
        if self.hex2:
            return f"linear-gradient(135deg, {self.hex} 0 50%, {self.hex2} 50% 100%)"
        return self.hex


class Plan(models.Model):
    PERIODS = [
        ("mois", "par mois"),
        ("2mois", "pour 2 mois"),
        ("3mois", "pour 3 mois"),
        ("6mois", "pour 6 mois"),
        ("an", "par an"),
        ("unique", "paiement unique"),
    ]
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="plans", verbose_name="Produit")
    label = models.CharField("Nom de l'offre", max_length=80, help_text="ex: Mensuel, Annuel, Compte Duo, 200 Go")
    period = models.CharField("Période", max_length=10, choices=PERIODS, default="mois")
    price = models.PositiveIntegerField("Prix (FDJ)")
    old_price = models.PositiveIntegerField("Ancien prix", null=True, blank=True)
    details = models.TextField("Détails (un par ligne)", blank=True)
    highlight = models.BooleanField("Mettre en avant", default=False)
    is_active = models.BooleanField("Active", default=True)
    order = models.PositiveIntegerField("Ordre", default=0)

    class Meta:
        ordering = ["order", "price"]
        verbose_name = "Offre / Tarif"
        verbose_name_plural = "Offres / Tarifs"

    def __str__(self):
        return f"{self.product.name} — {self.label} ({self.price} FDJ {self.get_period_display()})"

    @property
    def detail_list(self):
        return [d.strip() for d in self.details.splitlines() if d.strip()]

    @property
    def months(self):
        return PERIOD_MONTHS.get(self.period)

    @property
    def per_month(self):
        """Prix ramené au mois, affiché seulement pour les durées > 1 mois."""
        if self.months and self.months > 1:
            return round(self.price / self.months)
        return None

    @property
    def savings(self):
        """% économisé par rapport à l'offre plus courte du même produit.
        Calculé uniquement quand le produit a exactement deux durées différentes
        (ex. mensuel / annuel), pour ne pas comparer des forfaits différents."""
        plans = [p for p in self.product.plans.all() if p.is_active and p.months]
        if len(plans) != 2 or plans[0].months == plans[1].months:
            return None
        short = min(plans, key=lambda p: p.months)
        if short.pk == self.pk:
            return None
        pct = round(100 * (1 - (self.price / self.months) / (short.price / short.months)))
        return pct if pct >= 5 else None

    @property
    def period_short(self):
        return {"mois": "/ mois", "2mois": "/ 2 mois", "3mois": "/ 3 mois", "6mois": "/ 6 mois", "an": "/ an", "unique": ""}[
            self.period
        ]


class PaymentMethod(models.Model):
    name = models.CharField("Nom", max_length=60)
    slug = models.SlugField(unique=True)
    subtitle = models.CharField("Sous-titre", max_length=80, blank=True)
    logo = models.ImageField(upload_to="payments/", blank=True)
    logo_static = models.CharField(max_length=200, blank=True)
    merchant_number = models.CharField("Numéro où envoyer l'argent", max_length=40)
    account_name = models.CharField("Nom du compte", max_length=80, blank=True)
    instructions = models.TextField("Instructions", blank=True)
    color = models.CharField("Couleur", max_length=9, default="#22c55e")
    is_active = models.BooleanField("Actif", default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Moyen de paiement"
        verbose_name_plural = "Moyens de paiement"

    def __str__(self):
        return self.name

    @property
    def logo_url(self):
        if self.logo:
            return self.logo.url
        return static(self.logo_static) if self.logo_static else ""


def _make_reference():
    return "HK-" + secrets.token_hex(3).upper()


class Order(models.Model):
    STATUS_PENDING = "pending"
    STATUS_CONFIRMED = "confirmed"
    STATUS_DELIVERED = "delivered"
    STATUS_REJECTED = "rejected"
    STATUSES = [
        (STATUS_PENDING, "En attente de vérification"),
        (STATUS_CONFIRMED, "Paiement confirmé"),
        (STATUS_DELIVERED, "Livrée / activée"),
        (STATUS_REJECTED, "Refusée"),
    ]

    reference = models.CharField("Référence", max_length=12, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="orders")
    product = models.ForeignKey(Product, null=True, on_delete=models.SET_NULL, related_name="orders", verbose_name="Produit")
    plan = models.ForeignKey(Plan, null=True, on_delete=models.SET_NULL, related_name="orders", verbose_name="Offre")
    product_name = models.CharField("Produit", max_length=120)
    plan_label = models.CharField("Offre", max_length=120)
    amount = models.PositiveIntegerField("Montant (FDJ)")
    payment_method = models.ForeignKey(PaymentMethod, null=True, on_delete=models.SET_NULL, related_name="orders", verbose_name="Paiement")
    paid_to_number = models.CharField("Envoyé au numéro", max_length=40, blank=True)
    customer_name = models.CharField("Nom du client", max_length=120, blank=True)
    customer_phone = models.CharField("Téléphone du client", max_length=30, blank=True)
    customer_email = models.EmailField("E-mail du client", blank=True)
    sender_number = models.CharField("Numéro qui a payé", max_length=30, blank=True)
    transaction_id = models.CharField("ID de transaction", max_length=80, blank=True)
    screenshot = models.ImageField("Capture de la transaction", upload_to=upload_payment, storage=private_storage, blank=True)
    color = models.CharField("Couleur choisie", max_length=60, blank=True)
    phone_model = models.CharField("Modèle de téléphone", max_length=40, blank=True)
    note = models.TextField("Message du client", blank=True)
    status = models.CharField("Statut", max_length=12, choices=STATUSES, default=STATUS_PENDING)
    admin_note = models.TextField("Note admin / identifiants à transmettre", blank=True)
    created_at = models.DateTimeField("Créée le", auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Commande"

    def __str__(self):
        return f"{self.reference} — {self.product_name}"

    def save(self, *args, **kwargs):
        if not self.reference:
            ref = _make_reference()
            while Order.objects.filter(reference=ref).exists():
                ref = _make_reference()
            self.reference = ref
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("shop:order_done", args=[self.reference])

    @property
    def screenshot_url(self):
        return reverse("shop:private_file", args=["commande", self.pk]) if self.screenshot else ""

    @property
    def status_step(self):
        return {"pending": 1, "confirmed": 2, "delivered": 3, "rejected": 0}[self.status]

    @property
    def phone_digits(self):
        digits = "".join(c for c in self.customer_phone if c.isdigit())
        if len(digits) == 8:  # numéro djiboutien sans indicatif
            digits = "253" + digits
        return digits

    @property
    def lines(self):
        """Les articles de la commande (panier), ou l'article unique des commandes directes."""
        items = list(self.items.all()) if self.pk else []
        if items:
            return items
        return [OrderItem(product=self.product, product_name=self.product_name, plan_label=self.plan_label,
                          color=self.color, phone_model=self.phone_model, unit_price=self.amount, quantity=1)]

    @property
    def is_multi(self):
        return len(self.lines) > 1 or self.lines[0].quantity > 1

    @property
    def item_count(self):
        return sum(line.quantity for line in self.lines)


class OrderItem(models.Model):
    """Un article du panier, figé au moment de la commande."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items", verbose_name="Commande")
    product = models.ForeignKey(Product, null=True, on_delete=models.SET_NULL, related_name="+", verbose_name="Produit")
    plan = models.ForeignKey(Plan, null=True, on_delete=models.SET_NULL, related_name="+", verbose_name="Offre")
    product_name = models.CharField("Produit", max_length=120)
    plan_label = models.CharField("Offre", max_length=120)
    color = models.CharField("Couleur", max_length=60, blank=True)
    phone_model = models.CharField("Modèle de téléphone", max_length=40, blank=True)
    unit_price = models.PositiveIntegerField("Prix unitaire (FDJ)")
    quantity = models.PositiveIntegerField("Quantité", default=1)

    class Meta:
        ordering = ["id"]
        verbose_name = "Article"

    def __str__(self):
        return f"{self.product_name} × {self.quantity}"

    @property
    def total(self):
        return self.unit_price * self.quantity

    @property
    def details(self):
        if self.phone_model or self.color:  # coques : le modèle et la couleur suffisent
            return ", ".join(x for x in [self.phone_model, self.color] if x)
        return self.plan_label


class Arrival(models.Model):
    """Rubrique « Pour bientôt » : les nouveautés annoncées (affiches « Nouvel arrivage »)."""

    title = models.CharField("Titre", max_length=120)
    caption = models.TextField("Texte", blank=True)
    image = models.ImageField("Affiche", upload_to="arrivages/", blank=True)
    image_static = models.CharField("Affiche statique", max_length=200, blank=True)
    badge = models.CharField("Badge", max_length=30, default="Bientôt")
    eta = models.CharField("Date prévue", max_length=60, blank=True, help_text="ex: Fin décembre, Dans 2 semaines")
    is_active = models.BooleanField("Affichée", default=True)
    order = models.PositiveIntegerField("Ordre", default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name = "Nouveauté à venir"
        verbose_name_plural = "Pour bientôt (nouveautés)"

    def __str__(self):
        return self.title

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        return static(self.image_static) if self.image_static else ""

    @property
    def thumb_url(self):
        if self.image:
            return self.image.url
        return static(self.image_static.replace(".webp", "-sm.webp")) if self.image_static else ""


class CustomRequest(models.Model):
    """« Un abonnement que vous ne voyez pas ? » — demande personnalisée."""

    name = models.CharField("Nom", max_length=120)
    phone = models.CharField("Téléphone", max_length=30)
    app_name = models.CharField("Application / produit souhaité", max_length=120)
    photo = models.ImageField("Photo / logo", upload_to=upload_request, storage=private_storage, blank=True)
    message = models.TextField(blank=True)
    handled = models.BooleanField("Traitée", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Demande spéciale"
        verbose_name_plural = "Demandes spéciales"

    def __str__(self):
        return f"{self.app_name} — {self.name}"

    @property
    def photo_url(self):
        return reverse("shop:private_file", args=["demande", self.pk]) if self.photo else ""


class Announcement(models.Model):
    """Messages défilants (bandeau publicitaire et pop-ups promo)."""

    text = models.CharField("Texte", max_length=160)
    emoji = models.CharField(max_length=8, default="🔥")
    product = models.ForeignKey(Product, null=True, blank=True, on_delete=models.SET_NULL, related_name="announcements")
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]
        verbose_name = "Annonce défilante"

    def __str__(self):
        return self.text
