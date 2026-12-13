from django.urls import path

from . import views

urlpatterns = [
    path("formations/", views.formations_liste, name="formations_liste"),
    path("formations/nouvelle/", views.formation_nouvelle, name="formation_nouvelle"),
    path("formations/<int:pk>/", views.formation_detail, name="formation_detail"),
    path("parcours/", views.parcours_liste, name="parcours_liste"),
    path("parcours/nouveau/", views.parcours_nouveau, name="parcours_nouveau"),
    path("parcours/<int:pk>/", views.parcours_detail, name="parcours_detail"),
    path("classes/", views.classes_liste, name="classes_liste"),
    path("classes/nouvelle/", views.classe_nouvelle, name="classe_nouvelle"),
    path("classes/<int:pk>/", views.classe_detail, name="classe_detail"),
    path("annees/", views.annees_liste, name="annees_liste"),
    path("annees/nouvelle/", views.annee_nouvelle, name="annee_nouvelle"),
    path("types/nouveau/", views.type_formation_nouveau, name="type_formation_nouveau"),
    path("specialisations/nouvelle/", views.specification_nouvelle, name="specification_nouvelle"),
]
