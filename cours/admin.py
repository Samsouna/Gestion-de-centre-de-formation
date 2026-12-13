from django.contrib import admin

from .models import (
    Enseignement,
    Evaluation,
    Matiere,
    MatiereClasse,
    Note,
    Presence,
    Salle,
    Seance,
)


@admin.register(Salle)
class SalleAdmin(admin.ModelAdmin):
    list_display = ("nom", "type", "capacite", "batiment", "est_active")
    list_filter = ("type", "est_active")
    search_fields = ("nom", "batiment")


@admin.register(Matiere)
class MatiereAdmin(admin.ModelAdmin):
    list_display = ("code", "nom")
    search_fields = ("code", "nom")


@admin.register(MatiereClasse)
class MatiereClasseAdmin(admin.ModelAdmin):
    list_display = ("matiere", "classe", "coefficient", "volume_horaire")
    list_filter = ("classe__formation",)
    search_fields = ("matiere__nom", "classe__nom")


@admin.register(Enseignement)
class EnseignementAdmin(admin.ModelAdmin):
    list_display = ("enseignant", "matiere_classe", "annee_academique")
    list_filter = ("annee_academique",)
    search_fields = ("enseignant__utilisateur__last_name", "matiere_classe__matiere__nom")


class NoteInline(admin.TabularInline):
    model = Note
    extra = 0


@admin.register(Evaluation)
class EvaluationAdmin(admin.ModelAdmin):
    list_display = ("titre", "enseignement", "type", "date", "bareme")
    list_filter = ("type", "date")
    search_fields = ("titre", "enseignement__matiere_classe__matiere__nom")
    inlines = [NoteInline]


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("etudiant", "evaluation", "note")
    list_filter = ("evaluation__type",)
    search_fields = ("etudiant__utilisateur__last_name",)


@admin.register(Seance)
class SeanceAdmin(admin.ModelAdmin):
    list_display = ("date", "heure_debut", "heure_fin", "enseignement", "salle", "type_cours")
    list_filter = ("type_cours", "date", "salle")
    search_fields = ("enseignement__matiere_classe__matiere__nom",)


@admin.register(Presence)
class PresenceAdmin(admin.ModelAdmin):
    list_display = ("seance", "etudiant", "statut")
    list_filter = ("statut",)
