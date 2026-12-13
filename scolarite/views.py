from django.contrib import messages
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render

from core.decorators import role_requis
from core.models import JournalAction
from core.services import journaliser
from formations.models import AnneeAcademique, Classe
from utilisateurs.models import Role

from .forms import FraisForm, InscriptionForm, PaiementForm
from .models import Frais, Inscription, Paiement, StatutInscription


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT)
def inscriptions_liste(request):
    inscriptions = Inscription.objects.select_related(
        "etudiant__utilisateur", "classe", "annee_academique", "parcours"
    )
    statut = request.GET.get("statut") or ""
    annee_id = request.GET.get("annee")
    terme = (request.GET.get("q") or "").strip()
    if statut:
        inscriptions = inscriptions.filter(statut=statut)
    if annee_id:
        inscriptions = inscriptions.filter(annee_academique_id=annee_id)
    if terme:
        inscriptions = inscriptions.filter(
            Q(etudiant__utilisateur__first_name__icontains=terme)
            | Q(etudiant__utilisateur__last_name__icontains=terme)
            | Q(etudiant__utilisateur__matricule__icontains=terme)
        )

    lignes = [
        {
            "cells": [
                i.etudiant.utilisateur.nom_complet,
                i.etudiant.utilisateur.matricule,
                i.classe.nom,
                i.classe.formation.nom,
                i.annee_academique.nom,
                i.get_statut_display(),
            ],
            "url": f"/scolarite/inscriptions/{i.pk}/",
        }
        for i in inscriptions[:500]
    ]
    return render(
        request,
        "core/liste.html",
        {
            "titre": "Scolarité — inscriptions",
            "sous_titre": f"{inscriptions.count()} inscription(s)",
            "colonnes": ["Étudiant", "Matricule", "Classe", "Formation", "Année", "Statut"],
            "lignes": lignes,
            "filtres": {
                "statuts": StatutInscription.choices,
                "statut_actif": statut,
                "annees": AnneeAcademique.objects.all(),
                "annee_active": annee_id,
                "terme": terme,
                "action": "inscriptions_liste",
            },
            "bouton": {"libelle": "Nouvelle inscription", "url": "/scolarite/inscriptions/nouvelle/"},
        },
    )


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT)
def inscription_detail(request, pk):
    inscription = get_object_or_404(
        Inscription.objects.select_related(
            "etudiant__utilisateur", "classe__formation", "annee_academique", "parcours"
        ),
        pk=pk,
    )
    paiements = inscription.etudiant.paiements.filter(frais__classe=inscription.classe).select_related(
        "frais"
    )
    return render(
        request,
        "scolarite/inscription_detail.html",
        {
            "inscription": inscription,
            "paiements": paiements,
            "documents": inscription.documents.all(),
        },
    )


@role_requis(Role.ADMIN, Role.AGENT)
def inscription_nouvelle(request):
    if request.method == "POST":
        formulaire = InscriptionForm(request.POST)
        if formulaire.is_valid():
            inscription = formulaire.save()
            journaliser(request, JournalAction.TypeAction.CREATION, objet=inscription,
                        detail="Nouvelle inscription")
            messages.success(request, "Inscription enregistrée.")
            return redirect("inscription_detail", pk=inscription.pk)
    else:
        formulaire = InscriptionForm()
    return render(request, "core/formulaire.html",
                  {"formulaire": formulaire, "titre": "Nouvelle inscription"})


@role_requis(Role.ADMIN, Role.AGENT)
def frais_liste(request):
    frais = Frais.objects.select_related("classe__formation").annotate(
        nb_paiements=Count("paiements"),
        encaisse=Sum("paiements__montant"),
    )
    lignes = [
        {
            "cells": [
                f.libelle,
                f.classe.nom,
                f.classe.formation.nom,
                f"{f.montant} FCFA",
                f"{f.encaisse or 0} FCFA",
                f.nb_paiements,
            ],
            "url": f"/scolarite/frais/{f.pk}/",
        }
        for f in frais
    ]
    return render(
        request,
        "core/liste.html",
        {
            "titre": "Frais de scolarité",
            "sous_titre": f"{frais.count()} frais paramétré(s)",
            "colonnes": ["Libellé", "Classe", "Formation", "Montant", "Encaissé", "Paiements"],
            "lignes": lignes,
            "bouton": {"libelle": "Nouveau frais", "url": "/scolarite/frais/nouveau/"},
        },
    )


@role_requis(Role.ADMIN, Role.AGENT)
def frais_detail(request, pk):
    frais = get_object_or_404(Frais.objects.select_related("classe__formation"), pk=pk)
    return render(
        request,
        "scolarite/frais_detail.html",
        {"frais": frais, "paiements": frais.paiements.select_related("etudiant__utilisateur")},
    )


@role_requis(Role.ADMIN, Role.AGENT)
def frais_nouveau(request):
    if request.method == "POST":
        formulaire = FraisForm(request.POST)
        if formulaire.is_valid():
            frais = formulaire.save()
            journaliser(request, JournalAction.TypeAction.CREATION, objet=frais, detail="Nouveau frais")
            messages.success(request, "Frais enregistré.")
            return redirect("frais_detail", pk=frais.pk)
    else:
        formulaire = FraisForm()
    return render(request, "core/formulaire.html",
                  {"formulaire": formulaire, "titre": "Nouveau frais"})


@role_requis(Role.ADMIN, Role.AGENT)
def paiements_liste(request):
    paiements = Paiement.objects.select_related("etudiant__utilisateur", "frais__classe")
    methode = request.GET.get("methode") or ""
    if methode:
        paiements = paiements.filter(methode=methode)
    total = paiements.aggregate(t=Sum("montant"))["t"] or 0
    lignes = [
        {
            "cells": [
                p.reference,
                p.etudiant.utilisateur.nom_complet,
                str(p.frais),
                f"{p.montant} FCFA",
                p.get_methode_display(),
                p.date_paiement.strftime("%d/%m/%Y"),
            ],
            "url": f"/scolarite/paiements/{p.pk}/",
        }
        for p in paiements[:500]
    ]
    return render(
        request,
        "core/liste.html",
        {
            "titre": "Paiements",
            "sous_titre": f"{paiements.count()} paiement(s) — {total} FCFA encaissés",
            "colonnes": ["Référence", "Étudiant", "Frais", "Montant", "Méthode", "Date"],
            "lignes": lignes,
            "filtres": {
                "methodes": Paiement._meta.get_field("methode").choices,
                "methode_active": methode,
                "action": "paiements_liste",
            },
            "bouton": {"libelle": "Enregistrer un paiement", "url": "/scolarite/paiements/nouveau/"},
        },
    )


@role_requis(Role.ADMIN, Role.AGENT)
def paiement_nouveau(request):
    if request.method == "POST":
        formulaire = PaiementForm(request.POST)
        if formulaire.is_valid():
            paiement = formulaire.save()
            journaliser(request, JournalAction.TypeAction.CREATION, objet=paiement.reference,
                        detail=f"Paiement de {paiement.montant} FCFA")
            messages.success(request, f"Paiement enregistré : {paiement.reference}")
            return redirect("paiement_detail", pk=paiement.pk)
    else:
        formulaire = PaiementForm()
    return render(request, "core/formulaire.html",
                  {"formulaire": formulaire, "titre": "Enregistrer un paiement"})


@role_requis(Role.ADMIN, Role.AGENT, Role.ETUDIANT, Role.PARENT)
def paiement_detail(request, pk):
    paiement = get_object_or_404(
        Paiement.objects.select_related("etudiant__utilisateur", "frais__classe"), pk=pk
    )
    return render(request, "scolarite/paiement_detail.html", {"paiement": paiement})


@role_requis(Role.ETUDIANT)
def mon_dossier(request):
    etudiant = getattr(request.user, "profil_etudiant", None)
    if etudiant is None:
        messages.error(request, "Aucun dossier étudiant n'est associé à ce compte.")
        return redirect("tableau_de_bord")
    inscriptions = etudiant.inscriptions.select_related("classe__formation", "annee_academique")
    paiements = etudiant.paiements.select_related("frais")
    return render(
        request,
        "scolarite/mon_dossier.html",
        {
            "etudiant": etudiant,
            "inscriptions": inscriptions,
            "paiements": paiements,
            "solde": etudiant.solde_du,
        },
    )


@role_requis(Role.PARENT)
def mes_enfants(request):
    parent = getattr(request.user, "profil_parent", None)
    if parent is None:
        messages.error(request, "Aucun profil parent n'est associé à ce compte.")
        return redirect("tableau_de_bord")
    return render(
        request,
        "scolarite/mes_enfants.html",
        {"parent": parent, "enfants": parent.enfants.select_related("utilisateur")},
    )
