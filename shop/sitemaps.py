from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Category, Product


class StaticSitemap(Sitemap):
    priority = 0.8

    def items(self):
        return ["shop:home", "shop:soon", "shop:custom_request"]

    def location(self, item):
        return reverse(item)


class CategorySitemap(Sitemap):
    priority = 0.9

    def items(self):
        return Category.objects.filter(is_active=True)


class ProductSitemap(Sitemap):
    priority = 0.7

    def items(self):
        return Product.objects.filter(is_active=True, category__is_active=True)


SITEMAPS = {"pages": StaticSitemap, "rubriques": CategorySitemap, "produits": ProductSitemap}
