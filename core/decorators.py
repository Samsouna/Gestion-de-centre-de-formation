"""Contrôle d'accès par rôle."""

from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect


def role_requis(*roles):
    """Autorise uniquement les rôles listés (les superutilisateurs passent toujours)."""

    def decorateur(vue):
        @wraps(vue)
        def _vue(request, *args, **kwargs):
            utilisateur = request.user
            if not utilisateur.is_authenticated:
                return redirect("connexion")
            if utilisateur.is_superuser or utilisateur.role in roles:
                return vue(request, *args, **kwargs)
            messages.error(request, "Vous n'avez pas les droits nécessaires pour cette page.")
            return redirect("tableau_de_bord")

        return _vue

    return decorateur
