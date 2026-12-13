from django.contrib import messages
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render

from core.decorators import role_requis
from core.models import JournalAction
from core.services import journaliser
from utilisateurs.models import Role

from .forms import (
    AnneeAcademiqueForm,
    ClasseForm,
    FormationForm,
    ParcoursForm,
    SpecificationForm,
    TypeFormationForm,
)
from .models import AnneeAcademique, Classe, Formation, Parcours, Specification, TypeFormation


def _creer(request, formulaire_classe, titre, retour):
    if request.method == "POST":
        formulaire = formulaire_classe(request.POST)
        if formulaire.is_valid():
            objet = formulaire.save()
            journaliser(request, JournalAction.TypeAction.CREATION, objet=objet, detail=titre)
            messages.success(request, f"{titre} enregistré(e) : {objet}")
            return redirect(retour)
    else:
        formulaire = formulaire_classe()
    return render(request, "core/formulaire.html", {"formulaire": formulaire, "titre": titre})


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT, Role.ETUDIANT, Role.PARENT)
def formations_liste(request):
    formations = Formation.objects.select_related("parcours__type_formation").annotate(
        nb_classes=Count("classes", distinct=True)
    )
    type_id = request.GET.get("type")
    terme = (request.GET.get("q") or "").strip()
    if type_id:
        formations = formations.filter(parcours__type_formation_id=type_id)
    if terme:
        formations = formations.filter(nom__icontains=terme)

    lignes = [
        {
            "cells": [
                f.nom,
                f.parcours.type_formation.nom,
                f.parcours.nom,
                f"{f.duree} mois",
                f.nb_classes,
            ],
            "url": f"/formations/{f.pk}/",
        }
        for f in formations
    ]
    return render(
        request,
        "core/liste.html",
        {
            "titre": "Gestion des formations",
            "sous_titre": f"{formations.count()} formation(s)",
            "colonnes": ["Formation", "Type", "Parcours", "Durée", "Classes"],
            "lignes": lignes,
            "filtres": {
                "types": TypeFormation.objects.all(),
                "type_actif": type_id,
                "terme": terme,
                "action": "formations_liste",
            },
            "bouton": {"libelle": "Nouvelle formation", "url": "/formations/nouvelle/"},
        },
    )


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT, Role.ETUDIANT, Role.PARENT)
def formation_detail(request, pk):
    formation = get_object_or_404(
        Formation.objects.select_related("parcours__type_formation"), pk=pk
    )
    classes = formation.classes.select_related("annee_academique").annotate(
        nb_inscrits=Count("inscriptions")
    )
    return render(
        request,
        "formations/formation_detail.html",
        {"formation": formation, "classes": classes},
    )


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT, Role.ETUDIANT, Role.PARENT)
def parcours_liste(request):
    parcours = Parcours.objects.select_related("type_formation", "specification").annotate(
        nb_formations=Count("formations", distinct=True)
    )
    lignes = [
        {
            "cells": [
                p.nom,
                p.type_formation.nom,
                p.specification.nom if p.specification else "—",
                p.code_serie or "—",
                p.nb_formations,
            ],
            "url": f"/parcours/{p.pk}/",
        }
        for p in parcours
    ]
    return render(
        request,
        "core/liste.html",
        {
            "titre": "Parcours",
            "sous_titre": f"{parcours.count()} parcours",
            "colonnes": ["Parcours", "Type", "Spécialisation", "Série", "Formations"],
            "lignes": lignes,
            "bouton": {"libelle": "Nouveau parcours", "url": "/parcours/nouveau/"},
        },
    )


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT, Role.ETUDIANT, Role.PARENT)
def parcours_detail(request, pk):
    parcours = get_object_or_404(Parcours.objects.select_related("type_formation"), pk=pk)
    return render(
        request,
        "formations/parcours_detail.html",
        {"parcours": parcours, "formations": parcours.formations.all()},
    )


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT, Role.ETUDIANT, Role.PARENT)
def classes_liste(request):
    classes = Classe.objects.select_related("formation", "annee_academique").annotate(
        nb_inscrits=Count("inscriptions"),
        total_frais=Sum("frais__montant"),
    )
    annee_id = request.GET.get("annee")
    if annee_id:
        classes = classes.filter(annee_academique_id=annee_id)
    lignes = [
        {
            "cells": [
                c.nom,
                c.formation.nom,
                c.annee_academique.nom,
                c.nb_inscrits,
                f"{c.total_frais or 0} FCFA",
            ],
            "url": f"/classes/{c.pk}/",
        }
        for c in classes
    ]
    return render(
        request,
        "core/liste.html",
        {
            "titre": "Classes",
            "sous_titre": f"{classes.count()} classe(s)",
            "colonnes": ["Classe", "Formation", "Année", "Inscrits", "Frais cumulés"],
            "lignes": lignes,
            "filtres": {
                "annees": AnneeAcademique.objects.all(),
                "annee_active": annee_id,
                "action": "classes_liste",
            },
            "bouton": {"libelle": "Nouvelle classe", "url": "/classes/nouvelle/"},
        },
    )


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT, Role.ETUDIANT, Role.PARENT)
def classe_detail(request, pk):
    classe = get_object_or_404(
        Classe.objects.select_related("formation__parcours", "annee_academique"), pk=pk
    )
    inscriptions = classe.inscriptions.select_related("etudiant__utilisateur").order_by(
        "etudiant__utilisateur__last_name"
    )
    return render(
        request,
        "formations/classe_detail.html",
        {
            "classe": classe,
            "inscriptions": inscriptions,
            "frais": classe.frais.all(),
            "matieres": classe.matieres_classes.select_related("matiere"),
        },
    )


@role_requis(Role.ADMIN, Role.AGENT)
def annees_liste(request):
    annees = AnneeAcademique.objects.annotate(nb_classes=Count("classes", distinct=True))
    lignes = [
        {
            "cells": [
                a.nom,
                a.date_debut.strftime("%d/%m/%Y"),
                a.date_fin.strftime("%d/%m/%Y"),
                a.nb_classes,
                "En cours" if a.est_courante else "—",
            ],
            "url": None,
        }
        for a in annees
    ]
    return render(
        request,
        "core/liste.html",
        {
            "titre": "Années académiques",
            "sous_titre": f"{annees.count()} année(s)",
            "colonnes": ["Année", "Début", "Fin", "Classes", "État"],
            "lignes": lignes,
            "bouton": {"libelle": "Nouvelle année", "url": "/annees/nouvelle/"},
        },
    )


@role_requis(Role.ADMIN, Role.AGENT)
def annee_nouvelle(request):
    return _creer(request, AnneeAcademiqueForm, "Année académique", "annees_liste")


@role_requis(Role.ADMIN, Role.AGENT)
def type_formation_nouveau(request):
    return _creer(request, TypeFormationForm, "Type de formation", "formations_liste")


@role_requis(Role.ADMIN, Role.AGENT)
def specification_nouvelle(request):
    return _creer(request, SpecificationForm, "Spécialisation", "parcours_liste")


@role_requis(Role.ADMIN, Role.AGENT)
def parcours_nouveau(request):
    return _creer(request, ParcoursForm, "Parcours", "parcours_liste")


@role_requis(Role.ADMIN, Role.AGENT)
def formation_nouvelle(request):
    return _creer(request, FormationForm, "Formation", "formations_liste")


@role_requis(Role.ADMIN, Role.AGENT)
def classe_nouvelle(request):
    return _creer(request, ClasseForm, "Classe", "classes_liste")
