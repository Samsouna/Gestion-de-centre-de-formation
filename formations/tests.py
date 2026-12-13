from datetime import date

from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import AnneeAcademique, Classe, Formation, Parcours, TypeFormation


class AnneeTests(TestCase):
    def test_date_fin_apres_debut(self):
        annee = AnneeAcademique(nom="2025-2026", date_debut=date(2026, 7, 1), date_fin=date(2025, 9, 1))
        with self.assertRaises(ValidationError):
            annee.full_clean()

    def test_annee_valide(self):
        annee = AnneeAcademique(nom="2025-2026", date_debut=date(2025, 9, 1), date_fin=date(2026, 7, 31))
        annee.full_clean()


class ClasseTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.type = TypeFormation.objects.create(code="LIC", nom="Licence")
        cls.parcours = Parcours.objects.create(type_formation=cls.type, nom="Licence Informatique")
        cls.formation = Formation.objects.create(parcours=cls.parcours, nom="Génie logiciel")
        cls.annee = AnneeAcademique.objects.create(
            nom="2025-2026", date_debut=date(2025, 9, 1), date_fin=date(2026, 7, 31)
        )

    def test_classe_liee_a_formation_et_annee(self):
        classe = Classe.objects.create(
            nom="L1", formation=self.formation, annee_academique=self.annee
        )
        self.assertEqual(classe.formation.parcours, self.parcours)
        self.assertEqual(classe.annee_academique, self.annee)
