"""Modèles du domaine « utilisateurs » : comptes, rôles et profils.

Correspond au dictionnaire de données du rapport de stage (tableaux 12 à 20)
et aux règles de gestion RG01 à RG09 et RG23/RG24.
"""

import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone

from core.models import ModeleTracable


class Role(models.TextChoices):
    ADMIN = "ADMIN", "Administrateur système"
    AGENT = "AGENT", "Agent de scolarité"
    ENSEIGNANT = "ENSEIGNANT", "Enseignant"
    ETUDIANT = "ETUDIANT", "Étudiant"
    PARENT = "PARENT", "Parent"


PREFIXE_MATRICULE = {
    Role.ADMIN: "ADM",
    Role.AGENT: "AGT",
    Role.ENSEIGNANT: "ENS",
    Role.ETUDIANT: "ETU",
    Role.PARENT: "PAR",
}


def generer_matricule(role: str) -> str:
    """Construit un matricule unique du type ETU-8F3A21 (RG23)."""
    from .models import Utilisateur

    prefixe = PREFIXE_MATRICULE.get(role, "USR")
    for _ in range(50):
        candidat = f"{prefixe}-{uuid.uuid4().hex[:6].upper()}"
        if not Utilisateur.objects.filter(matricule=candidat).exists():
            return candidat
    raise RuntimeError("Impossible de générer un matricule unique.")


class UtilisateurManager(BaseUserManager):
    use_in_migrations = True

    def _creer(self, matricule, email, password, role, **extra):
        if not matricule:
            matricule = generer_matricule(role)
        email = self.normalize_email(email) if email else None
        utilisateur = self.model(
            matricule=matricule,
            email=email,
            role=role,
            **extra,
        )
        utilisateur.set_password(password)
        utilisateur.save(using=self._db)
        return utilisateur

    def create_user(self, matricule=None, email=None, password=None, role=Role.ETUDIANT, **extra):
        return self._creer(matricule, email, password, role, **extra)

    def create_superuser(self, matricule=None, email=None, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("is_active", True)
        extra.setdefault("doit_changer_mot_de_passe", False)
        extra.setdefault("first_name", "Super")
        extra.setdefault("last_name", "Administrateur")
        if extra.get("is_staff") is not True:
            raise ValueError("Un superutilisateur doit avoir is_staff=True.")
        if extra.get("is_superuser") is not True:
            raise ValueError("Un superutilisateur doit avoir is_superuser=True.")
        return self._creer(matricule, email, password, Role.ADMIN, **extra)


class Genre(models.Model):
    code = models.CharField("code", max_length=10, unique=True)
    libelle = models.CharField("libellé", max_length=50)
    description = models.TextField("description", blank=True)
    est_par_defaut = models.BooleanField("genre par défaut", default=False)

    class Meta:
        verbose_name = "genre"
        verbose_name_plural = "genres"
        ordering = ["libelle"]

    def __str__(self):
        return self.libelle

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.est_par_defaut:
            Genre.objects.exclude(pk=self.pk).update(est_par_defaut=False)

    def definir_par_defaut(self):
        self.est_par_defaut = True
        self.save(update_fields=["est_par_defaut"])


class Utilisateur(AbstractBaseUser, PermissionsMixin, ModeleTracable):
    """Compte unique du système. RG01 : un utilisateur = un seul rôle."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    matricule = models.CharField("matricule", max_length=20, unique=True)
    email = models.EmailField("email", blank=True, null=True, unique=True)
    telephone = models.CharField("téléphone", max_length=20, blank=True)
    first_name = models.CharField("prénom", max_length=150, blank=True)
    last_name = models.CharField("nom", max_length=150, blank=True)
    role = models.CharField("rôle", max_length=20, choices=Role.choices, default=Role.ETUDIANT)
    date_nais = models.DateField("date de naissance", null=True, blank=True)
    genre = models.ForeignKey(
        Genre,
        on_delete=models.PROTECT,
        related_name="utilisateurs",
        verbose_name="genre",
    )
    doit_changer_mot_de_passe = models.BooleanField("doit changer son mot de passe", default=True)
    is_staff = models.BooleanField("accès à l'administration", default=False)
    is_active = models.BooleanField("compte actif", default=True)
    date_inscription = models.DateTimeField("date d'inscription", default=timezone.now)

    objects = UtilisateurManager()

    USERNAME_FIELD = "matricule"
    REQUIRED_FIELDS = ["email", "last_name", "first_name"]

    class Meta:
        verbose_name = "utilisateur"
        verbose_name_plural = "utilisateurs"
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"{self.nom_complet} ({self.matricule})"

    @property
    def nom_complet(self):
        return f"{self.first_name} {self.last_name}".strip() or self.matricule

    @property
    def initiales(self):
        return f"{(self.first_name or '?')[:1]}{(self.last_name or '?')[:1]}".upper()

    def save(self, *args, **kwargs):
        if not self.matricule:
            self.matricule = generer_matricule(self.role)
        super().save(*args, **kwargs)

    # --- raccourcis de rôle -------------------------------------------------
    @property
    def est_admin(self):
        return self.role == Role.ADMIN or self.is_superuser

    @property
    def est_agent(self):
        return self.role == Role.AGENT

    @property
    def est_enseignant(self):
        return self.role == Role.ENSEIGNANT

    @property
    def est_etudiant(self):
        return self.role == Role.ETUDIANT

    @property
    def est_parent(self):
        return self.role == Role.PARENT


class FonctionAgent(models.Model):
    code = models.CharField("code", max_length=20, unique=True)
    nom = models.CharField("nom de la fonction", max_length=100)
    description = models.TextField("description", blank=True)
    responsabilites = models.JSONField("responsabilités", default=list, blank=True)
    controles = models.JSONField("procédures de contrôle", default=list, blank=True)
    protocoles = models.JSONField("protocoles", default=list, blank=True)
    role = models.CharField("rôle principal", max_length=50, blank=True)
    permissions = models.ManyToManyField(
        "auth.Permission",
        blank=True,
        related_name="fonctions_agent",
        verbose_name="permissions",
    )

    class Meta:
        verbose_name = "fonction d'agent"
        verbose_name_plural = "fonctions d'agent"
        ordering = ["nom"]

    def __str__(self):
        return self.nom

    def definir_responsabilites(self, responsabilites, permissions=None):
        self.responsabilites = responsabilites
        self.save(update_fields=["responsabilites"])
        if permissions is not None:
            self.permissions.set(permissions)


class AdminSysteme(ModeleTracable):
    """RG03 : relation 1–1 avec Utilisateur."""

    utilisateur = models.OneToOneField(
        Utilisateur,
        on_delete=models.CASCADE,
        related_name="profil_admin",
        verbose_name="utilisateur",
    )

    class Meta:
        verbose_name = "administrateur système"
        verbose_name_plural = "administrateurs système"

    def __str__(self):
        return f"Admin — {self.utilisateur.nom_complet}"

    def gerer_systeme(self):
        return "Accès complet à la configuration et à la supervision du système."


class AgentAdministration(ModeleTracable):
    """RG04 / RG05 : un agent peut cumuler plusieurs fonctions administratives."""

    utilisateur = models.OneToOneField(
        Utilisateur,
        on_delete=models.CASCADE,
        related_name="profil_agent",
        verbose_name="utilisateur",
    )
    fonctions = models.ManyToManyField(
        FonctionAgent,
        blank=True,
        related_name="agents",
        verbose_name="fonctions",
    )

    class Meta:
        verbose_name = "agent d'administration"
        verbose_name_plural = "agents d'administration"

    def __str__(self):
        return f"Agent — {self.utilisateur.nom_complet}"


class Specialite(models.Model):
    nom = models.CharField("nom", max_length=100, unique=True)
    description = models.TextField("description", blank=True)

    class Meta:
        verbose_name = "spécialité"
        verbose_name_plural = "spécialités"
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class Enseignant(ModeleTracable):
    """RG06 / RG07 : plusieurs spécialités par enseignant, partagées."""

    utilisateur = models.OneToOneField(
        Utilisateur,
        on_delete=models.CASCADE,
        related_name="profil_enseignant",
        verbose_name="utilisateur",
    )
    specialites = models.ManyToManyField(
        Specialite,
        blank=True,
        related_name="enseignants",
        verbose_name="spécialités",
    )
    autres_specialites = models.CharField("autres spécialités", max_length=255, blank=True)

    class Meta:
        verbose_name = "enseignant"
        verbose_name_plural = "enseignants"

    def __str__(self):
        return f"Enseignant — {self.utilisateur.nom_complet}"


class Etudiant(ModeleTracable):
    utilisateur = models.OneToOneField(
        Utilisateur,
        on_delete=models.CASCADE,
        related_name="profil_etudiant",
        verbose_name="utilisateur",
    )

    class Meta:
        verbose_name = "étudiant"
        verbose_name_plural = "étudiants"

    def __str__(self):
        return f"Étudiant — {self.utilisateur.nom_complet}"

    @property
    def classe_actuelle(self):
        return (
            self.inscriptions.filter(statut="VALIDEE")
            .select_related("classe", "annee_academique")
            .order_by("-annee_academique__date_debut")
            .first()
        )

    @property
    def solde_du(self):
        from django.db.models import Sum

        total_frais = sum(f.montant for f in self.frais_exigibles())
        total_paye = self.paiements.aggregate(t=Sum("montant"))["t"] or 0
        return total_frais - total_paye

    def frais_exigibles(self):
        from scolarite.models import Frais

        classes = self.inscriptions.values_list("classe_id", flat=True)
        return Frais.objects.filter(classe_id__in=classes, actif=True)


class Parent(ModeleTracable):
    """RG08 / RG09 : plusieurs enfants, plusieurs parents par enfant."""

    utilisateur = models.OneToOneField(
        Utilisateur,
        on_delete=models.CASCADE,
        related_name="profil_parent",
        verbose_name="utilisateur",
    )
    enfants = models.ManyToManyField(
        Etudiant,
        blank=True,
        related_name="parents",
        verbose_name="enfants",
    )

    class Meta:
        verbose_name = "parent"
        verbose_name_plural = "parents"

    def __str__(self):
        return f"Parent — {self.utilisateur.nom_complet}"
