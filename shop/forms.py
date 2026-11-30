from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import CustomRequest
from .utils import InvalidImage, normalize_phone, process_image


def _check_image(f):
    if not f or not hasattr(f, "content_type"):
        return f  # pas de nouveau fichier
    try:
        return process_image(f)
    except InvalidImage as e:
        raise forms.ValidationError(str(e))


def _check_phone(raw):
    digits = "".join(c for c in raw if c.isdigit())
    if len(digits) < 8:
        raise forms.ValidationError("Entrez un numéro de 8 chiffres, par exemple 77 12 34 56.")
    return normalize_phone(raw)


class CustomRequestForm(forms.ModelForm):
    class Meta:
        model = CustomRequest
        fields = ["app_name", "photo", "name", "phone", "message"]
        labels = {
            "app_name": "Nom de l'application / du produit",
            "photo": "Photo ou logo",
            "name": "Votre nom",
            "phone": "Numéro WhatsApp",
            "message": "Précisions (durée, nombre d'appareils…)",
        }
        widgets = {
            "app_name": forms.TextInput(attrs={"placeholder": "ex : YouTube Premium, Duolingo…"}),
            "photo": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "name": forms.TextInput(attrs={"placeholder": "Votre nom"}),
            "phone": forms.TextInput(attrs={"placeholder": "77 XX XX XX", "inputmode": "tel"}),
            "message": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_photo(self):
        return _check_image(self.cleaned_data.get("photo"))

    def clean_phone(self):
        return _check_phone(self.cleaned_data["phone"])


class TrackForm(forms.Form):
    reference = forms.CharField(label="Référence de commande", max_length=12, widget=forms.TextInput(attrs={"placeholder": "HK-XXXXXX"}))
    phone = forms.CharField(label="Votre numéro", max_length=30, widget=forms.TextInput(attrs={"placeholder": "77 XX XX XX", "inputmode": "tel"}))


class SignupForm(UserCreationForm):
    first_name = forms.CharField(label="Nom complet", max_length=120)
    email = forms.EmailField(label="E-mail", required=False)

    class Meta:
        model = User
        fields = ["username", "first_name", "email"]
        labels = {"username": "Numéro de téléphone ou pseudo"}
        help_texts = {"username": ""}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("password1", "password2"):
            self.fields[name].help_text = ""
        self.fields["password1"].label = "Mot de passe"
        self.fields["password2"].label = "Confirmer le mot de passe"


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Numéro de téléphone ou pseudo"
        self.fields["password"].label = "Mot de passe"
