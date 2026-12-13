"""Modèles du domaine « cours » : salles, matières, emploi du temps, notes, présences.

Complète le socle du rapport (objectifs : planifier les cours, saisir les notes,
suivre les présences). Les collisions d'emploi du temps sont contrôlées ici.
"""

from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone

from core.models import ModeleTracable


class Salle(ModeleTracable):
    TYPES = [("COURS", "Salle de cours"), ("TP", "Salle de TP"), ("AMPHI", "Amphithéâtre")]

    nom = models.CharField("nom", max_length=100, unique=True)
    type = models.CharField("type", max_length=20, choices=TYPES, default="COURS")
    capacite = models.PositiveIntegerField("capacité", default=20)
    batiment = models.CharField("bâtiment", max_length=100, blank=True)
    projecteur = models.BooleanField("projecteur", default=False)
    climatisation = models.BooleanField("climatisation", default=False)
    ordinateurs = models.BooleanField("ordinateurs", default=False)
    est_active = models.BooleanField("salle utilisable", default=True)

    class Meta:
        verbose_name = "salle"
        verbose_name_plural = "salles"
        ordering = ["nom"]

    def __str__(self):
        return f"{self.nom} ({self.capacite} places)"


class Matiere(ModeleTracable):
    nom = models.CharField("nom", max_length=200, unique=True)
    code = models.CharField("code", max_length=20, unique=True, help_text="Ex. : MAT101")
    description = models.TextField("description", blank=True)

    class Meta:
        verbose_name = "matière"
        verbose_name_plural = "matières"
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} — {self.nom}"


class MatiereClasse(ModeleTracable):
    matiere = models.ForeignKey(Matiere, on_delete=models.CASCADE, related_name="matieres_classes")
    classe = models.ForeignKey(
        "formations.Classe", on_delete=models.CASCADE, related_name="matieres_classes"
    )
    coefficient = models.PositiveIntegerField("coefficient", default=1)
    volume_horaire = models.PositiveIntegerField("volume horaire hebdomadaire", default=0)

    class Meta:
        verbose_name = "matière de classe"
        verbose_name_plural = "matières de classe"
        ordering = ["classe", "matiere__code"]
        constraints = [
            models.UniqueConstraint(fields=["matiere", "classe"], name="matiere_unique_par_classe")
        ]

    def __str__(self):
        return f"{self.matiere.code} — {self.classe.nom}"


class Enseignement(ModeleTracable):
    enseignant = models.ForeignKey(
        "utilisateurs.Enseignant",
        on_delete=models.CASCADE,
        related_name="enseignements",
    )
    matiere_classe = models.ForeignKey(
        MatiereClasse, on_delete=models.CASCADE, related_name="enseignements"
    )
    annee_academique = models.ForeignKey(
        "formations.AnneeAcademique", on_delete=models.CASCADE, related_name="enseignements"
    )

    class Meta:
        verbose_name = "enseignement"
        verbose_name_plural = "enseignements"
        constraints = [
            models.UniqueConstraint(
                fields=["enseignant", "matiere_classe", "annee_academique"],
                name="enseignement_unique",
            )
        ]

    def __str__(self):
        return f"{self.matiere_classe.matiere.nom} — {self.enseignant.utilisateur.nom_complet}"

    @property
    def classe(self):
        return self.matiere_classe.classe

    @property
    def matiere(self):
        return self.matiere_classe.matiere


class TypeEvaluation(models.TextChoices):
    DEVOIR = "DEVOIR", "Devoir"
    INTERRO = "INTERRO", "Interrogation"
    EXAMEN = "EXAMEN", "Examen"
    PROJET = "PROJET", "Projet"


class Evaluation(ModeleTracable):
    enseignement = models.ForeignKey(
        Enseignement, on_delete=models.CASCADE, related_name="evaluations"
    )
    titre = models.CharField("titre", max_length=200)
    type = models.CharField("type", max_length=10, choices=TypeEvaluation.choices,
                            default=TypeEvaluation.DEVOIR)
    date = models.DateField("date", default=timezone.localdate)
    bareme = models.PositiveIntegerField("barème", default=20)

    class Meta:
        verbose_name = "évaluation"
        verbose_name_plural = "évaluations"
        ordering = ["-date"]

    def __str__(self):
        return f"{self.titre} ({self.get_type_display()})"

    def get_absolute_url(self):
        return reverse("evaluation_detail", args=[self.pk])

    @property
    def moyenne(self):
        resultat = self.notes.aggregate(m=models.Avg("note"))["m"]
        return round(resultat, 2) if resultat is not None else None


class Note(ModeleTracable):
    evaluation = models.ForeignKey(Evaluation, on_delete=models.CASCADE, related_name="notes")
    etudiant = models.ForeignKey(
        "utilisateurs.Etudiant", on_delete=models.CASCADE, related_name="notes"
    )
    note = models.DecimalField("note", max_digits=4, decimal_places=2)
    commentaire = models.TextField("commentaire", blank=True)

    class Meta:
        verbose_name = "note"
        verbose_name_plural = "notes"
        constraints = [
            models.UniqueConstraint(fields=["evaluation", "etudiant"], name="note_unique_par_evaluation")
        ]

    def __str__(self):
        return f"{self.etudiant.utilisateur.nom_complet} : {self.note}/{self.evaluation.bareme}"

    def clean(self):
        if self.note is not None and self.evaluation_id:
            if self.note < 0 or self.note > self.evaluation.bareme:
                raise ValidationError(
                    {"note": f"La note doit être comprise entre 0 et {self.evaluation.bareme}."}
                )

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class TypeCours(models.TextChoices):
    COURS = "COURS", "Cours magistral"
    TD = "TD", "Travaux dirigés"
    TP = "TP", "Travaux pratiques"


class Seance(ModeleTracable):
    """Créneau d'emploi du temps (le « cours planifié » du rapport)."""

    enseignement = models.ForeignKey(
        Enseignement, on_delete=models.CASCADE, related_name="seances"
    )
    salle = models.ForeignKey(Salle, on_delete=models.SET_NULL, null=True, related_name="seances")
    date = models.DateField("date")
    heure_debut = models.TimeField("heure de début")
    heure_fin = models.TimeField("heure de fin")
    type_cours = models.CharField("type de cours", max_length=10, choices=TypeCours.choices,
                                 default=TypeCours.COURS)
    description = models.CharField("description", max_length=200, blank=True)

    class Meta:
        verbose_name = "séance"
        verbose_name_plural = "séances (emploi du temps)"
        ordering = ["date", "heure_debut"]

    def __str__(self):
        return f"{self.enseignement.matiere.code} — {self.date:%d/%m/%Y} {self.heure_debut:%H:%M}"

    def get_absolute_url(self):
        return reverse("seance_detail", args=[self.pk])

    def clean(self):
        erreurs = {}
        if self.heure_debut and self.heure_fin and self.heure_fin <= self.heure_debut:
            erreurs["heure_fin"] = "L'heure de fin doit être postérieure à l'heure de début."
        if self.date and self.heure_debut and self.heure_fin:
            chevauchement = models.Q(heure_debut__lt=self.heure_fin, heure_fin__gt=self.heure_debut)
            autres = Seance.objects.filter(date=self.date).exclude(pk=self.pk).filter(chevauchement)
            if self.salle_id and autres.filter(salle_id=self.salle_id).exists():
                erreurs["salle"] = "Cette salle est déjà occupée sur ce créneau."
            if self.enseignement_id and autres.filter(
                enseignement__enseignant=self.enseignement.enseignant
            ).exists():
                erreurs["enseignant"] = "L'enseignant a déjà un cours sur ce créneau."
            if self.enseignement_id and autres.filter(
                enseignement__matiere_classe__classe=self.enseignement.classe
            ).exists():
                erreurs["classe"] = "La classe a déjà un cours sur ce créneau."
        if erreurs:
            raise ValidationError(erreurs)

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    @property
    def duree_minutes(self):
        debut = self.heure_debut.hour * 60 + self.heure_debut.minute
        fin = self.heure_fin.hour * 60 + self.heure_fin.minute
        return max(fin - debut, 0)


class StatutPresence(models.TextChoices):
    PRESENT = "PRESENT", "Présent"
    ABSENT = "ABSENT", "Absent"
    RETARD = "RETARD", "En retard"


class Presence(ModeleTracable):
    seance = models.ForeignKey(Seance, on_delete=models.CASCADE, related_name="presences")
    etudiant = models.ForeignKey(
        "utilisateurs.Etudiant", on_delete=models.CASCADE, related_name="presences"
    )
    statut = models.CharField("statut", max_length=10, choices=StatutPresence.choices,
                              default=StatutPresence.PRESENT)
    remarque = models.CharField("remarque", max_length=200, blank=True)

    class Meta:
        verbose_name = "présence"
        verbose_name_plural = "présences"
        constraints = [
            models.UniqueConstraint(fields=["seance", "etudiant"], name="presence_unique")
        ]

    def __str__(self):
        return f"{self.etudiant.utilisateur.nom_complet} — {self.get_statut_display()}"
