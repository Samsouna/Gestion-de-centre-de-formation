from django.urls import path

from . import views

urlpatterns = [
    path("", views.tableau_de_bord, name="tableau_de_bord"),
    path("connexion/", views.ConnexionView.as_view(), name="connexion"),
    path("deconnexion/", views.deconnexion, name="deconnexion"),
    path("profil/", views.profil, name="profil"),
    path("profil/mot-de-passe/", views.ChangerMotDePasseView.as_view(), name="changer_mot_de_passe"),
    path("journal/", views.journal, name="journal"),
    path("recherche/", views.recherche, name="recherche"),
]
