from datetime import date, time

from django.core.exceptions import ValidationError
from django.test import TestCase

from formations.models import AnneeAcademique, Classe, Formation, Parcours, TypeFormation
from utilisateurs.models import Genre, Role
from utilisateurs.services import creer_utilisateur

from .models import Enseignement, Matiere, MatiereClasse, Salle, Seance


class EmploiDuTempsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.genre = Genre.objects.create(code="M", libelle="Masculin", est_par_defaut=True)
        cls.type = TypeFormation.objects.create(code="LIC", nom="Licence")
        cls.parcours = Parcours.objects.create(type_formation=cls.type, nom="Licence Info")
        cls.formation = Formation.objects.create(parcours=cls.parcours, nom="Génie logiciel")
        cls.annee = AnneeAcademique.objects.create(
            nom="2025-2026", date_debut=date(2025, 9, 1), date_fin=date(2026, 7, 31)
        )
        cls.classe = Classe.objects.create(nom="L1", formation=cls.formation, annee_academique=cls.annee)
        cls.matiere = Matiere.objects.create(code="MAT101", nom="Algorithmique")
        cls.matiere_classe = MatiereClasse.objects.create(matiere=cls.matiere, classe=cls.classe)
        cls.enseignant, _ = creer_utilisateur(
            role=Role.ENSEIGNANT, first_name="Ibrahim", last_name="OUEDRAOGO", genre=cls.genre
        )
        cls.enseignement = Enseignement.objects.create(
            enseignant=cls.enseignant.profil_enseignant,
            matiere_classe=cls.matiere_classe,
            annee_academique=cls.annee,
        )
        cls.salle = Salle.objects.create(nom="A1", capacite=40)

    def test_collision_de_salle_refusee(self):
        Seance.objects.create(
            enseignement=self.enseignement, salle=self.salle, date=date(2026, 1, 12),
            heure_debut=time(8), heure_fin=time(10),
        )
        with self.assertRaises(ValidationError):
            Seance.objects.create(
                enseignement=self.enseignement, salle=self.salle, date=date(2026, 1, 12),
                heure_debut=time(9), heure_fin=time(11),
            )

    def test_horaire_incoherent_refuse(self):
        with self.assertRaises(ValidationError):
            Seance.objects.create(
                enseignement=self.enseignement, salle=self.salle, date=date(2026, 1, 12),
                heure_debut=time(10), heure_fin=time(9),
            )

    def test_note_hors_bareme_refusee(self):
        from .models import Evaluation, Note

        evaluation = Evaluation.objects.create(
            enseignement=self.enseignement, titre="Devoir 1", bareme=20
        )
        etudiant, _ = creer_utilisateur(
            role=Role.ETUDIANT, first_name="A", last_name="B", genre=self.genre
        )
        with self.assertRaises(ValidationError):
            Note.objects.create(evaluation=evaluation, etudiant=etudiant.profil_etudiant, note=25)
