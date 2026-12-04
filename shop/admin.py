from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from . import notifications
from .models import Announcement, Arrival, Category, CustomRequest, Order, PaymentMethod, Plan, Product, ProductColor


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "icon", "order", "is_active")
    list_editable = ("order", "is_active")
    prepopulated_fields = {"slug": ("name",)}


class PlanInline(admin.TabularInline):
    model = Plan
    extra = 1
    fields = ("label", "period", "price", "old_price", "highlight", "is_active", "order", "details")


class ColorInline(admin.TabularInline):
    model = ProductColor
    extra = 1
    fields = ("preview", "name", "hex", "hex2", "image", "image_static", "is_active", "order")
    readonly_fields = ("preview",)

    @admin.display(description="")
    def preview(self, obj):
        if obj.pk and obj.image_url:
            return format_html('<img src="{}" style="height:60px;border-radius:8px">', obj.thumb_url)
        return ""


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("thumb", "name", "category", "min_price_display", "on_order", "is_featured", "is_active", "order")
    list_display_links = ("thumb", "name")
    list_editable = ("on_order", "is_featured", "is_active", "order")
    list_filter = ("category", "is_active", "is_featured", "on_order", "price_on_request")
    search_fields = ("name", "tagline")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [PlanInline, ColorInline]

    @admin.display(description="")
    def thumb(self, obj):
        if obj.poster_url:
            return format_html('<img src="{}" style="height:48px;border-radius:6px">', obj.poster_url)
        return obj.initial

    @admin.display(description="À partir de")
    def min_price_display(self, obj):
        return f"{obj.min_price} FDJ" if obj.min_price else "Sur demande"


@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ("name", "merchant_number", "account_name", "is_active", "order")
    list_editable = ("merchant_number", "is_active", "order")
    prepopulated_fields = {"slug": ("name",)}


@admin.action(description="Marquer comme paiement confirmé")
def mark_confirmed(modeladmin, request, qs):
    qs.update(status=Order.STATUS_CONFIRMED)


@admin.action(description="Marquer comme livrée / activée")
def mark_delivered(modeladmin, request, qs):
    qs.update(status=Order.STATUS_DELIVERED)


@admin.action(description="Marquer comme refusée")
def mark_rejected(modeladmin, request, qs):
    qs.update(status=Order.STATUS_REJECTED)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("reference", "created_at", "product_name", "plan_label", "phone_model", "color", "amount", "payment_method", "customer_name", "customer_phone", "status", "actions_links")
    list_filter = ("status", "payment_method", "created_at")
    search_fields = ("reference", "customer_name", "customer_phone", "product_name", "transaction_id")
    readonly_fields = ("reference", "created_at", "updated_at", "screenshot_preview", "whatsapp_client")
    actions = [mark_confirmed, mark_delivered, mark_rejected]
    date_hierarchy = "created_at"
    fieldsets = (
        ("Commande", {"fields": ("reference", "status", "product", "plan", "product_name", "plan_label", "phone_model", "color", "amount", "created_at", "updated_at")}),
        ("Paiement", {"fields": ("payment_method", "paid_to_number", "sender_number", "transaction_id", "screenshot", "screenshot_preview")}),
        ("Client", {"fields": ("user", "customer_name", "customer_phone", "customer_email", "note", "whatsapp_client")}),
        ("Admin", {"fields": ("admin_note",)}),
    )

    @admin.display(description="Capture")
    def screenshot_preview(self, obj):
        if obj.screenshot:
            return format_html('<a href="{0}" target="_blank"><img src="{0}" style="max-height:420px;border-radius:10px"></a>', obj.screenshot_url)
        return "-"

    @admin.display(description="WhatsApp client")
    def whatsapp_client(self, obj):
        return format_html('<a class="button" href="{}" target="_blank">Écrire au client sur WhatsApp</a>', notifications.client_wa_link(obj))

    @admin.display(description="Actions")
    def actions_links(self, obj):
        return format_html(
            '<a href="{}">Gérer</a> · <a href="{}" target="_blank">WhatsApp</a>',
            reverse("shop:manage_order", args=[obj.reference]),
            notifications.client_wa_link(obj),
        )


@admin.register(CustomRequest)
class CustomRequestAdmin(admin.ModelAdmin):
    list_display = ("app_name", "name", "phone", "created_at", "handled")
    readonly_fields = ("photo_preview",)

    @admin.display(description="Aperçu")
    def photo_preview(self, obj):
        if obj.photo:
            return format_html('<img src="{}" style="max-height:320px;border-radius:10px">', obj.photo_url)
        return "-"
    list_editable = ("handled",)
    list_filter = ("handled",)


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("emoji", "text", "product", "is_active", "order")
    list_editable = ("is_active", "order")


@admin.register(Arrival)
class ArrivalAdmin(admin.ModelAdmin):
    list_display = ("thumb", "title", "badge", "eta", "is_active", "order")
    list_display_links = ("thumb", "title")
    list_editable = ("is_active", "order")

    @admin.display(description="")
    def thumb(self, obj):
        if obj.image_url:
            return format_html('<img src="{}" style="height:48px;border-radius:6px">', obj.thumb_url)
        return ""
