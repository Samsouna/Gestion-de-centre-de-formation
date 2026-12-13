from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import ReadOnlyPasswordHashField

from .models import (
    AdminSysteme,
    AgentAdministration,
    Enseignant,
    Etudiant,
    FonctionAgent,
    Genre,
    Parent,
    Specialite,
    Utilisateur,
)


class UtilisateurCreationForm(forms.ModelForm):
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirmation", widget=forms.PasswordInput)

    class Meta:
        model = Utilisateur
        fields = ["matricule", "first_name", "last_name", "email", "role", "genre"]

    def clean_password2(self):
        if self.cleaned_data["password1"] != self.cleaned_data["password2"]:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        return self.cleaned_data["password2"]

    def save(self, commit=True):
        utilisateur = super().save(commit=False)
        utilisateur.set_password(self.cleaned_data["password1"])
        if commit:
            utilisateur.save()
        return utilisateur


class UtilisateurModificationForm(forms.ModelForm):
    password = ReadOnlyPasswordHashField(label="Mot de passe")

    class Meta:
        model = Utilisateur
        fields = "__all__"


@admin.register(Utilisateur)
class UtilisateurAdmin(BaseUserAdmin):
    add_form = UtilisateurCreationForm
    form = UtilisateurModificationForm
    model = Utilisateur
    list_display = ("matricule", "nom_complet", "role", "email", "telephone", "is_active")
    list_filter = ("role", "is_active", "is_staff", "genre")
    search_fields = ("matricule", "first_name", "last_name", "email")
    ordering = ("last_name", "first_name")
    fieldsets = (
        (None, {"fields": ("matricule", "password")}),
        ("Identité", {"fields": ("first_name", "last_name", "genre", "date_nais")}),
        ("Contact", {"fields": ("email", "telephone")}),
        ("Rôle et droits", {"fields": ("role", "is_active", "is_staff", "is_superuser",
                                       "doit_changer_mot_de_passe", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_inscription")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("matricule", "first_name", "last_name", "email", "role", "genre",
                       "password1", "password2"),
        }),
    )
    readonly_fields = ("date_inscription", "last_login")


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ("code", "libelle", "est_par_defaut")
    list_editable = ("est_par_defaut",)
    search_fields = ("code", "libelle")


@admin.register(FonctionAgent)
class FonctionAgentAdmin(admin.ModelAdmin):
    list_display = ("code", "nom", "role")
    search_fields = ("code", "nom")
    filter_horizontal = ("permissions",)


@admin.register(Specialite)
class SpecialiteAdmin(admin.ModelAdmin):
    list_display = ("nom",)
    search_fields = ("nom",)


@admin.register(AdminSysteme)
class AdminSystemeAdmin(admin.ModelAdmin):
    list_display = ("utilisateur",)
    search_fields = ("utilisateur__matricule", "utilisateur__last_name")


@admin.register(AgentAdministration)
class AgentAdministrationAdmin(admin.ModelAdmin):
    list_display = ("utilisateur",)
    filter_horizontal = ("fonctions",)
    search_fields = ("utilisateur__matricule", "utilisateur__last_name")


@admin.register(Enseignant)
class EnseignantAdmin(admin.ModelAdmin):
    list_display = ("utilisateur", "autres_specialites")
    filter_horizontal = ("specialites",)
    search_fields = ("utilisateur__matricule", "utilisateur__last_name")


@admin.register(Etudiant)
class EtudiantAdmin(admin.ModelAdmin):
    list_display = ("utilisateur",)
    search_fields = ("utilisateur__matricule", "utilisateur__last_name")


@admin.register(Parent)
class ParentAdmin(admin.ModelAdmin):
    list_display = ("utilisateur",)
    filter_horizontal = ("enfants",)
    search_fields = ("utilisateur__matricule", "utilisateur__last_name")
