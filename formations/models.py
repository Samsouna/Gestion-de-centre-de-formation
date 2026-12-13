"""Modèles du domaine « formations » : parcours, formations, classes, années.

Correspond aux tableaux 21 à 26 du rapport et aux règles RG10 à RG13, RG22.
"""

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.urls import reverse
from django.utils.text import slugify

from core.models import ModeleTracable


class TypeFormation(models.Model):
    code = models.CharField("code", max_length=10, unique=True)
    nom = models.CharField("nom", max_length=100)
    liste_classe = models.JSONField("liste standard des classes", default=list, blank=True)

    class Meta:
        verbose_name = "type de formation"
        verbose_name_plural = "types de formation"
        ordering = ["nom"]

    def __str__(self):
        return self.nom

    def ajouter_classe_standard(self, nom_classe):
        if nom_classe not in self.liste_classe:
            self.liste_classe = [*self.liste_classe, nom_classe]
            self.save(update_fields=["liste_classe"])


class Specification(models.Model):
    code = models.CharField("code", max_length=10, unique=True)
    nom = models.CharField("nom", max_length=50)

    class Meta:
        verbose_name = "spécialisation"
        verbose_name_plural = "spécialisations"
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class AnneeAcademique(ModeleTracable):
    nom = models.CharField("nom", max_length=20, unique=True)
    date_debut = models.DateField("date de début")
    date_fin = models.DateField("date de fin")
    classes_standards_creees = models.BooleanField("classes standards créées", default=False)

    class Meta:
        verbose_name = "année académique"
        verbose_name_plural = "années académiques"
        ordering = ["-date_debut"]
        constraints = [
            models.CheckConstraint(
                condition=Q(date_fin__gt=F("date_debut")),
                name="annee_date_fin_apres_debut",
                violation_error_message="La date de fin doit être postérieure à la date de début (RG22).",
            )
        ]

    def __str__(self):
        return self.nom

    def clean(self):
        if self.date_debut and self.date_fin and self.date_fin <= self.date_debut:
            raise ValidationError({"date_fin": "La date de fin doit être postérieure à la date de début (RG22)."})

    @property
    def est_courante(self):
        from django.utils import timezone

        aujourd_hui = timezone.localdate()
        return self.date_debut <= aujourd_hui <= self.date_fin


class Parcours(ModeleTracable):
    """RG11 : un parcours dépend d'un type de formation et d'une spécialisation."""

    type_formation = models.ForeignKey(
        TypeFormation,
        on_delete=models.PROTECT,
        related_name="parcours",
        verbose_name="type de formation",
    )
    specification = models.ForeignKey(
        Specification,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="parcours",
        verbose_name="spécialisation",
    )
    nom = models.CharField("nom du parcours", max_length=150)
    code_serie = models.CharField("code série", max_length=10, blank=True)
    structure_classes = models.JSONField("structure des classes", default=list, blank=True)
    diplome_final = models.CharField("diplôme final", max_length=100, blank=True)

    class Meta:
        verbose_name = "parcours"
        verbose_name_plural = "parcours"
        ordering = ["nom"]
        constraints = [
            models.UniqueConstraint(
                fields=["type_formation", "specification", "nom"],
                name="parcours_unique_par_type_et_specification",
            )
        ]

    def __str__(self):
        return self.nom

    def get_absolute_url(self):
        return reverse("parcours_detail", args=[self.pk])

    @property
    def libelle_complet(self):
        if self.specification:
            return f"{self.type_formation.nom} — {self.specification.nom}"
        return self.type_formation.nom


class Formation(ModeleTracable):
    """RG10 : une formation appartient à un seul parcours."""

    parcours = models.ForeignKey(
        Parcours,
        on_delete=models.PROTECT,
        related_name="formations",
        verbose_name="parcours",
    )
    nom = models.CharField("nom de la formation", max_length=150)
    duree = models.PositiveIntegerField("durée (mois)", default=12)
    est_professionnelle = models.BooleanField("formation professionnelle", default=False)
    avec_classes = models.BooleanField("organisée en classes", default=True)

    class Meta:
        verbose_name = "formation"
        verbose_name_plural = "formations"
        ordering = ["nom"]

    def __str__(self):
        return self.nom

    def get_absolute_url(self):
        return reverse("formation_detail", args=[self.pk])

    @property
    def nombre_inscrits(self):
        return self.inscriptions.filter(statut="VALIDEE").count()


class Classe(ModeleTracable):
    """RG12 / RG13 : une classe appartient à une formation et à une année."""

    nom = models.CharField("nom", max_length=100)
    ordre = models.PositiveIntegerField("niveau", default=1)
    formation = models.ForeignKey(
        Formation,
        on_delete=models.CASCADE,
        related_name="classes",
        verbose_name="formation",
    )
    annee_academique = models.ForeignKey(
        AnneeAcademique,
        on_delete=models.PROTECT,
        related_name="classes",
        verbose_name="année académique",
    )

    class Meta:
        verbose_name = "classe"
        verbose_name_plural = "classes"
        ordering = ["annee_academique__date_debut", "formation__nom", "ordre"]
        constraints = [
            models.UniqueConstraint(
                fields=["nom", "formation", "annee_academique"],
                name="classe_unique_par_formation_et_annee",
            )
        ]

    def __str__(self):
        return f"{self.nom} — {self.formation.nom} ({self.annee_academique.nom})"

    def get_absolute_url(self):
        return reverse("classe_detail", args=[self.pk])

    @property
    def nom_court(self):
        return f"{self.nom} {self.formation.parcours.code_serie}".strip()

    @property
    def effectif(self):
        return self.inscriptions.filter(statut="VALIDEE").count()

    def inscrire_etudiant(self, etudiant, **extra):
        from scolarite.models import Inscription

        return Inscription.objects.create(
            etudiant=etudiant,
            classe=self,
            parcours=self.formation.parcours,
            annee_academique=self.annee_academique,
            **extra,
        )
