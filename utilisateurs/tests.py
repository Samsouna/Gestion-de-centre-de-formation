from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError
from django.test import TestCase

from .models import Genre, Role, Utilisateur
from .services import creer_utilisateur


class CompteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.genre = Genre.objects.create(code="M", libelle="Masculin", est_par_defaut=True)

    def test_matricule_genere_et_unique(self):
        premier, _ = creer_utilisateur(
            role=Role.ETUDIANT, first_name="A", last_name="B", genre=self.genre
        )
        second, _ = creer_utilisateur(
            role=Role.ETUDIANT, first_name="C", last_name="D", genre=self.genre
        )
        self.assertTrue(premier.matricule.startswith("ETU-"))
        self.assertNotEqual(premier.matricule, second.matricule)

    def test_profil_cree_selon_le_role(self):
        etudiant, _ = creer_utilisateur(
            role=Role.ETUDIANT, first_name="A", last_name="B", genre=self.genre
        )
        self.assertTrue(hasattr(etudiant, "profil_etudiant"))
        self.assertFalse(hasattr(etudiant, "profil_enseignant"))

    def test_email_unique(self):
        creer_utilisateur(
            role=Role.ETUDIANT, first_name="A", last_name="B", genre=self.genre,
            email="unique@example.com",
        )
        with self.assertRaises(IntegrityError):
            Utilisateur.objects.create_user(
                email="unique@example.com", password="x", genre=self.genre,
                first_name="C", last_name="D",
            )

    def test_authentification_par_email_ou_matricule(self):
        utilisateur, mot_de_passe = creer_utilisateur(
            role=Role.ETUDIANT, first_name="A", last_name="B", genre=self.genre,
            email="etudiant@example.com",
        )
        self.assertEqual(authenticate(username=utilisateur.matricule, password=mot_de_passe), utilisateur)
        self.assertEqual(authenticate(username="etudiant@example.com", password=mot_de_passe), utilisateur)
        self.assertIsNone(authenticate(username="etudiant@example.com", password="faux"))

    def test_un_seul_genre_par_defaut(self):
        autre = Genre.objects.create(code="F", libelle="Féminin")
        autre.definir_par_defaut()
        self.genre.refresh_from_db()
        self.assertFalse(self.genre.est_par_defaut)
        self.assertTrue(autre.est_par_defaut)
