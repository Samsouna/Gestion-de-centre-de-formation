from django.contrib import admin

from .models import AnneeAcademique, Classe, Formation, Parcours, Specification, TypeFormation


@admin.register(TypeFormation)
class TypeFormationAdmin(admin.ModelAdmin):
    list_display = ("code", "nom")
    search_fields = ("code", "nom")


@admin.register(Specification)
class SpecificationAdmin(admin.ModelAdmin):
    list_display = ("code", "nom")
    search_fields = ("code", "nom")


@admin.register(Parcours)
class ParcoursAdmin(admin.ModelAdmin):
    list_display = ("nom", "type_formation", "specification", "code_serie", "diplome_final")
    list_filter = ("type_formation", "specification")
    search_fields = ("nom", "code_serie")


@admin.register(Formation)
class FormationAdmin(admin.ModelAdmin):
    list_display = ("nom", "parcours", "duree", "est_professionnelle", "avec_classes")
    list_filter = ("est_professionnelle", "avec_classes", "parcours__type_formation")
    search_fields = ("nom", "parcours__nom")


@admin.register(Classe)
class ClasseAdmin(admin.ModelAdmin):
    list_display = ("nom", "formation", "annee_academique", "ordre")
    list_filter = ("annee_academique", "formation__parcours__type_formation")
    search_fields = ("nom", "formation__nom")


@admin.register(AnneeAcademique)
class AnneeAcademiqueAdmin(admin.ModelAdmin):
    list_display = ("nom", "date_debut", "date_fin", "classes_standards_creees")
    search_fields = ("nom",)
