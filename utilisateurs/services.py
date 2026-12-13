"""Création des comptes et de leur profil métier (RG01, RG24).

Un utilisateur possède un rôle unique et exactement un profil associé.
"""

import secrets
import string

from django.db import transaction

from .models import (
    AdminSysteme,
    AgentAdministration,
    Enseignant,
    Etudiant,
    Parent,
    Role,
    Utilisateur,
)


class RoleInvalide(ValueError):
    pass


def generer_mot_de_passe(longueur=12):
    """Mot de passe lisible et robuste (majuscule, minuscule, chiffre, symbole)."""
    alphabet = string.ascii_letters + string.digits + "!@#$%&*"
    while True:
        mot_de_passe = "".join(secrets.choice(alphabet) for _ in range(longueur))
        if (
            any(c.islower() for c in mot_de_passe)
            and any(c.isupper() for c in mot_de_passe)
            and any(c.isdigit() for c in mot_de_passe)
        ):
            return mot_de_passe


@transaction.atomic
def creer_utilisateur(
    *,
    role,
    first_name,
    last_name,
    genre,
    email="",
    telephone="",
    date_nais=None,
    mot_de_passe=None,
    matricule=None,
    fonctions=(),
    specialites=(),
    enfants=(),
):
    """Crée le compte + le profil correspondant au rôle. Retourne (utilisateur, mot_de_passe)."""
    if role not in Role.values:
        raise RoleInvalide(f"Rôle inconnu : {role}")

    mot_de_passe = mot_de_passe or generer_mot_de_passe()
    utilisateur = Utilisateur.objects.create_user(
        matricule=matricule,
        email=email or None,
        password=mot_de_passe,
        role=role,
        first_name=first_name,
        last_name=last_name,
        telephone=telephone,
        genre=genre,
        date_nais=date_nais,
        is_staff=role == Role.ADMIN,
        doit_changer_mot_de_passe=True,
    )

    if role == Role.ADMIN:
        AdminSysteme.objects.create(utilisateur=utilisateur)
    elif role == Role.AGENT:
        profil = AgentAdministration.objects.create(utilisateur=utilisateur)
        profil.fonctions.set(fonctions)
    elif role == Role.ENSEIGNANT:
        profil = Enseignant.objects.create(utilisateur=utilisateur)
        profil.specialites.set(specialites)
    elif role == Role.ETUDIANT:
        Etudiant.objects.create(utilisateur=utilisateur)
    elif role == Role.PARENT:
        profil = Parent.objects.create(utilisateur=utilisateur)
        profil.enfants.set(enfants)

    return utilisateur, mot_de_passe


def profil_de(utilisateur):
    """Retourne l'objet profil (AdminSysteme, Etudiant…) correspondant au rôle."""
    return {
        Role.ADMIN: lambda u: getattr(u, "profil_admin", None),
        Role.AGENT: lambda u: getattr(u, "profil_agent", None),
        Role.ENSEIGNANT: lambda u: getattr(u, "profil_enseignant", None),
        Role.ETUDIANT: lambda u: getattr(u, "profil_etudiant", None),
        Role.PARENT: lambda u: getattr(u, "profil_parent", None),
    }[utilisateur.role](utilisateur)
