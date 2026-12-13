from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.decorators import role_requis
from core.models import JournalAction
from core.services import journaliser
from formations.models import AnneeAcademique, Classe
from scolarite.models import Inscription, StatutInscription

from .forms import ModifierUtilisateurForm, NouvelUtilisateurForm
from .models import Role, Utilisateur
from .services import creer_utilisateur, generer_mot_de_passe, profil_de


@role_requis(Role.ADMIN, Role.AGENT)
def liste(request):
    utilisateurs = Utilisateur.objects.select_related("genre")
    role = request.GET.get("role") or ""
    terme = (request.GET.get("q") or "").strip()
    if role:
        utilisateurs = utilisateurs.filter(role=role)
    if terme:
        utilisateurs = utilisateurs.filter(
            Q(first_name__icontains=terme)
            | Q(last_name__icontains=terme)
            | Q(matricule__icontains=terme)
            | Q(email__icontains=terme)
        )
    page = Paginator(utilisateurs, 25).get_page(request.GET.get("page"))

    lignes = [
        {
            "cells": [
                u.nom_complet,
                u.matricule,
                u.get_role_display(),
                u.telephone or "—",
                "Actif" if u.is_active else "Désactivé",
            ],
            "url": f"/utilisateurs/{u.pk}/",
        }
        for u in page
    ]
    return render(
        request,
        "core/liste.html",
        {
            "titre": "Gestion des utilisateurs",
            "sous_titre": f"{utilisateurs.count()} compte(s)",
            "colonnes": ["Nom complet", "Matricule", "Rôle", "Téléphone", "Statut"],
            "lignes": lignes,
            "page": page,
            "filtres": {
                "roles": Role.choices,
                "role_actif": role,
                "terme": terme,
                "action": "utilisateurs_liste",
            },
            "bouton": {"libelle": "Nouvel utilisateur", "url": "/utilisateurs/nouveau/"},
        },
    )


@role_requis(Role.ADMIN, Role.AGENT)
def detail(request, pk):
    utilisateur = get_object_or_404(Utilisateur.objects.select_related("genre"), pk=pk)
    profil = profil_de(utilisateur)
    inscriptions = []
    if utilisateur.est_etudiant and profil:
        inscriptions = profil.inscriptions.select_related("classe", "annee_academique", "parcours")
    return render(
        request,
        "utilisateurs/detail.html",
        {"utilisateur_consulte": utilisateur, "profil": profil, "inscriptions": inscriptions},
    )


@role_requis(Role.ADMIN, Role.AGENT)
def nouveau(request):
    if request.method == "POST":
        formulaire = NouvelUtilisateurForm(request.POST)
        if formulaire.is_valid():
            d = formulaire.cleaned_data
            utilisateur, mot_de_passe = creer_utilisateur(
                role=d["role"],
                first_name=d["first_name"],
                last_name=d["last_name"],
                genre=d["genre"],
                email=d["email"],
                telephone=d["telephone"],
                date_nais=d["date_nais"],
                mot_de_passe=d["mot_de_passe"] or None,
                fonctions=d["fonctions"],
                specialites=d["specialites"],
                enfants=d["enfants"],
            )
            if d["role"] == Role.ETUDIANT:
                Inscription.objects.create(
                    etudiant=utilisateur.profil_etudiant,
                    parcours=d["parcours"],
                    classe=d["classe"],
                    annee_academique=d["annee_academique"],
                    statut=StatutInscription.VALIDEE,
                    date_inscription=timezone.localdate(),
                )
            journaliser(request, JournalAction.TypeAction.CREATION,
                        objet=utilisateur.matricule, detail=f"Création du compte ({d['role']})")
            messages.success(
                request,
                f"Compte créé : {utilisateur.matricule} — mot de passe : {mot_de_passe} "
                "(à communiquer puis à changer).",
            )
            return redirect("utilisateur_detail", pk=utilisateur.pk)
    else:
        formulaire = NouvelUtilisateurForm()

    return render(
        request,
        "utilisateurs/formulaire.html",
        {
            "formulaire": formulaire,
            "titre": "Nouvel utilisateur",
            "annees": AnneeAcademique.objects.all(),
            "classes": Classe.objects.select_related("formation").all(),
            "mot_de_passe_propose": generer_mot_de_passe(),
        },
    )


@role_requis(Role.ADMIN, Role.AGENT)
def modifier(request, pk):
    utilisateur = get_object_or_404(Utilisateur, pk=pk)
    if request.method == "POST":
        formulaire = ModifierUtilisateurForm(request.POST, instance=utilisateur)
        if formulaire.is_valid():
            formulaire.save()
            journaliser(request, JournalAction.TypeAction.MODIFICATION,
                        objet=utilisateur.matricule, detail="Modification du compte")
            messages.success(request, "Compte mis à jour.")
            return redirect("utilisateur_detail", pk=utilisateur.pk)
    else:
        formulaire = ModifierUtilisateurForm(instance=utilisateur)
    return render(
        request,
        "core/formulaire.html",
        {"formulaire": formulaire, "titre": f"Modifier {utilisateur.nom_complet}"},
    )


@role_requis(Role.ADMIN)
def basculer(request, pk):
    utilisateur = get_object_or_404(Utilisateur, pk=pk)
    if utilisateur == request.user:
        messages.error(request, "Vous ne pouvez pas désactiver votre propre compte.")
        return redirect("utilisateur_detail", pk=pk)
    utilisateur.is_active = not utilisateur.is_active
    utilisateur.save(update_fields=["is_active"])
    journaliser(request, JournalAction.TypeAction.MODIFICATION, objet=utilisateur.matricule,
                detail="Compte activé" if utilisateur.is_active else "Compte désactivé")
    messages.success(request, f"Compte {'activé' if utilisateur.is_active else 'désactivé'}.")
    return redirect("utilisateur_detail", pk=pk)


@role_requis(Role.ADMIN)
def reinitialiser_mot_de_passe(request, pk):
    utilisateur = get_object_or_404(Utilisateur, pk=pk)
    nouveau_mot_de_passe = generer_mot_de_passe()
    utilisateur.set_password(nouveau_mot_de_passe)
    utilisateur.doit_changer_mot_de_passe = True
    utilisateur.save(update_fields=["password", "doit_changer_mot_de_passe"])
    journaliser(request, JournalAction.TypeAction.MODIFICATION, objet=utilisateur.matricule,
                detail="Réinitialisation du mot de passe")
    messages.success(
        request,
        f"Nouveau mot de passe de {utilisateur.matricule} : {nouveau_mot_de_passe}",
    )
    return redirect("utilisateur_detail", pk=pk)
