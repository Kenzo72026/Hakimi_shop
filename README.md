# 👑 Hakimi Shop — boutique d'abonnements (Django)

*Tout ce que tu aimes, au même endroit.*

## Lancer le site en local

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_shop          # crée les rubriques, les abonnements, les prix et les moyens de paiement
python manage.py optimize_images    # vignettes WebP, icônes d'application, image de partage
python manage.py createsuperuser    # votre compte admin
python manage.py runserver
```

Puis ouvrez http://127.0.0.1:8000

## Le parcours client

1. **Animation de bienvenue** « Bienvenue chez Hakimi Shop » (à la 1re visite et après chaque connexion).
2. **3 grandes rubriques** : Abonnements, Coques de téléphone, Appareils mobiles.
3. **Choix du produit** puis de l'**offre** (mensuel, annuel, Duo, Famille, 200 Go…).
4. **Choix du paiement** : Waafi, MyCAC, D-Money, Saba Wallet, Saba Mobily (avec logos).
5. **Page de paiement** : votre numéro s'affiche (bouton Copier), le client entre son nom, son numéro,
   et **ajoute la capture d'écran** de la transaction.
6. **Validation** : la commande arrive dans l'espace admin et un bouton **« Envoyer ma commande sur WhatsApp »**
   ouvre WhatsApp avec le récapitulatif déjà écrit vers votre numéro.
7. Le client suit sa commande (référence HK-XXXXXX) dans **Mes commandes** / **Suivre une commande**.

Bonus : recherche, demande spéciale (« Un abonnement que vous ne voyez pas ? » avec photo), comptes clients,
bandeau de promos défilant, carrousel d'affiches, pop-ups promo, bouton WhatsApp flottant, confettis…

## Espace admin

* **/gestion/** : tableau de bord des commandes (à vérifier / confirmées / livrées, chiffre d'affaires).
  Chaque commande montre la capture ; vous changez le statut, ajoutez une note (identifiants, code…)
  et cliquez **« Enregistrer + prévenir sur WhatsApp »** pour écrire au client.
* **/admin/** : modifier les produits, les prix, les affiches, les numéros de paiement, les annonces défilantes.

## Notification WhatsApp automatique (optionnel)

Sans configuration, le client vous envoie lui-même la commande en un clic (lien WhatsApp pré-rempli).
Pour recevoir **aussi** un message automatique à chaque commande, renseignez `CALLMEBOT_APIKEY`
(gratuit) ou `WHATSAPP_CLOUD_TOKEN` + `WHATSAPP_CLOUD_PHONE_ID` (voir `.env.example`).

## Design

* **Le pass** : chaque produit est un ticket à talon détachable (encoches + pointillés).
* **Le reçu** : paiement et confirmation sont présentés comme un reçu papier de mobile money.
* Couleurs issues du logo : nuit `#060B1E`, bleu néon `#2D7BFF`, givre `#8FE3FF`, or couronne `#F2C14E`, papier `#F4F0E4`.
* Typographies : Unbounded (titres, écho du logo chromé), Instrument Sans (texte), JetBrains Mono (montants et références).
* Accessible : navigation au clavier, focus visible, lecteurs d'écran, animations coupées si l'utilisateur le demande.

## Effets et expérience

* Transitions animées entre les pages (l'affiche « vole » de la carte vers la page produit).
* Titres qui apparaissent mot par mot, sections qui se dévoilent au défilement, aurores lumineuses en fond.
* Cartes en 3D avec reflet qui suit la souris, boutons « aimantés », onde au clic.
* Recherche instantanée avec aperçus et prix, navigable au clavier.
* Vitrine avec barre de temps, parallaxe sur les rubriques, FAQ qui s'ouvre en douceur.
* Barre « Commander » fixe sur mobile, bouton de retour en haut, barre de progression de lecture.
* Reçu qui s'imprime et tampon qui change en direct (Reçu → Payé → Activé).
* Images en 3 qualités (480 px, 960 px, HD 2x accentuée) choisies automatiquement selon l'écran.
* Testé sans débordement de 320 px à 2560 px de large.

## Sécurité et fiabilité

* Les **captures de paiement sont privées** (`private_media/`) : jamais servies publiquement, visibles uniquement par l'admin.
* Chaque image envoyée est vérifiée, redressée, réduite et **nettoyée de ses métadonnées** (position GPS…).
* Limite d'envois par appareil (anti-spam), numéros normalisés en `+253 XX XX XX XX`.
* Un client ne voit que ses commandes (session, compte, ou référence + numéro).
* `seed_shop` n'écrase jamais vos prix modifiés dans l'admin (sauf `--reset`).

## Temps réel

* La page de confirmation du client **se met à jour toute seule** quand vous changez le statut.
* Dans `/gestion/`, un **badge rouge** et le titre de l'onglet signalent les nouvelles commandes
  (et une notification du navigateur si vous l'autorisez).

## Tests

```bash
python manage.py test shop
```

## Mise en ligne

Réglez les variables de `.env.example`, puis lancez `./build.sh` (installe, optimise les images,
collecte les fichiers statiques, migre). Le `Procfile` démarre gunicorn.

Les captures des clients sont dans `private_media/` (modifiable via `PRIVATE_MEDIA_ROOT`) :
sur votre hébergeur, ce dossier doit être sur un **disque persistant**, sinon elles disparaissent
à chaque redéploiement. Pensez aussi à sauvegarder `db.sqlite3` (ou passez à PostgreSQL).

## Photos d'ambiance

Les photos de `static/img/photos/` viennent de Wikimedia Commons, sous licence CC0 (domaine public) : utilisation commerciale libre, sans attribution obligatoire. La liste des sources est dans `static/img/photos/CREDITS.json`.

