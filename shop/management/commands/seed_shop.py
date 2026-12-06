"""Remplit la base avec les rubriques, abonnements, tarifs et moyens de paiement.

Usage :  python manage.py seed_shop           ajoute seulement ce qui manque
         python manage.py seed_shop --reset   remet aussi les prix et textes d'origine

Sans --reset, les modifications faites dans l'admin (prix, numéros…) ne sont jamais écrasées.
"""
from django.core.management.base import BaseCommand

from shop.models import Announcement, Arrival, Category, PaymentMethod, Plan, Product, ProductColor

P = "img/posters/"

CATEGORIES = [
    dict(slug="abonnements", name="Abonnements", icon="👑", order=1,
         tagline="Streaming, musique, IA, VPN, sport : tout au même endroit",
         description="Netflix, Spotify, Prime Video, ChatGPT, Claude, iCloud+ et bien d'autres, activés le jour même.",
         cover_static=P + "abonnements-2.jpg", color_from="#1d4ed8", color_to="#f5c542"),
    dict(slug="coques", name="Coques de téléphone", icon="🛡️", order=2,
         tagline="Protégez votre téléphone avec style",
         description="Coques MagSafe, cristal, gel ou porte-carte, en plusieurs couleurs, commandées pour vous.",
         cover_static="", color_from="#7c3aed", color_to="#ec4899"),
]

# (slug, name, tagline, poster, color, color2, badge, featured, features, plans[(label, period, price, old, highlight, details)], extra)
SUBS = [
    ("netflix-premium", "Netflix Premium", "La qualité au sommet du divertissement !", "netflix.jpg", "#e50914", "#1a0204", "Populaire", True,
     ["Accès illimité à des milliers de films et séries", "Qualité HD / Full HD", "Profils multiples pour toute la famille", "Téléchargement pour regarder hors ligne", "Films • Séries • Animés • Documentaires"],
     [("Mensuel", "mois", 700, None, True, "")], {}),
    ("prime-video", "Prime Video", "Vos films, vos séries, vos émotions, à tout moment !", "prime-video.jpg", "#00a8e1", "#04121c", "", True,
     ["Accès illimité à des milliers de films et séries", "Qualité vidéo HD / Full HD / 4K", "Téléchargement hors ligne", "Plusieurs profils (jusqu'à 6)", "Compatible sur tous vos appareils", "Nouveautés chaque mois"],
     [("Mensuel", "mois", 800, None, True, "")], {}),
    ("crunchyroll", "Crunchyroll", "Le plus grand univers d'animé à portée de main !", "crunchyroll.jpg", "#f47521", "#1a0c02", "Animé", True,
     ["Ton profil personnel — sans partage", "Accès à tous les animés", "Qualité HD / Full HD", "Sans publicité", "Téléchargement hors ligne", "Jusqu'à 4 appareils"],
     [("Mensuel", "mois", 800, None, True, "")], {}),
    ("spotify-premium", "Spotify Premium", "Écoutez toute votre musique sans publicité !", "spotify.jpg", "#1db954", "#03140a", "Top vente", True,
     ["Musique sans publicité", "Podcasts exclusifs", "Téléchargement hors ligne", "Écoutez partout sur tous vos appareils", "Playlists personnalisées"],
     [("Compte Personnel", "mois", 950, None, False, "Pour 1 personne\nCompte 100% stable\nQualité sonore Premium"),
      ("Compte Duo", "mois", 1700, None, True, "Pour 2 personnes\n2 comptes indépendants\nIdéal pour couple / amis"),
      ("Compte Famille", "mois", 2500, None, False, "Jusqu'à 6 comptes\nIdéal pour famille / groupe")], {}),
    ("apple-music", "Apple Music", "Des millions de morceaux. Partout. Toujours avec vous.", "apple-music.jpg", "#fa2d48", "#1a0208", "Promo", True,
     ["Plus de 100 millions de morceaux", "Audio spatial avec Dolby Atmos", "Téléchargement hors ligne", "Playlists et recommandations personnalisées", "Compatible iPhone, iPad, Mac, Android, PC", "Sans publicité"],
     [("Individuel", "mois", 3500, None, True, "Compte personnel\n100% légal et sécurisé")],
     {"poster2_static": P + "apple-music-promo.jpg",
      "promo_text": "Première fois sur Apple Music ? Les 3 500 FDJ vous donnent 4 mois d'abonnement (3 mois offerts) !"}),
    ("apple-one", "Apple One", "Tous vos services Apple en un seul pack !", "apple-one.jpg", "#a855f7", "#0f0520", "Pack", True,
     ["Apple Music — 100 millions de morceaux", "Apple TV+ — séries et films Apple Originals", "Apple Arcade — plus de 200 jeux sans publicité", "iCloud+ — 50 Go de stockage sécurisé", "Compatible iPhone, iPad, Mac, Apple TV"],
     [("Individuel", "mois", 5000, None, True, "")], {}),
    ("icloud-plus", "iCloud+", "Plus de stockage pour une vie sans limite !", "icloud.jpg", "#3b82f6", "#020a1c", "", True,
     ["Sauvegarde des photos", "Stockage de fichiers", "Synchronisation sur tous vos appareils", "Confidentialité garantie", "Partage familial jusqu'à 5 membres"],
     [("50 Go", "2mois", 1700, None, False, "Idéal pour vos photos et fichiers\nParfait pour un usage personnel"),
      ("200 Go", "mois", 2000, None, False, "Plus d'espace pour photos et vidéos\nIdéal pour toute la famille"),
      ("2 To", "mois", 3500, None, True, "Parfait pour les familles\nBeaucoup d'espace à partager"),
      ("6 To", "mois", 8700, None, False, "Idéal pour les créateurs de contenu\nPartage familial jusqu'à 5 membres"),
      ("12 To", "mois", 18000, None, False, "Le plus généreux\nPour professionnels et familles")], {}),
    ("snapchat-plus", "Snapchat+", "Plus de fun, plus d'options… Découvrez un nouveau monde !", "snapchat.jpg", "#fffc00", "#1a1a00", "", True,
     ["Stories exclusives", "Thèmes personnalisés", "Badge Snapchat+", "Voir qui vous re-regarde", "Snap Map améliorée", "Icône d'app personnalisée"],
     [("Bimestriel", "2mois", 750, None, False, "Économisez plus !"),
      ("Annuel", "an", 2000, None, True, "Meilleur choix !")], {}),
    ("chatgpt", "ChatGPT Go & Plus", "L'IA qui simplifie votre quotidien !", "chatgpt.jpg", "#10a37f", "#02140f", "IA", True,
     ["Études, travail, création, productivité, programmation", "Posez des questions, créez des images", "Analysez des fichiers, rédigez du contenu"],
     [("ChatGPT Go", "mois", 1500, None, False, "L'essentiel à prix abordable\nRéponses rapides et fiables\nCréation et analyse de fichiers\nCréation d'images (limité)"),
      ("ChatGPT Plus", "mois", 4000, None, True, "Plus de puissance, plus de possibilités\nRaisonnement avancé\nPlus de messages et d'envois de fichiers\nMémoire étendue\nMode agent avec recherche approfondie")], {}),
    ("claude-pro", "Claude Pro", "L'IA qui travaille vraiment pour vous !", "claude-pro.jpg", "#f97316", "#1a0a02", "IA", True,
     ["Conversation intelligente", "Analyse de documents longs (PDF, DOC…)", "Aide au code et à la programmation", "Accès à Claude Code", "Limites d'utilisation plus élevées", "Disponible sur tous vos appareils"],
     [("Mensuel", "mois", 4000, None, False, "Toutes les fonctionnalités Pro\nAnnulation à tout moment"),
      ("Annuel", "an", 39000, None, True, "Plus économique\nSupport prioritaire\nIdéal pour un usage intensif")], {}),
    ("mbc-shahid", "MBC Shahid", "Le meilleur du divertissement arabe et international", "shahid.jpg", "#2563eb", "#020617", "", True,
     ["Séries exclusives et originales", "Films blockbusters", "Sports et TV en direct", "Sur tous vos appareils", "Qualité HD / 4K"],
     [("Mensuel", "mois", 1000, None, True, "")], {}),
    ("fotmob-plus", "FotMob+", "Tout le football. Partout. Tout le temps.", "fotmob.jpg", "#22c55e", "#021407", "Foot", True,
     ["Expérience sans publicité", "Statistiques avancées", "Alertes personnalisées", "Couverture complète : toutes les ligues", "iOS, Android, tablette, web, Apple Watch"],
     [("Annuel", "an", 1500, None, True, "Économisez plus, profitez toute l'année !")], {}),
    ("capcut-ultra", "CapCut Ultra", "Libérez votre créativité, sans limites !", "capcut.jpg", "#8b5cf6", "#0a0520", "-20%", True,
     ["8645 crédits mensuels", "Toutes les fonctionnalités d'édition et de création IA", "Effets et modèles premium", "Sans filigrane", "Exportation en 4K"],
     [("Mensuel", "mois", 8000, 10000, True, "")], {}),
    ("tarteel-premium", "Tarteel Premium", "Mémorisez plus, apprenez mieux !", "tarteel.jpg", "#10b981", "#021a10", "", True,
     ["Cacher les versets", "Détection d'erreurs instantanée", "Erreurs de tashkeel et de tajweed", "Historique et fréquence des erreurs", "Réécouter les erreurs"],
     [("Mensuel", "mois", 3000, None, False, "Annulation à tout moment"),
      ("Annuel", "an", 21000, None, True, "Meilleur prix, plus d'économies")], {}),
    ("vpn-premium", "VPN Premium", "Sécurité • Liberté • Sans limites", "vpn.jpg", "#06b6d4", "#021018", "", True,
     ["NordVPN, ExpressVPN, Surfshark, CyberGhost, Proton VPN", "Windscribe, IPVanish, PIA, Hotspot Shield, TunnelBear", "Naviguez en toute sécurité", "Protégez votre vie privée", "Connexion rapide et stable"],
     [], {"price_on_request": True}),
]

# Coques « sur commande » : une photo par couleur, même prix pour toutes les couleurs d'un modèle
COQUES = [
    ("coque-magsafe-bicolore", "Coque MagSafe bicolore", "Dos transparent, contour coloré et anneau magnétique", 2000, "#f97316",
     ["Compatible MagSafe : chargeurs et accessoires magnétiques", "Dos transparent qui laisse voir votre téléphone",
      "Contour antichoc et protection de l'appareil photo", "Boutons colorés assortis"],
     [("Gris", "#a3a8b3", ""), ("Orange", "#f97316", ""), ("Bleu nuit", "#25325a", ""),
      ("Blanc et orange", "#f4efe6", "#f97316"), ("Blanc et rose", "#f4efe6", "#f472b6"), ("Noir et rose", "#15161c", "#f9a8d4")]),
    ("coque-magsafe-cristal", "Coque MagSafe cristal", "Transparente et teintée, avec anneau magnétique", 2000, "#60a5fa",
     ["Compatible MagSafe : chargeurs et accessoires magnétiques", "Effet cristal teinté, ne jaunit pas",
      "Bords renforcés contre les chutes", "Protection surélevée de l'appareil photo"],
     [("Bleu", "#60a5fa", ""), ("Rose", "#f9a8d4", ""), ("Noir", "#1b1b1f", ""), ("Transparent", "#e9edf3", ""), ("Bordeaux", "#5b1a2e", "")]),
    ("coque-porte-carte-fleurie", "Coque porte-carte fleurie", "Avec poche à carte et dragonne assortie", 2500, "#ea580c",
     ["Poche pour une carte au dos", "Fleurs en relief", "Dragonne assortie pour la porter au poignet", "Dos transparent et protection de l'appareil photo"],
     [("Bordeaux", "#7a1a2c", ""), ("Bleu ciel", "#93c5fd", ""), ("Orange", "#ea580c", "")]),
    ("coque-gel-transparente", "Coque gel transparente", "Souple et colorée, contour d'appareil photo contrasté", 1500, "#f472b6",
     ["Gel souple et léger", "Couleur translucide", "Contour de l'appareil photo contrasté", "Coins renforcés"],
     [("Rose", "#f472b6", ""), ("Bleu", "#60a5fa", ""), ("Violet", "#7e1f5c", "")]),
]

# Coques DISPONIBLES : une photo, un prix, et les iPhone pour lesquels elles existent
# (clé de la photo, nom, accroche, prix, iPhone compatibles, couleur d'accent)
DISPO = [
    ("masque-mat-15", "Coque mat « Bonhomme masqué »", "Finition mate noire, boutons rouges", 1000, ["iPhone 15"], "#ef4444"),
    ("money-cartoon-15-pro", "Coque Money cartoon", "Dollars et dessin pop, contour métal", 1000, ["iPhone 15 Pro"], "#eab308"),
    ("no-money-15-pro-max", "Coque « No Money No Funk »", "Transparente, graffiti et dollars", 1000, ["iPhone 15 Pro Max"], "#dc2626"),
    ("texturee-noire-16-17", "Coque noire texturée", "Toucher tissé, sobre et élégante", 1000, ["iPhone 16"], "#71717a"),
    ("marguerites-17", "Coque marguerites", "Transparente, fleurs fraîches", 1000, ["iPhone 17"], "#facc15"),
    ("daim-coeurs-16-pro", "Coque daim cœurs", "Effet daim beige, cœurs noirs", 1500, ["iPhone 16 Pro"], "#c08457"),
    ("leopard-paillete-17-18-pro-max", "Coque léopard pailletée", "Motif léopard bordeaux à paillettes", 1500, ["iPhone 17 Pro Max", "iPhone 18 Pro Max"], "#9d174d"),
    ("knit-magsafe-17-18-pro-max", "Coque Knit MagSafe verte", "Tissu côtelé, compatible MagSafe", 1500, ["iPhone 17 Pro Max", "iPhone 18 Pro Max"], "#0f766e"),
    ("good-person-15-pro", "Coque « Good Person »", "Bonhomme au gobelet, contour noir renforcé", 2000, ["iPhone 15 Pro"], "#78716c"),
    ("porte-carte-fleurs-17-pro-max", "Coque porte-carte fleurs", "Poche à carte orange et dragonne", 2000, ["iPhone 17 Pro Max"], "#ea580c"),
    ("fleurs-bleues-17-18-pro", "Coque fleurs bleues et porte-clé", "Transparente, motif floral et breloque", 2000, ["iPhone 17 Pro", "iPhone 18 Pro"], "#3b82f6"),
]

# « Pour bientôt » : les affiches de nouveaux arrivages
ARRIVALS = [
    ("Nouvel arrivage : fleurs bleues et breloques", "Pour iPhone 12 à 16 et Samsung S25 Ultra. Écrivez-nous votre modèle : on vous prévient dès que ça arrive.", "arrivage-1"),
    ("Nouvel arrivage : dentelle, léopard et MagSafe", "De l'iPhone 11 à l'iPhone 18 Pro Max, et Samsung S26 Ultra. Dites-nous lequel vous plaît.", "arrivage-2"),
    ("Nouvel arrivage : cow print et MagSafe coloré", "Pour iPhone 12 Pro jusqu'à l'iPhone 18 Pro Max. Réservez la vôtre sur WhatsApp.", "arrivage-3"),
    ("Nouvel arrivage : football et graffiti", "Pour iPhone 16, 16 Pro, 16 Pro Max et 17. Les stocks seront limités.", "arrivage-4"),
]

REMOVED = [
    "disney-plus", "apple-tv-plus", "microsoft-365", "tidal", "xbox-game-pass", "playstation-plus", "canva-pro",
    "youtube-premium", "iphone",
    "coque-daim-go-left-16-pro-max", "coque-singes-16",  # coques disponibles vendues
    "coque-iphone-silicone", "coque-samsung-antichoc", "coque-magsafe-transparente", "verre-trempe", "coque-personnalisee", "samsung-galaxy", "xiaomi-redmi", "ecouteurs", "chargeurs", "montres-connectees",
]

PAYMENTS = [
    ("waafi", "Waafi", "Paiement mobile", "pay/waafi.jpg", "#3fae2a"),
    ("mycac", "MyCAC Retail", "Paiement officiel", "pay/mycac.jpg", "#1e3a8a"),
    ("d-money", "D-Money", "Transfert d'argent", "pay/dmoney.jpg", "#f5b800"),
    ("saba-wallet", "Saba Wallet", "Portefeuille mobile", "pay/saba-wallet.jpg", "#d89b1d"),
    ("saba-mobily", "Saba Mobily", "Paiement mobile", "pay/saba-mobily.jpg", "#14808f"),
]

ANNOUNCEMENTS = [
    ("🔥", "Netflix Premium à seulement 700 FDJ / mois !", "netflix-premium"),
    ("🎵", "Spotify Premium dès 950 FDJ — Duo & Famille dispo", "spotify-premium"),
    ("🎁", "Apple Music : 3 500 FDJ = 4 mois pour une première inscription", "apple-music"),
    ("🤖", "ChatGPT Go 1 500 FDJ • ChatGPT Plus 4 000 FDJ", "chatgpt"),
    ("✨", "Claude Pro : 39 000 FDJ l'année — économisez plus !", "claude-pro"),
    ("🍿", "Prime Video & Crunchyroll à 800 FDJ / mois", "prime-video"),
    ("⚽", "FotMob+ toute l'année pour 1 500 FDJ", "fotmob-plus"),
    ("👻", "Snapchat+ : 2 000 FDJ l'année seulement", "snapchat-plus"),
    ("💎", "CapCut Ultra 8 000 FDJ au lieu de 10 000 FDJ", "capcut-ultra"),
    ("✅", "Coques disponibles dès 1 000 FDJ : iPhone 15, 16, 17 et 18", "coque-masque-mat-15"),
    ("⏳", "Pour bientôt : de nouveaux arrivages de coques arrivent", None),
    ("📱", "Nouveau : coques MagSafe dès 2 000 FDJ, jusqu'à 6 couleurs", "coque-magsafe-bicolore"),
    ("🌸", "Coque porte-carte fleurie avec dragonne : 2 500 FDJ", "coque-porte-carte-fleurie"),
    ("💧", "Coque gel transparente à seulement 1 500 FDJ", "coque-gel-transparente"),
    ("⚡", "Activation rapide • Service client 24h/24 - 7j/7", None),
]


class Command(BaseCommand):
    help = "Crée le catalogue Hakimi Shop (sans écraser les modifications de l'admin)"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Remet les valeurs d'origine")

    def handle(self, *args, **opts):
        reset = opts["reset"]

        def put(model, defaults, **lookup):
            if reset:
                return model.objects.update_or_create(defaults=defaults, **lookup)
            return model.objects.get_or_create(defaults=defaults, **lookup)

        cats = {}
        for c in CATEGORIES:
            slug = c.pop("slug")
            cats[slug], _ = put(Category, c, slug=slug)
            c["slug"] = slug

        for i, (slug, name, tagline, poster, color, color2, badge, featured, features, plans, extra) in enumerate(SUBS):
            prod, created = put(
                Product,
                slug=slug,
                defaults=dict(
                    category=cats["abonnements"], name=name, tagline=tagline, poster_static=P + poster,
                    color=color, color2=color2, badge=badge, is_featured=featured, order=i,
                    features="\n".join(features), **extra,
                ),
            )
            if not (created or reset):
                continue  # produit existant : on ne touche pas à ses tarifs
            for j, (label, period, price, old, hl, details) in enumerate(plans):
                put(
                    Plan, product=prod, label=label,
                    defaults=dict(period=period, price=price, old_price=old, highlight=hl, details=details, order=j),
                )

        for i, (slug, name, tagline, price, color, features, colors) in enumerate(COQUES):
            prod, created = put(
                Product,
                slug=slug,
                defaults=dict(category=cats["coques"], name=name, tagline=tagline, color=color, color2="#0b1020",
                              poster_static=f"img/coques/{slug}/1.webp", on_order=True, badge="Sur commande",
                              features="\n".join(features), order=i),
            )
            if created or reset:
                put(Plan, product=prod, label="Coque", defaults=dict(period="unique", price=price, highlight=True, order=0))
            for j, (cname, hex1, hex2) in enumerate(colors, 1):
                put(ProductColor, product=prod, name=cname,
                    defaults=dict(hex=hex1, hex2=hex2, image_static=f"img/coques/{slug}/{j}.webp", order=j))

        for i, (key, name, tagline, price, models, color) in enumerate(DISPO):
            prod, created = put(
                Product,
                slug=f"coque-{key}",
                defaults=dict(category=cats["coques"], name=name, tagline=tagline, color=color, color2="#0b1020",
                              poster_static=f"img/coques/dispo/{key}.webp", on_order=False, badge="Disponible",
                              phone_models="\n".join(models), order=10 + i,
                              features="\n".join(["Disponible tout de suite", "Compatible " + ", ".join(models)])),
            )
            if created or reset:
                put(Plan, product=prod, label="Coque", defaults=dict(period="unique", price=price, highlight=True, order=0))

        for i, (title, caption, key) in enumerate(ARRIVALS):
            put(Arrival, title=title, defaults=dict(caption=caption, image_static=f"img/arrivages/{key}.webp", order=i))

        # ancienne description des coques (créée avant l'arrivée des coques sur commande)
        Category.objects.filter(slug="coques", description__startswith="Coques, verres trempés").update(
            description="Coques MagSafe, cristal, gel ou porte-carte, en plusieurs couleurs, commandées pour vous.")

        # retirés du catalogue : appareils mobiles et abonnements sans affiche
        Product.objects.filter(slug__in=REMOVED).delete()
        Category.objects.filter(slug="appareils").delete()

        for i, (slug, name, sub, logo, color) in enumerate(PAYMENTS):
            put(
                PaymentMethod,
                slug=slug,
                defaults=dict(name=name, subtitle=sub, logo_static="img/" + logo, color=color, order=i,
                              merchant_number="77 17 19 23", account_name="Hakimi Shop"),
            )

        # coque noire texturée : l'iPhone 17 a été acheté, il ne reste que l'iPhone 16
        # (seulement si la liste n'a pas déjà été modifiée dans l'admin)
        Product.objects.filter(slug="coque-texturee-noire-16-17", phone_models="iPhone 16\niPhone 17").update(
            phone_models="iPhone 16", features="Disponible tout de suite\nCompatible iPhone 16")

        # vocabulaire : « disponible » (et non « en stock »), y compris sur ce qui existe déjà
        Product.objects.filter(badge="En stock").update(badge="Disponible")
        for prod in Product.objects.filter(features__startswith="En stock : disponible tout de suite"):
            prod.features = prod.features.replace("En stock : disponible tout de suite", "Disponible tout de suite", 1)
            prod.save(update_fields=["features"])
        Announcement.objects.filter(text__startswith="Coques en stock dès").update(
            text="Coques disponibles dès 1 000 FDJ : iPhone 15, 16, 17 et 18")

        if reset:
            Announcement.objects.all().delete()
        for i, (emoji, text, pslug) in enumerate(ANNOUNCEMENTS):
            if Announcement.objects.filter(text=text).exists():
                continue
            Announcement.objects.create(emoji=emoji, text=text, order=i,
                                        product=Product.objects.filter(slug=pslug).first() if pslug else None)

        self.stdout.write(self.style.SUCCESS(
            f"OK : {Category.objects.count()} rubriques, {Product.objects.count()} produits, "
            f"{Plan.objects.count()} tarifs, {PaymentMethod.objects.count()} moyens de paiement."
        ))
