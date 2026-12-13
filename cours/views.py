from datetime import datetime, timedelta

from django.contrib import messages
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.decorators import role_requis
from core.models import JournalAction
from core.services import journaliser
from utilisateurs.models import Role

from .forms import EvaluationForm, MatiereForm, SalleForm, SeanceForm
from .models import (
    Enseignement,
    Evaluation,
    Matiere,
    Note,
    Presence,
    Salle,
    Seance,
    StatutPresence,
)


def _semaine_demandee(request):
    valeur = request.GET.get("semaine")
    if valeur:
        try:
            return datetime.strptime(valeur, "%Y-%m-%d").date()
        except ValueError:
            pass
    aujourd_hui = timezone.localdate()
    return aujourd_hui - timedelta(days=aujourd_hui.weekday())


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT, Role.ETUDIANT, Role.PARENT)
def emploi_du_temps(request):
    lundi = _semaine_demandee(request)
    dimanche = lundi + timedelta(days=6)
    seances = Seance.objects.filter(date__range=(lundi, dimanche)).select_related(
        "enseignement__matiere_classe__matiere",
        "enseignement__matiere_classe__classe",
        "enseignement__enseignant__utilisateur",
        "salle",
    )
    utilisateur = request.user
    if utilisateur.est_enseignant:
        seances = seances.filter(enseignement__enseignant=utilisateur.profil_enseignant)
    elif utilisateur.est_etudiant:
        seances = seances.filter(enseignement__matiere_classe__classe__inscriptions__etudiant=utilisateur.profil_etudiant)
    elif utilisateur.est_parent:
        enfants = utilisateur.profil_parent.enfants.all()
        seances = seances.filter(enseignement__matiere_classe__classe__inscriptions__etudiant__in=enfants)

    jours = [lundi + timedelta(days=i) for i in range(7)]
    heures = list(range(7, 21))
    grille = {}
    for seance in seances.distinct():
        for heure in heures:
            if seance.heure_debut.hour <= heure < max(seance.heure_fin.hour, seance.heure_debut.hour + 1):
                grille.setdefault((seance.date, heure), []).append(seance)

    lignes_grille = []
    for heure in heures:
        lignes_grille.append(
            {
                "heure": heure,
                "cellules": [
                    {"jour": jour, "seances": grille.get((jour, heure), [])} for jour in jours
                ],
            }
        )

    return render(
        request,
        "cours/emploi_du_temps.html",
        {
            "lundi": lundi,
            "dimanche": dimanche,
            "jours": jours,
            "lignes_grille": lignes_grille,
            "precedente": lundi - timedelta(days=7),
            "suivante": lundi + timedelta(days=7),
            "seances": seances.distinct(),
        },
    )


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT)
def mes_enseignements(request):
    enseignant = getattr(request.user, "profil_enseignant", None)
    if request.user.est_enseignant and enseignant is None:
        messages.error(request, "Aucun profil enseignant n'est associé à ce compte.")
        return redirect("tableau_de_bord")
    enseignements = Enseignement.objects.select_related(
        "matiere_classe__matiere", "matiere_classe__classe__formation",
        "enseignant__utilisateur", "annee_academique",
    )
    if request.user.est_enseignant:
        enseignements = enseignements.filter(enseignant=enseignant)
    return render(request, "cours/mes_enseignements.html", {"enseignements": enseignements})


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT)
def evaluations_liste(request):
    evaluations = Evaluation.objects.select_related(
        "enseignement__matiere_classe__matiere", "enseignement__matiere_classe__classe"
    ).annotate(nb_notes=Count("notes"))
    if request.user.est_enseignant:
        evaluations = evaluations.filter(enseignement__enseignant=request.user.profil_enseignant)
    return render(
        request,
        "cours/evaluations_liste.html",
        {"evaluations": evaluations, "peut_creer": request.user.est_admin or request.user.est_agent
         or request.user.est_enseignant},
    )


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT)
def evaluation_detail(request, pk):
    evaluation = get_object_or_404(
        Evaluation.objects.select_related(
            "enseignement__matiere_classe__matiere",
            "enseignement__matiere_classe__classe",
        ),
        pk=pk,
    )
    if request.user.est_enseignant and evaluation.enseignement.enseignant_id != request.user.profil_enseignant.pk:
        messages.error(request, "Vous ne pouvez pas noter une évaluation qui ne vous appartient pas.")
        return redirect("evaluations_liste")

    classe = evaluation.enseignement.classe
    etudiants = [
        ins.etudiant
        for ins in classe.inscriptions.select_related("etudiant__utilisateur").filter(statut="VALIDEE")
    ]
    notes = {n.etudiant_id: n for n in evaluation.notes.all()}

    if request.method == "POST":
        enregistrees = 0
        for etudiant in etudiants:
            valeur = (request.POST.get(f"note_{etudiant.pk}") or "").strip()
            if not valeur:
                continue
            try:
                note = float(valeur.replace(",", "."))
            except ValueError:
                messages.error(request, f"Valeur invalide pour {etudiant.utilisateur.nom_complet}.")
                continue
            if note < 0 or note > evaluation.bareme:
                messages.error(
                    request,
                    f"La note de {etudiant.utilisateur.nom_complet} doit être entre 0 et {evaluation.bareme}.",
                )
                continue
            Note.objects.update_or_create(
                evaluation=evaluation, etudiant=etudiant, defaults={"note": note}
            )
            enregistrees += 1
        journaliser(request, JournalAction.TypeAction.MODIFICATION, objet=evaluation,
                    detail=f"{enregistrees} note(s) saisie(s)")
        messages.success(request, f"{enregistrees} note(s) enregistrée(s).")
        return redirect("evaluation_detail", pk=evaluation.pk)

    lignes = [
        {"etudiant": e, "note": notes.get(e.pk), "valeur": notes.get(e.pk).note if notes.get(e.pk) else ""}
        for e in etudiants
    ]
    return render(
        request,
        "cours/evaluation_detail.html",
        {
            "evaluation": evaluation,
            "lignes": lignes,
            "moyenne": evaluation.moyenne,
            "classe": classe,
        },
    )


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT)
def evaluation_nouvelle(request):
    if request.method == "POST":
        formulaire = EvaluationForm(request.POST)
        if request.user.est_enseignant:
            formulaire.fields["enseignement"].queryset = formulaire.fields["enseignement"].queryset.filter(
                enseignant=request.user.profil_enseignant
            )
        if formulaire.is_valid():
            evaluation = formulaire.save()
            journaliser(request, JournalAction.TypeAction.CREATION, objet=evaluation,
                        detail="Nouvelle évaluation")
            messages.success(request, "Évaluation créée.")
            return redirect("evaluation_detail", pk=evaluation.pk)
    else:
        formulaire = EvaluationForm()
        if request.user.est_enseignant:
            formulaire.fields["enseignement"].queryset = formulaire.fields["enseignement"].queryset.filter(
                enseignant=request.user.profil_enseignant
            )
    return render(request, "core/formulaire.html",
                  {"formulaire": formulaire, "titre": "Nouvelle évaluation"})


@role_requis(Role.ETUDIANT)
def mes_notes(request):
    etudiant = getattr(request.user, "profil_etudiant", None)
    if etudiant is None:
        messages.error(request, "Aucun dossier étudiant n'est associé à ce compte.")
        return redirect("tableau_de_bord")
    notes = etudiant.notes.select_related(
        "evaluation__enseignement__matiere_classe__matiere"
    ).order_by("evaluation__date")
    par_matiere = {}
    for note in notes:
        matiere = note.evaluation.enseignement.matiere
        par_matiere.setdefault(matiere, []).append(note)

    moyennes = [
        {
            "matiere": matiere,
            "notes": valeurs,
            "moyenne": round(sum(float(n.note) for n in valeurs) / len(valeurs), 2),
        }
        for matiere, valeurs in par_matiere.items()
    ]
    moyenne_generale = (
        round(sum(m["moyenne"] for m in moyennes) / len(moyennes), 2) if moyennes else None
    )
    return render(
        request,
        "cours/mes_notes.html",
        {"etudiant": etudiant, "moyennes": moyennes, "moyenne_generale": moyenne_generale},
    )


@role_requis(Role.ADMIN, Role.AGENT)
def matieres_liste(request):
    matieres = Matiere.objects.annotate(nb_classes=Count("matieres_classes", distinct=True))
    lignes = [
        {
            "cells": [m.code, m.nom, m.nb_classes, (m.description or "—")[:60]],
            "url": None,
        }
        for m in matieres
    ]
    return render(
        request,
        "core/liste.html",
        {
            "titre": "Matières",
            "sous_titre": f"{matieres.count()} matière(s)",
            "colonnes": ["Code", "Matière", "Classes", "Description"],
            "lignes": lignes,
            "bouton": {"libelle": "Nouvelle matière", "url": "/cours/matieres/nouvelle/"},
        },
    )


@role_requis(Role.ADMIN, Role.AGENT)
def matiere_nouvelle(request):
    if request.method == "POST":
        formulaire = MatiereForm(request.POST)
        if formulaire.is_valid():
            matiere = formulaire.save()
            journaliser(request, JournalAction.TypeAction.CREATION, objet=matiere,
                        detail="Nouvelle matière")
            messages.success(request, "Matière créée.")
            return redirect("matieres_liste")
    else:
        formulaire = MatiereForm()
    return render(request, "core/formulaire.html",
                  {"formulaire": formulaire, "titre": "Nouvelle matière"})


@role_requis(Role.ADMIN, Role.AGENT)
def salles_liste(request):
    salles = Salle.objects.all()
    lignes = [
        {
            "cells": [s.nom, s.get_type_display(), s.capacite, s.batiment or "—",
                      "Oui" if s.est_active else "Non"],
            "url": None,
        }
        for s in salles
    ]
    return render(
        request,
        "core/liste.html",
        {
            "titre": "Salles",
            "sous_titre": f"{salles.count()} salle(s)",
            "colonnes": ["Salle", "Type", "Capacité", "Bâtiment", "Active"],
            "lignes": lignes,
            "bouton": {"libelle": "Nouvelle salle", "url": "/cours/salles/nouvelle/"},
        },
    )


@role_requis(Role.ADMIN, Role.AGENT)
def salle_nouvelle(request):
    if request.method == "POST":
        formulaire = SalleForm(request.POST)
        if formulaire.is_valid():
            salle = formulaire.save()
            journaliser(request, JournalAction.TypeAction.CREATION, objet=salle,
                        detail="Nouvelle salle")
            messages.success(request, "Salle créée.")
            return redirect("salles_liste")
    else:
        formulaire = SalleForm()
    return render(request, "core/formulaire.html",
                  {"formulaire": formulaire, "titre": "Nouvelle salle"})


@role_requis(Role.ADMIN, Role.AGENT)
def seance_nouvelle(request):
    if request.method == "POST":
        formulaire = SeanceForm(request.POST)
        if formulaire.is_valid():
            seance = formulaire.save()
            journaliser(request, JournalAction.TypeAction.CREATION, objet=seance,
                        detail="Nouvelle séance")
            messages.success(request, "Séance planifiée.")
            return redirect("emploi_du_temps")
    else:
        formulaire = SeanceForm()
    return render(request, "core/formulaire.html",
                  {"formulaire": formulaire, "titre": "Planifier une séance"})


@role_requis(Role.ADMIN, Role.AGENT, Role.ENSEIGNANT)
def seance_detail(request, pk):
    seance = get_object_or_404(
        Seance.objects.select_related(
            "enseignement__matiere_classe__matiere",
            "enseignement__matiere_classe__classe",
        ),
        pk=pk,
    )
    classe = seance.enseignement.classe
    inscriptions = classe.inscriptions.filter(statut="VALIDEE").select_related("etudiant__utilisateur")
    presences = {p.etudiant_id: p for p in seance.presences.all()}

    if request.method == "POST":
        for ligne in inscriptions:
            statut = request.POST.get(f"statut_{ligne.etudiant.pk}")
            if statut in StatutPresence.values:
                Presence.objects.update_or_create(
                    seance=seance, etudiant=ligne.etudiant, defaults={"statut": statut}
                )
        journaliser(request, JournalAction.TypeAction.MODIFICATION, objet=seance,
                    detail="Feuille de présence enregistrée")
        messages.success(request, "Présences enregistrées.")
        return redirect("seance_detail", pk=seance.pk)

    return render(
        request,
        "cours/seance_detail.html",
        {
            "seance": seance,
            "classe": classe,
            "lignes": [
                {"inscription": i, "presence": presences.get(i.etudiant_id)} for i in inscriptions
            ],
            "statuts": StatutPresence.choices,
        },
    )
