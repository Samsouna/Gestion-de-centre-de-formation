from django.urls import path

from . import views

urlpatterns = [
    path("emploi-du-temps/", views.emploi_du_temps, name="emploi_du_temps"),
    path("cours/mes-enseignements/", views.mes_enseignements, name="mes_enseignements"),
    path("cours/evaluations/", views.evaluations_liste, name="evaluations_liste"),
    path("cours/evaluations/nouvelle/", views.evaluation_nouvelle, name="evaluation_nouvelle"),
    path("cours/evaluations/<int:pk>/", views.evaluation_detail, name="evaluation_detail"),
    path("cours/mes-notes/", views.mes_notes, name="mes_notes"),
    path("cours/matieres/", views.matieres_liste, name="matieres_liste"),
    path("cours/matieres/nouvelle/", views.matiere_nouvelle, name="matiere_nouvelle"),
    path("cours/salles/", views.salles_liste, name="salles_liste"),
    path("cours/salles/nouvelle/", views.salle_nouvelle, name="salle_nouvelle"),
    path("cours/seances/nouvelle/", views.seance_nouvelle, name="seance_nouvelle"),
    path("cours/seances/<int:pk>/", views.seance_detail, name="seance_detail"),
]
