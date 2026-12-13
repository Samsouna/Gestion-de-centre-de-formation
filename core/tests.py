from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from utilisateurs.models import Utilisateur


class PagesPubliquesTests(TestCase):
    def test_page_de_connexion(self):
        reponse = self.client.get(reverse("connexion"))
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "Matricule ou email")

    def test_tableau_de_bord_protege(self):
        reponse = self.client.get(reverse("tableau_de_bord"))
        self.assertEqual(reponse.status_code, 302)
        self.assertIn(reverse("connexion"), reponse["Location"])


class ParcoursUtilisateurTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("demo", verbosity=0)

    def _connecter(self, matricule):
        self.assertTrue(self.client.login(username=matricule, password="Demo1234!"))

    def test_connexion_admin_et_pages_principales(self):
        self._connecter("ADM-DEMO01")
        pages = [
            "tableau_de_bord", "utilisateurs_liste", "formations_liste", "parcours_liste",
            "classes_liste", "inscriptions_liste", "frais_liste", "paiements_liste",
            "emploi_du_temps", "evaluations_liste", "matieres_liste", "salles_liste",
            "journal", "profil",
        ]
        for nom in pages:
            with self.subTest(page=nom):
                reponse = self.client.get(reverse(nom))
                self.assertEqual(reponse.status_code, 200, f"{nom} ne répond pas 200")

    def test_recherche(self):
        self._connecter("ADM-DEMO01")
        reponse = self.client.get(reverse("recherche"), {"q": "SAWADOGO"})
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "SAWADOGO")

    def test_etudiant_voit_son_dossier_et_ses_notes(self):
        self._connecter("ETU-DEMO01")
        for nom in ["mon_dossier", "mes_notes", "emploi_du_temps", "tableau_de_bord"]:
            with self.subTest(page=nom):
                self.assertEqual(self.client.get(reverse(nom)).status_code, 200)

    def test_etudiant_ne_peut_pas_gerer_les_comptes(self):
        self._connecter("ETU-DEMO01")
        reponse = self.client.get(reverse("utilisateurs_liste"))
        self.assertEqual(reponse.status_code, 302)
        self.assertEqual(reponse["Location"], reverse("tableau_de_bord"))

    def test_enseignant_accede_a_ses_enseignements(self):
        self._connecter("ENS-DEMO01")
        self.assertEqual(self.client.get(reverse("mes_enseignements")).status_code, 200)

    def test_parent_voit_ses_enfants(self):
        self._connecter("PAR-DEMO01")
        self.assertEqual(self.client.get(reverse("mes_enfants")).status_code, 200)

    def test_creation_utilisateur_par_agent(self):
        self._connecter("AGT-DEMO01")
        reponse = self.client.get(reverse("utilisateur_nouveau"))
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "Informations étudiant")

    def test_donnees_de_demonstration(self):
        self.assertGreaterEqual(Utilisateur.objects.count(), 18)
