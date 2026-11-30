"""Génère toutes les déclinaisons d'images à partir des affiches d'origine.

  img/thumbs/<nom>.webp      480 px de large   (grilles, écran standard)
  img/thumbs/<nom>@2x.webp   960 px de large   (grilles, écran Retina / smartphone)
  img/hd/<nom>.webp          2x la taille d'origine, agrandie en Lanczos puis accentuée
                             (page produit et zoom, écrans haute densité)
  + icônes d'application, logo de navigation et image de partage 1200x630.

Usage : python manage.py optimize_images
"""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from PIL import Image, ImageEnhance, ImageFilter


def sharpen_up(im, factor):
    """Agrandit proprement : Lanczos + accentuation douce + léger contraste."""
    big = im.resize((round(im.width * factor), round(im.height * factor)), Image.LANCZOS)
    big = big.filter(ImageFilter.UnsharpMask(radius=1.6, percent=70, threshold=2))
    return ImageEnhance.Contrast(big).enhance(1.03)


def fit_width(im, width):
    if im.width == width:
        return im
    out = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    return out.filter(ImageFilter.UnsharpMask(radius=0.8, percent=45, threshold=2)) if width < im.width else out


class Command(BaseCommand):
    help = "Optimise les images (vignettes 1x/2x, versions HD, icônes, image de partage)"

    def handle(self, *args, **opts):
        img = Path(settings.BASE_DIR) / "static" / "img"
        posters, thumbs, hd = img / "posters", img / "thumbs", img / "hd"
        thumbs.mkdir(exist_ok=True)
        hd.mkdir(exist_ok=True)
        n = 0
        for src in sorted(posters.glob("*.jpg")):
            im = Image.open(src).convert("RGB")
            big = sharpen_up(im, 2)
            big.save(hd / f"{src.stem}.webp", "WEBP", quality=86, method=6)
            fit_width(big, 960).save(thumbs / f"{src.stem}@2x.webp", "WEBP", quality=80, method=6)
            fit_width(im, 480).save(thumbs / f"{src.stem}.webp", "WEBP", quality=82, method=6)
            n += 1

        logo = Image.open(img / "logo-shop.jpg").convert("RGB")
        side = min(logo.size)
        logo = logo.crop(((logo.width - side) // 2, 0, (logo.width + side) // 2, side))
        for size in (192, 512):
            logo.resize((size, size), Image.LANCZOS).save(img / f"icon-{size}.png", optimize=True)
        logo.resize((180, 180), Image.LANCZOS).save(img / "apple-touch-icon.png", optimize=True)
        logo.resize((128, 128), Image.LANCZOS).save(img / "logo-96.webp", "WEBP", quality=90)
        logo.resize((720, 720), Image.LANCZOS).save(img / "logo-720.webp", "WEBP", quality=90)

        og = Image.new("RGB", (1200, 630), (6, 11, 30))
        og.paste(logo.resize((520, 520), Image.LANCZOS), (40, 55))
        for i, name in enumerate(["netflix", "spotify", "chatgpt"]):
            p = Image.open(posters / f"{name}.jpg").convert("RGB")
            p.thumbnail((200, 300), Image.LANCZOS)
            og.paste(p, (600 + i * 195, 165 + (i % 2) * 30))
        og.save(img / "og-image.jpg", quality=90)
        self.stdout.write(self.style.SUCCESS(f"{n} affiches déclinées (480, 960, HD) + icônes + image de partage."))
