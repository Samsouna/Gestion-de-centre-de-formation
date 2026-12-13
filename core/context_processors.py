"""Éléments partagés par toutes les applications : contexte, backends, utilitaires."""

from django.conf import settings


def navigation(request):
    """Injecte le menu latéral, adapté au rôle de l'utilisateur connecté."""
    utilisateur = getattr(request, "user", None)
    if not utilisateur or not utilisateur.is_authenticated:
        return {"menu": [], "nom_application": settings.NOM_APPLICATION}

    menu = [{"titre": "Tableau de bord", "url_name": "tableau_de_bord", "icone": "bi-speedometer2"}]

    if utilisateur.est_admin or utilisateur.est_agent:
        menu += [
            {"titre": "Gestion des utilisateurs", "url_name": "utilisateurs_liste", "icone": "bi-people"},
            {"titre": "Gestion des formations", "url_name": "formations_liste", "icone": "bi-diagram-3"},
            {"titre": "Scolarité", "url_name": "inscriptions_liste", "icone": "bi-journal-check"},
            {"titre": "Emploi du temps", "url_name": "emploi_du_temps", "icone": "bi-calendar-week"},
            {"titre": "Notes & évaluations", "url_name": "evaluations_liste", "icone": "bi-clipboard-data"},
        ]

    if utilisateur.est_enseignant:
        menu += [
            {"titre": "Mes enseignements", "url_name": "mes_enseignements", "icone": "bi-easel"},
            {"titre": "Emploi du temps", "url_name": "emploi_du_temps", "icone": "bi-calendar-week"},
            {"titre": "Notes & évaluations", "url_name": "evaluations_liste", "icone": "bi-clipboard-data"},
        ]

    if utilisateur.est_etudiant:
        menu += [
            {"titre": "Mon dossier", "url_name": "mon_dossier", "icone": "bi-person-vcard"},
            {"titre": "Mes notes", "url_name": "mes_notes", "icone": "bi-clipboard-data"},
            {"titre": "Emploi du temps", "url_name": "emploi_du_temps", "icone": "bi-calendar-week"},
        ]

    if utilisateur.est_parent:
        menu += [{"titre": "Mes enfants", "url_name": "mes_enfants", "icone": "bi-person-hearts"}]

    if utilisateur.est_admin:
        menu += [{"titre": "Journal d'audit", "url_name": "journal", "icone": "bi-shield-check"}]

    return {"menu": menu, "nom_application": settings.NOM_APPLICATION, "nom_centre": settings.NOM_CENTRE}
