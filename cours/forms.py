from core.mixins import BootstrapFormMixin

from django import forms

from .models import Evaluation, Matiere, Salle, Seance


class SalleForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Salle
        fields = ["nom", "type", "capacite", "batiment", "projecteur", "climatisation",
                  "ordinateurs", "est_active"]


class MatiereForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Matiere
        fields = ["code", "nom", "description"]


class SeanceForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Seance
        fields = ["enseignement", "salle", "date", "heure_debut", "heure_fin",
                  "type_cours", "description"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "heure_debut": forms.TimeInput(attrs={"type": "time"}),
            "heure_fin": forms.TimeInput(attrs={"type": "time"}),
        }


class EvaluationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Evaluation
        fields = ["enseignement", "titre", "type", "date", "bareme"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}
