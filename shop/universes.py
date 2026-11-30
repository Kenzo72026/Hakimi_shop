"""Univers : regroupements par usage (films, musique, IA…) affichés sur l'accueil.

Chaque univers pointe vers la rubrique Abonnements filtrée (?u=<clé>).
Les produits sont désignés par leur slug : un produit absent ou désactivé est ignoré.
"""

UNIVERSES = [
    {"key": "films", "name": "Films et séries", "line": "Netflix, Prime Video, Crunchyroll, Shahid",
     "photo": "u-films", "slugs": ["netflix-premium", "prime-video", "crunchyroll", "mbc-shahid"]},
    {"key": "musique", "name": "Musique", "line": "Spotify et Apple Music, sans publicité",
     "photo": "u-musique", "slugs": ["spotify-premium", "apple-music"]},
    {"key": "ia", "name": "Intelligence artificielle", "line": "ChatGPT et Claude",
     "photo": "u-ia", "slugs": ["chatgpt", "claude-pro"]},
    {"key": "sport", "name": "Sport", "line": "Tout le football avec FotMob+",
     "photo": "u-sport", "slugs": ["fotmob-plus"]},
    {"key": "reseaux", "name": "Réseaux et sécurité", "line": "Snapchat+ et VPN",
     "photo": "u-reseaux", "slugs": ["snapchat-plus", "vpn-premium"]},
    {"key": "apple", "name": "Apple et stockage", "line": "Apple One et iCloud+",
     "photo": "u-apple", "slugs": ["apple-one", "icloud-plus"]},
    {"key": "creer", "name": "Créer et apprendre", "line": "CapCut Ultra et Tarteel",
     "photo": "u-creer", "slugs": ["capcut-ultra", "tarteel-premium"]},
]

BY_KEY = {u["key"]: u for u in UNIVERSES}


def with_products(products):
    """Associe à chaque univers ses produits actifs (dans l'ordre déclaré)."""
    by_slug = {p.slug: p for p in products}
    out = []
    for u in UNIVERSES:
        items = [by_slug[s] for s in u["slugs"] if s in by_slug]
        if items:
            out.append({**u, "products": items})
    return out
