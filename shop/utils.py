import io

from django.core.cache import cache
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_UPLOAD = 8 * 1024 * 1024
MAX_SIDE = 1800


class InvalidImage(ValueError):
    pass


def process_image(upload):
    """Vérifie qu'il s'agit bien d'une image, la redresse, retire les métadonnées
    (EXIF, position GPS…), la réduit et la ré-encode en JPEG."""
    if upload.size > MAX_UPLOAD:
        raise InvalidImage("L'image dépasse 8 Mo. Envoyez une capture plus légère.")
    try:
        img = Image.open(upload)
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise InvalidImage("Ce fichier n'est pas une image lisible. Envoyez une capture en JPG ou PNG.")
    img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB", "L"):
        bg = Image.new("RGB", img.size, "white")
        bg.paste(img, mask=img.convert("RGBA").split()[-1])
        img = bg
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    out = io.BytesIO()
    img.convert("RGB").save(out, "JPEG", quality=85, optimize=True)
    return ContentFile(out.getvalue(), name="capture.jpg")


def normalize_phone(raw):
    """'77123456' / '+253 77 12 34 56' / '0025377123456' -> '+253 77 12 34 56'."""
    digits = "".join(c for c in raw if c.isdigit())
    if digits.startswith("00"):
        digits = digits[2:]
    if len(digits) == 8:
        digits = "253" + digits
    if digits.startswith("253") and len(digits) == 11:
        d = digits[3:]
        return f"+253 {d[0:2]} {d[2:4]} {d[4:6]} {d[6:8]}"
    return ("+" + digits) if digits else raw.strip()


def client_ip(request):
    fwd = request.META.get("HTTP_X_FORWARDED_FOR")
    return (fwd.split(",")[0] if fwd else request.META.get("REMOTE_ADDR", "")).strip()


def rate_limited(request, action, limit=6, window=600):
    """True si cette IP a déjà fait `limit` fois l'action dans la fenêtre (secondes)."""
    key = f"rl:{action}:{client_ip(request)}"
    count = cache.get(key, 0)
    if count >= limit:
        return True
    cache.set(key, count + 1, window)
    return False
