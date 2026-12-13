"""Authentification par matricule **ou** adresse email (RG23)."""

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class EmailOuMatriculeBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        Utilisateur = get_user_model()
        identifiant = username or kwargs.get("matricule") or kwargs.get("email")
        if not identifiant or not password:
            return None
        try:
            utilisateur = Utilisateur.objects.get(
                Q(matricule__iexact=identifiant) | Q(email__iexact=identifiant)
            )
        except Utilisateur.DoesNotExist:
            Utilisateur().set_password(password)  # égalise le temps de réponse
            return None
        except Utilisateur.MultipleObjectsReturned:
            return None
        if utilisateur.check_password(password) and self.user_can_authenticate(utilisateur):
            return utilisateur
        return None
