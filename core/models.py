from django.conf import settings
from django.db import models


class ModeleTracable(models.Model):
    """Ajoute une trace de création / modification à tous les objets métier."""

    created_at = models.DateTimeField("créé le", auto_now_add=True)
    updated_at = models.DateTimeField("modifié le", auto_now=True)

    class Meta:
        abstract = True


class JournalAction(models.Model):
    """Piste d'audit : trace horodatée des actions sensibles (exigence de traçabilité)."""

    class TypeAction(models.TextChoices):
        CONNEXION = "CONNEXION", "Connexion"
        DECONNEXION = "DECONNEXION", "Déconnexion"
        CREATION = "CREATION", "Création"
        MODIFICATION = "MODIFICATION", "Modification"
        SUPPRESSION = "SUPPRESSION", "Suppression"
        CONSULTATION = "CONSULTATION", "Consultation"

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="journal",
        verbose_name="utilisateur",
    )
    type_action = models.CharField("type d'action", max_length=20, choices=TypeAction.choices)
    objet = models.CharField("objet concerné", max_length=200, blank=True)
    detail = models.TextField("détail", blank=True)
    adresse_ip = models.GenericIPAddressField("adresse IP", null=True, blank=True)
    date_action = models.DateTimeField("date", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "action du journal"
        verbose_name_plural = "journal des actions"
        ordering = ["-date_action"]

    def __str__(self):
        return f"{self.date_action:%d/%m/%Y %H:%M} — {self.get_type_action_display()} — {self.objet}"
