from django.contrib import admin

from .models import Document, DocumentInscription, Frais, Inscription, Paiement


class DocumentInscriptionInline(admin.TabularInline):
    model = DocumentInscription
    extra = 0


@admin.register(Inscription)
class InscriptionAdmin(admin.ModelAdmin):
    list_display = ("etudiant", "classe", "annee_academique", "statut", "date_inscription")
    list_filter = ("statut", "annee_academique", "classe__formation")
    search_fields = ("etudiant__utilisateur__matricule", "etudiant__utilisateur__last_name")
    autocomplete_fields = ("etudiant",)
    inlines = [DocumentInscriptionInline]


@admin.register(Frais)
class FraisAdmin(admin.ModelAdmin):
    list_display = ("libelle", "classe", "montant", "recurrent", "actif")
    list_filter = ("actif", "recurrent", "classe__formation")
    search_fields = ("libelle", "classe__nom")


@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    list_display = ("reference", "etudiant", "frais", "montant", "methode", "date_paiement")
    list_filter = ("methode", "date_paiement")
    search_fields = ("reference", "etudiant__utilisateur__last_name")
    readonly_fields = ("reference",)


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("titre", "type", "auteur", "date_upload")
    list_filter = ("type",)
    search_fields = ("titre",)


@admin.register(DocumentInscription)
class DocumentInscriptionAdmin(admin.ModelAdmin):
    list_display = ("inscription", "type_document", "date_depot")
    list_filter = ("type_document",)
