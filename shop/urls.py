from django.urls import path

from . import views

app_name = "shop"

urlpatterns = [
    path("", views.home, name="home"),
    path("bienvenue/", views.welcome, name="welcome"),
    path("pour-bientot/", views.soon, name="soon"),
    path("recherche/", views.search, name="search"),
    path("recherche/suggestions.json", views.suggest, name="suggest"),
    path("assistant/", views.assistant_chat, name="assistant"),
    path("rubrique/<slug:slug>/", views.category, name="category"),
    path("produit/<slug:slug>/", views.product, name="product"),
    path("commander/<int:plan_id>/", views.checkout_method, name="checkout_method"),
    path("commander/<int:plan_id>/<slug:method_slug>/", views.checkout_send, name="checkout_send"),
    path("commande/<str:reference>/", views.order_done, name="order_done"),
    path("commande/<str:reference>/statut.json", views.order_status, name="order_status"),
    path("panier/", views.cart_view, name="cart"),
    path("panier/ajouter/", views.cart_add, name="cart_add"),
    path("panier/modifier/", views.cart_update, name="cart_update"),
    path("panier/commander/<slug:method_slug>/", views.cart_checkout, name="cart_checkout"),
    path("suivi/", views.track, name="track"),
    path("mes-commandes/", views.my_orders, name="my_orders"),
    path("demande-speciale/", views.custom_request, name="custom_request"),
    path("inscription/", views.signup, name="signup"),
    path("connexion/", views.ShopLoginView.as_view(), name="login"),
    path("deconnexion/", views.logout_view, name="logout"),
    path("gestion/", views.manage, name="manage"),
    path("gestion/commande/<str:reference>/", views.manage_order, name="manage_order"),
    path("gestion/pulse.json", views.manage_pulse, name="manage_pulse"),
    path("gestion/fichier/<str:kind>/<int:pk>/", views.private_file, name="private_file"),
]
