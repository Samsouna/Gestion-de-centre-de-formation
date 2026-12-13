from core.mixins import BootstrapFormMixin

from django import forms

from .models import AnneeAcademique, Classe, Formation, Parcours, Specification, TypeFormation


class AnneeAcademiqueForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = AnneeAcademique
        fields = ["nom", "date_debut", "date_fin"]
        widgets = {
            "date_debut": forms.DateInput(attrs={"type": "date"}),
            "date_fin": forms.DateInput(attrs={"type": "date"}),
        }


class TypeFormationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = TypeFormation
        fields = ["code", "nom", "liste_classe"]
        help_texts = {"liste_classe": "Liste JSON des classes standards, ex. [\"1re année\", \"2e année\"]"}


class SpecificationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Specification
        fields = ["code", "nom"]


class ParcoursForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Parcours
        fields = ["type_formation", "specification", "nom", "code_serie", "diplome_final", "structure_classes"]


class FormationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Formation
        fields = ["parcours", "nom", "duree", "est_professionnelle", "avec_classes"]


class ClasseForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Classe
        fields = ["nom", "ordre", "formation", "annee_academique"]
