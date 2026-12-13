"""Modèles du domaine « scolarité » : inscriptions, frais, paiements, documents.

Correspond aux tableaux 27 à 31 et aux règles RG14 à RG21, RG25.
"""

import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone

from core.models import ModeleTracable


class StatutInscription(models.TextChoices):
    EN_ATTENTE = "EN_ATTENTE", "En attente"
    VALIDEE = "VALIDEE", "Validée"
    ANNULEE = "ANNULEE", "Annulée"
    TERMINEE = "TERMINEE", "Terminée"


class Inscription(ModeleTracable):
    """RG17 / RG18 : plusieurs inscriptions par étudiant, toujours rattachées."""

    etudiant = models.ForeignKey(
        "utilisateurs.Etudiant",
        on_delete=models.CASCADE,
        related_name="inscriptions",
        verbose_name="étudiant",
    )
    parcours = models.ForeignKey(
        "formations.Parcours",
        on_delete=models.PROTECT,
        related_name="inscriptions",
        verbose_name="parcours",
    )
    classe = models.ForeignKey(
        "formations.Classe",
        on_delete=models.PROTECT,
        related_name="inscriptions",
        verbose_name="classe",
    )
    annee_academique = models.ForeignKey(
        "formations.AnneeAcademique",
        on_delete=models.PROTECT,
        related_name="inscriptions",
        verbose_name="année académique",
    )
    motif = models.TextField("motif", blank=True)
    etablissement_accueil = models.CharField("établissement d'accueil", max_length=150, blank=True)
    date_inscription = models.DateField("date d'inscription", default=timezone.localdate)
    date_evenement = models.DateTimeField("date de l'événement", default=timezone.now)
    duree = models.PositiveIntegerField("durée (mois)", default=12)
    statut = models.CharField(
        "statut",
        max_length=20,
        choices=StatutInscription.choices,
        default=StatutInscription.EN_ATTENTE,
    )
    resultat_annee_precedente = models.CharField("résultat année précédente", max_length=100, blank=True)

    class Meta:
        verbose_name = "inscription"
        verbose_name_plural = "inscriptions"
        ordering = ["-annee_academique__date_debut", "-date_inscription"]
        constraints = [
            models.UniqueConstraint(
                fields=["etudiant", "classe", "annee_academique"],
                name="inscription_unique_par_etudiant_classe_annee",
            )
        ]

    def __str__(self):
        return f"{self.etudiant.utilisateur.nom_complet} — {self.classe}"

    def get_absolute_url(self):
        return reverse("inscription_detail", args=[self.pk])

    def clean(self):
        erreurs = {}
        if self.classe_id and self.parcours_id and self.classe.formation.parcours_id != self.parcours_id:
            erreurs["parcours"] = "Le parcours doit correspondre à celui de la classe choisie (RG18)."
        if self.classe_id and self.annee_academique_id and self.classe.annee_academique_id != self.annee_academique_id:
            erreurs["annee_academique"] = "L'année académique doit être celle de la classe choisie (RG18)."
        if erreurs:
            raise ValidationError(erreurs)

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    @property
    def total_frais(self):
        return self.classe.frais.filter(actif=True).aggregate(
            total=models.Sum("montant")
        )["total"] or 0

    @property
    def total_paye(self):
        return self.etudiant.paiements.filter(frais__classe=self.classe).aggregate(
            total=models.Sum("montant")
        )["total"] or 0

    @property
    def solde(self):
        return self.total_frais - self.total_paye

    def annuler(self):
        self.statut = StatutInscription.ANNULEE
        self.save(update_fields=["statut", "updated_at"])


class Frais(ModeleTracable):
    """RG14 : une classe peut avoir plusieurs frais."""

    libelle = models.CharField("libellé", max_length=60)
    montant = models.DecimalField("montant", max_digits=12, decimal_places=2)
    classe = models.ForeignKey(
        "formations.Classe",
        on_delete=models.CASCADE,
        related_name="frais",
        verbose_name="classe",
    )
    description = models.TextField("description", blank=True)
    recurrent = models.BooleanField("récurrent (mensuel)", default=False)
    actif = models.BooleanField("actif", default=True)

    class Meta:
        verbose_name = "frais"
        verbose_name_plural = "frais"
        ordering = ["classe", "libelle"]
        constraints = [
            models.UniqueConstraint(
                fields=["classe", "libelle"],
                name="frais_unique_par_classe",
            )
        ]

    def __str__(self):
        return f"{self.libelle} — {self.montant} FCFA ({self.classe.nom})"

    def get_absolute_url(self):
        return reverse("frais_detail", args=[self.pk])

    @property
    def total_encaisse(self):
        return self.paiements.aggregate(total=models.Sum("montant"))["total"] or 0


class MethodesPaiement(models.TextChoices):
    ESPECES = "ESPECES", "Espèces"
    MOBILE_MONEY = "MOBILE", "Mobile Money"
    VIREMENT = "VIREMENT", "Virement bancaire"
    CHEQUE = "CHEQUE", "Chèque"
    EN_LIGNE = "EN_LIGNE", "Paiement en ligne"


class Paiement(ModeleTracable):
    """RG15 / RG16 / RG25 : un paiement = un étudiant + un frais, cohérents."""

    etudiant = models.ForeignKey(
        "utilisateurs.Etudiant",
        on_delete=models.CASCADE,
        related_name="paiements",
        verbose_name="étudiant",
    )
    frais = models.ForeignKey(
        Frais,
        on_delete=models.PROTECT,
        related_name="paiements",
        verbose_name="frais",
    )
    montant = models.DecimalField("montant versé", max_digits=12, decimal_places=2)
    methode = models.CharField("méthode", max_length=10, choices=MethodesPaiement.choices,
                              default=MethodesPaiement.ESPECES)
    reference = models.CharField("référence", max_length=50, unique=True, blank=True)
    date_paiement = models.DateTimeField("date de paiement", default=timezone.now)

    class Meta:
        verbose_name = "paiement"
        verbose_name_plural = "paiements"
        ordering = ["-date_paiement"]

    def __str__(self):
        return f"{self.reference} — {self.etudiant.utilisateur.nom_complet} ({self.montant} FCFA)"

    def get_absolute_url(self):
        return reverse("paiement_detail", args=[self.pk])

    def clean(self):
        erreurs = {}
        if self.montant is not None and self.montant <= 0:
            erreurs["montant"] = "Le montant versé doit être positif."
        if self.etudiant_id and self.frais_id:
            inscrit = self.etudiant.inscriptions.filter(
                classe=self.frais.classe,
                statut=StatutInscription.VALIDEE,
            ).exists()
            if not inscrit:
                erreurs["frais"] = (
                    "L'étudiant n'est pas inscrit dans la classe associée à ce frais (RG25)."
                )
        if erreurs:
            raise ValidationError(erreurs)

    def save(self, *args, **kwargs):
        if not self.reference:
            for _ in range(50):
                candidat = f"PAY-{uuid.uuid4().hex[:8].upper()}"
                if not Paiement.objects.filter(reference=candidat).exists():
                    self.reference = candidat
                    break
        self.full_clean()
        super().save(*args, **kwargs)


class TypeDocument(models.TextChoices):
    CNI = "CNI", "Pièce d'identité"
    DIPLOME = "DIPLOME", "Diplôme"
    BULLETIN = "BULLETIN", "Bulletin de notes"
    PHOTO = "PHOTO", "Photo d'identité"
    AUTRE = "AUTRE", "Autre"


class Document(models.Model):
    """RG21 : un document est toujours lié à un auteur."""

    titre = models.CharField("titre", max_length=200)
    fichier = models.FileField("fichier", upload_to="documents/%Y/%m/")
    type = models.CharField("type", max_length=20, choices=TypeDocument.choices,
                            default=TypeDocument.AUTRE)
    auteur = models.ForeignKey(
        "utilisateurs.Utilisateur",
        on_delete=models.PROTECT,
        related_name="documents",
        verbose_name="auteur",
    )
    date_upload = models.DateTimeField("date de dépôt", auto_now_add=True)

    class Meta:
        verbose_name = "document"
        verbose_name_plural = "documents"
        ordering = ["-date_upload"]

    def __str__(self):
        return self.titre


class DocumentInscription(models.Model):
    """RG19 / RG20 : documents rattachés à une inscription et datés."""

    inscription = models.ForeignKey(
        Inscription,
        on_delete=models.CASCADE,
        related_name="documents",
        verbose_name="inscription",
    )
    type_document = models.CharField("type de document", max_length=20, choices=TypeDocument.choices)
    fichier = models.FileField("fichier", upload_to="documents_inscription/%Y/%m/")
    date_depot = models.DateTimeField("date de dépôt", default=timezone.now)

    class Meta:
        verbose_name = "document d'inscription"
        verbose_name_plural = "documents d'inscription"
        ordering = ["-date_depot"]

    def __str__(self):
        return f"{self.get_type_document_display()} — {self.inscription}"
