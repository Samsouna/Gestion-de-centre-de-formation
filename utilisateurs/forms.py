from core.mixins import BootstrapFormMixin

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from formations.models import AnneeAcademique, Classe, Parcours

from .models import (
    FonctionAgent,
    Genre,
    Role,
    Specialite,
    Utilisateur,
    Etudiant,
)


class ConnexionForm(BootstrapFormMixin, AuthenticationForm):
    username = forms.CharField(
        label="Matricule ou email",
        widget=forms.TextInput(attrs={"autofocus": True, "placeholder": "ETU-XXXXXX"}),
    )
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={"placeholder": "••••••••"}),
    )


class NouvelUtilisateurForm(BootstrapFormMixin, forms.Form):
    """Formulaire unique de création de compte, adapté au rôle choisi."""

    role = forms.ChoiceField(label="Rôle", choices=Role.choices)
    genre = forms.ModelChoiceField(label="Genre", queryset=Genre.objects.all())
    first_name = forms.CharField(label="Prénom", max_length=150)
    last_name = forms.CharField(label="Nom", max_length=150)
    email = forms.EmailField(label="Email", required=False)
    telephone = forms.CharField(label="Téléphone", max_length=20, required=False)
    date_nais = forms.DateField(
        label="Date de naissance",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    mot_de_passe = forms.CharField(
        label="Mot de passe",
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Laisser vide pour générer"}),
        help_text="Laisser vide pour générer un mot de passe fort automatiquement.",
    )

    # Champs conditionnels
    fonctions = forms.ModelMultipleChoiceField(
        label="Fonctions", queryset=FonctionAgent.objects.all(), required=False
    )
    specialites = forms.ModelMultipleChoiceField(
        label="Spécialités", queryset=Specialite.objects.all(), required=False
    )
    enfants = forms.ModelMultipleChoiceField(
        label="Enfants", queryset=Etudiant.objects.select_related("utilisateur"), required=False
    )

    annee_academique = forms.ModelChoiceField(
        label="Année académique", queryset=AnneeAcademique.objects.all(), required=False
    )
    parcours = forms.ModelChoiceField(
        label="Parcours", queryset=Parcours.objects.select_related("type_formation"), required=False
    )
    classe = forms.ModelChoiceField(
        label="Classe", queryset=Classe.objects.select_related("formation", "annee_academique"),
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["genre"].initial = Genre.objects.filter(est_par_defaut=True).first()

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if email and Utilisateur.objects.filter(email__iexact=email).exists():
            raise ValidationError("Un compte utilise déjà cette adresse email (RG23).")
        return email

    def clean(self):
        donnees = super().clean()
        role = donnees.get("role")

        if role == Role.ETUDIANT:
            for champ in ("annee_academique", "parcours", "classe"):
                if not donnees.get(champ):
                    self.add_error(champ, "Champ obligatoire pour une inscription d'étudiant (RG18).")
            classe = donnees.get("classe")
            parcours = donnees.get("parcours")
            annee = donnees.get("annee_academique")
            if classe and parcours and classe.formation.parcours_id != parcours.pk:
                self.add_error("parcours", "Le parcours doit correspondre à la classe choisie (RG18).")
            if classe and annee and classe.annee_academique_id != annee.pk:
                self.add_error("annee_academique", "La classe n'appartient pas à cette année (RG18).")

        if role != Role.AGENT:
            donnees["fonctions"] = ()
        if role != Role.ENSEIGNANT:
            donnees["specialites"] = ()
        if role != Role.PARENT:
            donnees["enfants"] = ()

        return donnees


class ModifierUtilisateurForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Utilisateur
        fields = ["first_name", "last_name", "email", "telephone", "date_nais", "genre", "is_active"]
        widgets = {"date_nais": forms.DateInput(attrs={"type": "date"})}

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if email and Utilisateur.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError("Un autre compte utilise déjà cette adresse email (RG23).")
        return email
