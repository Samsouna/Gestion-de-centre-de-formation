from django.urls import path

from . import views

urlpatterns = [
    path("", views.liste, name="utilisateurs_liste"),
    path("nouveau/", views.nouveau, name="utilisateur_nouveau"),
    path("<uuid:pk>/", views.detail, name="utilisateur_detail"),
    path("<uuid:pk>/modifier/", views.modifier, name="utilisateur_modifier"),
    path("<uuid:pk>/basculer/", views.basculer, name="utilisateur_basculer"),
    path("<uuid:pk>/mot-de-passe/", views.reinitialiser_mot_de_passe, name="utilisateur_mot_de_passe"),
]
