from core.mixins import BootstrapFormMixin

from django import forms

from formations.models import Classe
from utilisateurs.models import Etudiant

from .models import Frais, Inscription, Paiement, StatutInscription


class InscriptionForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Inscription
        fields = [
            "etudiant", "parcours", "classe", "annee_academique",
            "motif", "etablissement_accueil", "duree",
            "resultat_annee_precedente", "statut",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["etudiant"].queryset = Etudiant.objects.select_related("utilisateur")
        self.fields["classe"].queryset = Classe.objects.select_related("formation", "annee_academique")


class FraisForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Frais
        fields = ["classe", "libelle", "montant", "description", "recurrent", "actif"]


class PaiementForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Paiement
        fields = ["etudiant", "frais", "montant", "methode"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["etudiant"].queryset = Etudiant.objects.select_related("utilisateur").order_by(
            "utilisateur__last_name"
        )
        self.fields["frais"].queryset = Frais.objects.filter(actif=True).select_related("classe")

    def clean(self):
        donnees = super().clean()
        etudiant = donnees.get("etudiant")
        frais = donnees.get("frais")
        if etudiant and frais:
            inscrit = etudiant.inscriptions.filter(
                classe=frais.classe, statut=StatutInscription.VALIDEE
            ).exists()
            if not inscrit:
                self.add_error(
                    "frais",
                    "Cet étudiant n'est pas inscrit dans la classe correspondant à ce frais (RG25).",
                )
        return donnees
