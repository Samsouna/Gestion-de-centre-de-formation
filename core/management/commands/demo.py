"""Peuple la base avec un jeu de données de démonstration réaliste.

Usage :  python manage.py demo  [--reset]

Les comptes créés utilisent tous le mot de passe « Demo1234! ».
"""

from datetime import date, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from cours.models import (
    Enseignement,
    Evaluation,
    Matiere,
    MatiereClasse,
    Note,
    Presence,
    Salle,
    Seance,
    StatutPresence,
    TypeCours,
    TypeEvaluation,
)
from formations.models import (
    AnneeAcademique,
    Classe,
    Formation,
    Parcours,
    Specification,
    TypeFormation,
)
from scolarite.models import Frais, Inscription, MethodesPaiement, Paiement, StatutInscription
from utilisateurs.models import (
    FonctionAgent,
    Genre,
    Role,
    Specialite,
    Utilisateur,
)
from utilisateurs.services import creer_utilisateur

MOT_DE_PASSE = "Demo1234!"


class Command(BaseCommand):
    help = "Crée un jeu de données de démonstration pour le logiciel de gestion."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true",
                            help="Supprime toutes les données métier avant de recréer la démo.")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            self._vider()

        genres = self._genres()
        annee, ancienne = self._annees()
        types, specs, parcours, specialites = self._referentiel()
        formations = self._formations(parcours)
        classes = self._classes(formations, annee, ancienne)
        salles = self._salles()
        matieres = self._matieres()
        self._matieres_classes(classes, matieres)

        admin = self._comptes(genres, ancienne)
        enseignants = self._enseignants(genres, specialites)
        etudiants = self._etudiants(genres, classes, annee)
        self._parents(genres, etudiants)

        enseignements = self._enseignements(enseignants, classes, annee)
        self._seances(enseignements, salles)
        self._evaluations(enseignements)
        self._frais(classes)
        self._paiements(etudiants)

        self.stdout.write(self.style.SUCCESS(
            f"Démo prête : {Utilisateur.objects.count()} comptes, "
            f"{Inscription.objects.count()} inscriptions, "
            f"{Paiement.objects.count()} paiements, "
            f"{Seance.objects.count()} séances."
        ))
        self.stdout.write("Comptes : ADM-DEMO01, AGT-DEMO01, ENS-DEMO01, ETU-DEMO01, PAR-DEMO01")
        self.stdout.write(f"Mot de passe : {MOT_DE_PASSE}")

    # ------------------------------------------------------------------ outils
    def _vider(self):
        from core.models import JournalAction

        JournalAction.objects.all().delete()
        Presence.objects.all().delete()
        Note.objects.all().delete()
        Evaluation.objects.all().delete()
        Seance.objects.all().delete()
        Enseignement.objects.all().delete()
        MatiereClasse.objects.all().delete()
        Matiere.objects.all().delete()
        Salle.objects.all().delete()
        Paiement.objects.all().delete()
        Frais.objects.all().delete()
        Inscription.objects.all().delete()
        Utilisateur.objects.all().delete()
        Classe.objects.all().delete()
        Formation.objects.all().delete()
        Parcours.objects.all().delete()
        Specification.objects.all().delete()
        TypeFormation.objects.all().delete()
        AnneeAcademique.objects.all().delete()
        Genre.objects.all().delete()
        self.stdout.write("Données précédentes supprimées.")

    def _genres(self):
        donnees = [
            ("M", "Masculin", True),
            ("F", "Féminin", False),
            ("A", "Autre", False),
        ]
        genres = {}
        for code, libelle, defaut in donnees:
            genre, _ = Genre.objects.get_or_create(
                code=code, defaults={"libelle": libelle, "est_par_defaut": defaut}
            )
            genres[code] = genre
        return genres

    def _annees(self):
        annee, _ = AnneeAcademique.objects.get_or_create(
            nom="2025-2026",
            defaults={"date_debut": date(2025, 9, 1), "date_fin": date(2026, 7, 31)},
        )
        ancienne, _ = AnneeAcademique.objects.get_or_create(
            nom="2024-2025",
            defaults={"date_debut": date(2024, 9, 1), "date_fin": date(2025, 7, 31)},
        )
        return annee, ancienne

    def _referentiel(self):
        types = {}
        for code, nom, liste in [
            ("PRO", "Professionnel", ["Module 1", "Module 2", "Module 3"]),
            ("LIC", "Licence", ["Licence 1", "Licence 2", "Licence 3"]),
            ("MAS", "Master", ["Master 1", "Master 2"]),
            ("SEC", "Secondaire", ["6e", "5e", "4e", "3e"]),
        ]:
            types[code], _ = TypeFormation.objects.get_or_create(
                code=code, defaults={"nom": nom, "liste_classe": liste}
            )

        specs = {}
        for code, nom in [
            ("INFO", "Informatique"),
            ("GEST", "Gestion"),
            ("MARK", "Marketing digital"),
            ("AUDIO", "Audiovisuel"),
        ]:
            specs[code], _ = Specification.objects.get_or_create(code=code, defaults={"nom": nom})

        specialites = {}
        for code, nom in [
            ("INFO", "Informatique"),
            ("GEST", "Gestion"),
            ("MARK", "Marketing digital"),
            ("AUDIO", "Audiovisuel"),
        ]:
            specialites[code], _ = Specialite.objects.get_or_create(nom=nom)

        parcours = {}
        for cle, type_code, spec_code, nom, serie, diplome in [
            ("lic_info", "LIC", "INFO", "Licence Informatique", "LI", "Licence professionnelle"),
            ("mas_data", "MAS", "INFO", "Master Data & IA", "MD", "Master professionnel"),
            ("pro_mark", "PRO", "MARK", "Certificat Marketing digital", "CM", "Certificat"),
            ("pro_audio", "PRO", "AUDIO", "Certificat Montage vidéo", "MV", "Certificat"),
        ]:
            parcours[cle], _ = Parcours.objects.get_or_create(
                nom=nom,
                defaults={
                    "type_formation": types[type_code],
                    "specification": specs[spec_code],
                    "code_serie": serie,
                    "diplome_final": diplome,
                },
            )
        return types, specs, parcours, specialites

    def _formations(self, parcours):
        donnees = [
            ("lic_info", "Développement web & mobile", 36, False, True),
            ("mas_data", "Data Science & Intelligence artificielle", 24, False, True),
            ("pro_mark", "Marketing digital & community management", 6, True, False),
            ("pro_audio", "Montage vidéo & motion design", 4, True, False),
        ]
        formations = []
        for cle, nom, duree, pro, avec_classes in donnees:
            formation, _ = Formation.objects.get_or_create(
                nom=nom,
                defaults={
                    "parcours": parcours[cle],
                    "duree": duree,
                    "est_professionnelle": pro,
                    "avec_classes": avec_classes,
                },
            )
            formations.append(formation)
        return formations

    def _classes(self, formations, annee, ancienne):
        classes = {}
        plan = [
            ("Licence 1 Informatique", 1, formations[0]),
            ("Licence 2 Informatique", 2, formations[0]),
            ("Master 1 Data", 1, formations[1]),
            ("Marketing digital — session 1", 1, formations[2]),
            ("Montage vidéo — session 1", 1, formations[3]),
        ]
        for nom, ordre, formation in plan:
            classe, _ = Classe.objects.get_or_create(
                nom=nom, formation=formation, annee_academique=annee,
                defaults={"ordre": ordre},
            )
            classes[nom] = classe

        # Une classe de l'année précédente pour l'historique
        Classe.objects.get_or_create(
            nom="Licence 1 Informatique", formation=formations[0], annee_academique=ancienne,
            defaults={"ordre": 1},
        )
        return list(classes.values())

    def _salles(self):
        salles = []
        for nom, type_salle, capacite, batiment in [
            ("Salle A1", "COURS", 40, "Bloc A"),
            ("Salle A2", "COURS", 30, "Bloc A"),
            ("Labo Info 1", "TP", 25, "Bloc B"),
            ("Studio Vidéo", "TP", 15, "Bloc C"),
            ("Amphi 200", "AMPHI", 200, "Bâtiment central"),
        ]:
            salle, _ = Salle.objects.get_or_create(
                nom=nom,
                defaults={"type": type_salle, "capacite": capacite, "batiment": batiment,
                          "projecteur": True, "ordinateurs": type_salle == "TP"},
            )
            salles.append(salle)
        return salles

    def _matieres(self):
        donnees = [
            ("MAT101", "Algorithmique et programmation"),
            ("MAT102", "Bases de données relationnelles"),
            ("MAT103", "Développement web (HTML/CSS/JS)"),
            ("MAT201", "Python & Django"),
            ("MAT202", "Statistiques et probabilités"),
            ("MAT203", "Machine Learning"),
            ("MAT301", "Marketing digital"),
            ("MAT302", "Community management"),
            ("MAT401", "Montage vidéo"),
            ("MAT402", "Motion design"),
        ]
        matieres = []
        for code, nom in donnees:
            matiere, _ = Matiere.objects.get_or_create(code=code, defaults={"nom": nom})
            matieres.append(matiere)
        return matieres

    def _matieres_classes(self, classes, matieres):
        plan = {
            "Licence 1 Informatique": [matieres[0], matieres[1], matieres[2]],
            "Licence 2 Informatique": [matieres[3], matieres[4]],
            "Master 1 Data": [matieres[5], matieres[4]],
            "Marketing digital — session 1": [matieres[6], matieres[7]],
            "Montage vidéo — session 1": [matieres[8], matieres[9]],
        }
        for classe in classes:
            for matiere in plan.get(classe.nom, []):
                MatiereClasse.objects.get_or_create(
                    matiere=matiere, classe=classe,
                    defaults={"coefficient": 2, "volume_horaire": 4},
                )

    def _comptes(self, genres, ancienne):
        admin, _ = creer_utilisateur(
            role=Role.ADMIN, matricule="ADM-DEMO01",
            first_name="Samsouna", last_name="SAKANDE",
            genre=genres["F"], email="admin@larrypage.bf", telephone="+22670000001",
            date_nais=date(1998, 4, 12), mot_de_passe=MOT_DE_PASSE,
        )
        admin.doit_changer_mot_de_passe = False
        admin.is_superuser = True
        admin.save(update_fields=["doit_changer_mot_de_passe", "is_superuser"])

        fonction, _ = FonctionAgent.objects.get_or_create(
            code="SCO", defaults={"nom": "Scolarité", "role": "AGENT",
                                  "description": "Gestion des inscriptions et de la scolarité"}
        )
        agent, _ = creer_utilisateur(
            role=Role.AGENT, matricule="AGT-DEMO01",
            first_name="Awa", last_name="TRAORE", genre=genres["F"],
            email="agent@larrypage.bf", telephone="+22670000002",
            date_nais=date(1995, 8, 3), mot_de_passe=MOT_DE_PASSE,
            fonctions=[fonction],
        )
        agent.doit_changer_mot_de_passe = False
        agent.save(update_fields=["doit_changer_mot_de_passe"])
        return admin

    def _enseignants(self, genres, specialites):
        base = [
            ("ENS-DEMO01", "Ibrahim", "OUEDRAOGO", "M", ["INFO"]),
            ("ENS-DEMO02", "Fatou", "SANOU", "F", ["MARK", "GEST"]),
            ("ENS-DEMO03", "Karim", "KONE", "M", ["AUDIO"]),
        ]
        enseignants = []
        for i, (matricule, prenom, nom, g, spec_codes) in enumerate(base):
            utilisateur, mot_de_passe = creer_utilisateur(
                role=Role.ENSEIGNANT, matricule=matricule,
                first_name=prenom, last_name=nom, genre=genres[g],
                email=f"{prenom.lower()}.{nom.lower()}@larrypage.bf",
                telephone=f"+2267000001{i}",
                date_nais=date(1988, 1 + i, 10),
                mot_de_passe=MOT_DE_PASSE,
                specialites=[specialites[c] for c in spec_codes],
            )
            utilisateur.doit_changer_mot_de_passe = False
            utilisateur.save(update_fields=["doit_changer_mot_de_passe"])
            enseignants.append(utilisateur.profil_enseignant)
        return enseignants

    def _etudiants(self, genres, classes, annee):
        noms = [
            ("Aminata", "SAWADOGO", "F"), ("Boureima", "ZONGO", "M"),
            ("Clarisse", "KABORE", "F"), ("Drissa", "COULIBALY", "M"),
            ("Estelle", "NIKIEMA", "F"), ("Farid", "TAPSOBA", "M"),
            ("Gloria", "OUATTARA", "F"), ("Hamado", "SAWADOGO", "M"),
            ("Ines", "BATIONO", "F"), ("Jonas", "COMPAORE", "M"),
            ("Kelly", "ILBOUDO", "F"), ("Lassina", "DIALLO", "M"),
        ]
        etudiants = []
        for i, (prenom, nom, g) in enumerate(noms):
            matricule = f"ETU-DEMO{i + 1:02d}"
            classe = classes[i % 5]
            utilisateur, _ = creer_utilisateur(
                role=Role.ETUDIANT, matricule=matricule,
                first_name=prenom, last_name=nom, genre=genres[g],
                email=f"{prenom.lower()}.{nom.lower()}@etudiant.bf",
                telephone=f"+226750000{i:02d}",
                date_nais=date(2000 + (i % 5), 1 + (i % 12), 5 + (i % 20)),
                mot_de_passe=MOT_DE_PASSE,
            )
            utilisateur.doit_changer_mot_de_passe = False
            utilisateur.save(update_fields=["doit_changer_mot_de_passe"])
            inscription, _ = Inscription.objects.get_or_create(
                etudiant=utilisateur.profil_etudiant,
                classe=classe,
                annee_academique=annee,
                defaults={
                    "parcours": classe.formation.parcours,
                    "statut": StatutInscription.VALIDEE,
                    "duree": classe.formation.duree,
                    "etablissement_accueil": "LARRY PAGE Digital Training Center",
                },
            )
            etudiants.append(utilisateur.profil_etudiant)
        return etudiants

    def _parents(self, genres, etudiants):
        parent, _ = creer_utilisateur(
            role=Role.PARENT, matricule="PAR-DEMO01",
            first_name="Moussa", last_name="SAWADOGO", genre=genres["M"],
            email="parent@larrypage.bf", telephone="+22676000001",
            date_nais=date(1975, 6, 20), mot_de_passe=MOT_DE_PASSE,
            enfants=etudiants[:2],
        )
        parent.doit_changer_mot_de_passe = False
        parent.save(update_fields=["doit_changer_mot_de_passe"])

    def _enseignements(self, enseignants, classes, annee):
        enseignement_par_classe = {}
        for classe in classes:
            matieres = list(classe.matieres_classes.select_related("matiere"))
            for index, matiere_classe in enumerate(matieres):
                enseignant = enseignants[index % len(enseignants)]
                enseignement, _ = Enseignement.objects.get_or_create(
                    enseignant=enseignant,
                    matiere_classe=matiere_classe,
                    annee_academique=annee,
                )
                enseignement_par_classe.setdefault(classe.pk, []).append(enseignement)
        return [e for liste in enseignement_par_classe.values() for e in liste]

    def _seances(self, enseignements, salles):
        lundi = timezone.localdate() - timedelta(days=timezone.localdate().weekday())
        heures = [8, 10, 14, 16]
        for index, enseignement in enumerate(enseignements):
            decalage_semaine, position = divmod(index, len(heures) * 5)
            jour, creneau = divmod(position, len(heures))
            heure = heures[creneau]
            debut = time(heure, 0)
            fin = time(heure + 2, 0)
            salle = salles[index % len(salles)]
            Seance.objects.get_or_create(
                enseignement=enseignement,
                date=lundi + timedelta(days=jour + 7 * decalage_semaine),
                heure_debut=debut,
                defaults={"heure_fin": fin, "salle": salle, "type_cours": TypeCours.COURS},
            )

    def _evaluations(self, enseignements):
        types = [TypeEvaluation.DEVOIR, TypeEvaluation.INTERRO, TypeEvaluation.EXAMEN]
        for index, enseignement in enumerate(enseignements):
            evaluation, creee = Evaluation.objects.get_or_create(
                enseignement=enseignement,
                titre=f"Évaluation {types[index % len(types)].label} — {enseignement.matiere.nom}",
                defaults={
                    "type": types[index % len(types)],
                    "date": timezone.localdate() - timedelta(days=7 + index),
                },
            )
            if not creee:
                continue
            inscriptions = enseignement.classe.inscriptions.filter(statut=StatutInscription.VALIDEE)
            for position, inscription in enumerate(inscriptions):
                note = Decimal(str(8 + (position + index) % 12)) + Decimal("0.5")
                if note > 20:
                    note = Decimal("20")
                Note.objects.get_or_create(
                    evaluation=evaluation, etudiant=inscription.etudiant,
                    defaults={"note": note},
                )

    def _frais(self, classes):
        for classe in classes:
            Frais.objects.get_or_create(
                classe=classe, libelle="Frais d'inscription",
                defaults={"montant": Decimal("25000"), "description": "Dossier d'inscription"},
            )
            Frais.objects.get_or_create(
                classe=classe, libelle="Scolarité annuelle",
                defaults={"montant": Decimal("150000"), "recurrent": False},
            )
            Frais.objects.get_or_create(
                classe=classe, libelle="Mensualité",
                defaults={"montant": Decimal("20000"), "recurrent": True},
            )

    def _paiements(self, etudiants):
        methodes = list(MethodesPaiement.values)
        for index, etudiant in enumerate(etudiants):
            inscription = etudiant.inscriptions.filter(statut=StatutInscription.VALIDEE).first()
            if inscription is None:
                continue
            frais_inscription = Frais.objects.filter(classe=inscription.classe,
                                                     libelle="Frais d'inscription").first()
            frais_scolarite = Frais.objects.filter(classe=inscription.classe,
                                                   libelle="Scolarité annuelle").first()
            if frais_inscription:
                Paiement.objects.get_or_create(
                    etudiant=etudiant, frais=frais_inscription,
                    defaults={"montant": frais_inscription.montant,
                              "methode": methodes[index % len(methodes)]},
                )
            if frais_scolarite and index % 3 != 2:
                montant = frais_scolarite.montant if index % 3 == 0 else Decimal("75000")
                Paiement.objects.get_or_create(
                    etudiant=etudiant, frais=frais_scolarite,
                    defaults={"montant": montant, "methode": methodes[index % len(methodes)]},
                )
