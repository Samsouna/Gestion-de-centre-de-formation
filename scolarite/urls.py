from django.urls import path

from . import views

urlpatterns = [
    path("scolarite/inscriptions/", views.inscriptions_liste, name="inscriptions_liste"),
    path("scolarite/inscriptions/nouvelle/", views.inscription_nouvelle, name="inscription_nouvelle"),
    path("scolarite/inscriptions/<int:pk>/", views.inscription_detail, name="inscription_detail"),
    path("scolarite/frais/", views.frais_liste, name="frais_liste"),
    path("scolarite/frais/nouveau/", views.frais_nouveau, name="frais_nouveau"),
    path("scolarite/frais/<int:pk>/", views.frais_detail, name="frais_detail"),
    path("scolarite/paiements/", views.paiements_liste, name="paiements_liste"),
    path("scolarite/paiements/nouveau/", views.paiement_nouveau, name="paiement_nouveau"),
    path("scolarite/paiements/<int:pk>/", views.paiement_detail, name="paiement_detail"),
    path("mon-dossier/", views.mon_dossier, name="mon_dossier"),
    path("mes-enfants/", views.mes_enfants, name="mes_enfants"),
]
