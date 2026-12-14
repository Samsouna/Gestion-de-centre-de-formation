# 🎓 Scholar — Logiciel de gestion de centre de formation

![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-7952B3?logo=bootstrap&logoColor=white)
![Statut](https://img.shields.io/badge/tests-25%20pass%C3%A9s-brightgreen)

**Scholar** est une application web de gestion complète pour un centre de formation.
Elle centralise la gestion des utilisateurs, des formations, des inscriptions, de la
scolarité (frais et paiements) et de la vie pédagogique (emploi du temps, notes, présences).

Développée pour le **LARRY PAGE Digital Training Center**, l'application s'appuie sur une
architecture **3-tiers / MTV** et une interface entièrement **en français**.

---

## ✨ Fonctionnalités

### 👥 Utilisateurs & rôles
- Authentification par **matricule** ou **email**
- 5 rôles : **Administrateur**, **Agent**, **Enseignant**, **Étudiant**, **Parent**
- Génération automatique des matricules (`ADM`, `AGT`, `ENS`, `ETU`, `PAR`)
- Activation / désactivation de comptes, réinitialisation de mot de passe
- Profils dédiés (étudiant, parent, enseignant)

### 🏫 Formations
- Types de formation, parcours, formations et classes
- Années académiques et spécifications
- Suivi des effectifs par classe

### 📝 Scolarité
- Inscriptions avec contrôle de cohérence (parcours / année de la classe)
- Frais de scolarité et échéanciers
- Paiements avec reçus et validation des conditions
- Gestion des documents et du dossier étudiant
- Espace parent pour suivre les enfants inscrits

### 📚 Vie pédagogique
- Salles, matières et affectation des matières aux classes
- Emploi du temps hebdomadaire (grille par jour et créneau)
- Séances de cours et suivi des présences
- Évaluations et saisie des notes avec contrôle des barèmes
- Relevé de notes par étudiant

### 📊 Tableau de bord
- Statistiques en temps réel (effectifs, inscriptions, paiements)
- Graphiques **Chart.js** (histogramme et diagramme circulaire)
- Journal d'audit des actions sensibles
- Recherche globale

---

## 🛠️ Stack technique

| Élément | Technologie |
|---|---|
| Langage | Python 3.14 |
| Framework web | Django 5.2 |
| Base de données | SQLite |
| Interface | Bootstrap 5 + Chart.js (CDN) |
| Authentification | Modèle utilisateur personnalisé (UUID + matricule) |
| Langue / Fuseau | Français (`fr-fr`) / `Africa/Ouagadougou` |

---

## 🗂️ Architecture des applications

```
config/        Configuration Django (settings, urls, wsgi/asgi)
core/          Authentification, rôles, menus, journal d'audit, recherche, tableau de bord
utilisateurs/  Comptes, profils et matricules
formations/    Types, parcours, formations, classes, années académiques
scolarite/     Inscriptions, frais, paiements, documents
cours/         Salles, matières, emploi du temps, séances, évaluations, notes, présences
templates/     Gabarits HTML (interface)
static/        Feuilles de style et ressources statiques
```

---

## 🚀 Installation locale

### 1. Cloner le dépôt
```bash
git clone https://github.com/Samsouna/Gestion-de-centre-de-formation.git
cd Gestion-de-centre-de-formation
```

### 2. Créer et activer un environnement virtuel
```bash
python -m venv .venv
```

**Windows (PowerShell) :**
```powershell
.\.venv\Scripts\Activate.ps1
```
**macOS / Linux :**
```bash
source .venv/bin/activate
```

> Si PowerShell bloque l'activation : `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 3. Installer les dépendances
```bash
pip install -r requirements.txt
```

### 4. Appliquer les migrations
```bash
python manage.py migrate
```

### 5. Charger les données de démonstration
```bash
python manage.py demo
```
Cette commande crée les rôles, une année académique, des formations, des classes,
des étudiants, des enseignants, des inscriptions, des paiements, des séances et des notes.

### 6. Lancer le serveur
```bash
python manage.py runserver
```
Ouvrez ensuite **http://127.0.0.1:8000**

---

## 🔑 Comptes de démonstration

| Rôle | Identifiant | Mot de passe |
|---|---|---|
| Administrateur | `ADM-DEMO01` | `Demo1234!` |
| Agent | `AGT-DEMO01` | `Demo1234!` |
| Enseignant | `ENS-DEMO01` | `Demo1234!` |
| Étudiant | `ETU-DEMO01` | `Demo1234!` |
| Parent | `PAR-DEMO01` | `Demo1234!` |

> La connexion est possible avec le **matricule** ou l'**email**.

---

## 🧪 Tests

```bash
python manage.py test
```
**25 tests** couvrent les règles métier des cinq applications (authentification,
formations, scolarité, cours, noyau).

---

## 📐 Règles métier principales

- **RG18** — Une inscription doit correspondre au parcours et à l'année de la classe choisie
- **RG22** — La date de fin doit être postérieure à la date de début
- **RG23** — Le matricule et l'email sont uniques
- **RG25** — Un paiement n'est possible que si l'inscription est validée dans la classe du frais
- Contrôle des barèmes de notes et unicité des évaluations par matière et classe

*(L'ensemble des règles RG01 à RG25 du cahier des charges est implémenté.)*

---

## 👩‍🎓 Auteure

**SAKANDE Samsouna**
Projet de fin d'études — *Mise en place d'un logiciel de gestion pour un centre de formation*

---

## 📄 Licence

Projet réalisé dans un cadre académique et de démonstration.
