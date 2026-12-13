from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from formations.models import AnneeAcademique, Classe, Formation, Parcours, TypeFormation
from utilisateurs.models import Genre, Role
from utilisateurs.services import creer_utilisateur

from .models import Frais, Inscription, MethodesPaiement, Paiement, StatutInscription


class ScolariteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.genre = Genre.objects.create(code="F", libelle="Féminin", est_par_defaut=True)
        cls.type = TypeFormation.objects.create(code="LIC", nom="Licence")
        cls.parcours = Parcours.objects.create(type_formation=cls.type, nom="Licence Informatique")
        cls.formation = Formation.objects.create(parcours=cls.parcours, nom="Génie logiciel")
        cls.annee = AnneeAcademique.objects.create(
            nom="2025-2026", date_debut=date(2025, 9, 1), date_fin=date(2026, 7, 31)
        )
        cls.autre_annee = AnneeAcademique.objects.create(
            nom="2024-2025", date_debut=date(2024, 9, 1), date_fin=date(2025, 7, 31)
        )
        cls.classe = Classe.objects.create(nom="L1", formation=cls.formation, annee_academique=cls.annee)
        cls.etudiant, _ = creer_utilisateur(
            role=Role.ETUDIANT, first_name="Aminata", last_name="SAWADOGO", genre=cls.genre
        )
        cls.etudiant = cls.etudiant.profil_etudiant
        cls.frais = Frais.objects.create(
            libelle="Scolarité", montant=Decimal("150000"), classe=cls.classe
        )

    def _inscrire(self):
        return Inscription.objects.create(
            etudiant=self.etudiant,
            parcours=self.parcours,
            classe=self.classe,
            annee_academique=self.annee,
            statut=StatutInscription.VALIDEE,
        )

    def test_inscription_incoherente_refusee(self):
        with self.assertRaises(ValidationError):
            Inscription.objects.create(
                etudiant=self.etudiant,
                parcours=self.parcours,
                classe=self.classe,
                annee_academique=self.autre_annee,
                statut=StatutInscription.VALIDEE,
            )

    def test_paiement_refuse_sans_inscription(self):
        with self.assertRaises(ValidationError):
            Paiement.objects.create(
                etudiant=self.etudiant,
                frais=self.frais,
                montant=Decimal("50000"),
                methode=MethodesPaiement.ESPECES,
            )

    def test_paiement_accepte_apres_inscription(self):
        self._inscrire()
        paiement = Paiement.objects.create(
            etudiant=self.etudiant,
            frais=self.frais,
            montant=Decimal("50000"),
            methode=MethodesPaiement.MOBILE_MONEY,
        )
        self.assertTrue(paiement.reference.startswith("PAY-"))
        self.assertEqual(self.frais.total_encaisse, Decimal("50000"))

    def test_solde_etudiant(self):
        inscription = self._inscrire()
        Paiement.objects.create(
            etudiant=self.etudiant, frais=self.frais, montant=Decimal("100000"),
            methode=MethodesPaiement.ESPECES,
        )
        self.assertEqual(inscription.solde, Decimal("50000"))
