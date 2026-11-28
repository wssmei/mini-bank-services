# BankServices

Application de gestion des services bancaires (*MiniBankServices*) illustrant l'articulation de plusieurs paradigmes de programmation dans un système client-serveur complet (**FastAPI / SQLAlchemy / PostgreSQL** + **React / Vite**).

---

## Fonctionnalités principales

### 1. Gestion des clients

- **Actions** : création, recherche, consultation et modification partielle de fiches clients.
- **Champs obligatoires** : `nom` et `prenom`.
- **Coordonnées facultatives** : `email`, `telephone`, `adresse` et `date_naissance` (validée sans date future).

### 2. Gestion des comptes

- **Compte Courant (`COURANT`)** : découvert autorisé jusqu'à **5 000,00 DA**.
- **Compte Épargne (`EPARGNE`)** : sans découvert, plafond de retrait de **100 000,00 DA**.
- **Numérotation** : génération automatique (`CRT-...`, `EPG-...`) ou saisie personnalisée.

### 3. Opérations bancaires

- **Opérations atomiques** : dépôts, retraits et virements entre deux comptes.
- **Confirmation explicite** : modale récapitulative (type, compte, montant, solde actuel et solde attendu) avant exécution.
- **Fiabilité et traçabilité** : calculs exacts en `Decimal` (`Numeric(14, 2)`), verrouillage pessimiste (`SELECT ... FOR UPDATE`) et journalisation complète des transactions.

### 4. Consultation & Statistiques

- **Historique** : consultation filtrée par type d'opération et période (`Africa/Algiers`, `UTC+1`).
- **Statistiques** : totaux d'activité globale sur la période et indicateurs détaillés par compte.

### 5. Rapports & Exports PDF

Exports disponibles au format **JSON** et **PDF** (**ReportLab**) :

- **Fiche Client** :
  - Nom complet et coordonnées facultatives affichées uniquement si renseignées (sans identifiant interne de base dans le PDF).
  - Liste des comptes associés et solde total cumulé.
- **Relevé de compte** :
  - Période obligatoire (`date_debut`, `date_fin`) par saisie manuelle ou raccourcis (`6 derniers mois`, `Cette année` en heure d'Algérie).
  - Solde d'ouverture calculé sur les opérations antérieures et totaux distincts (dépôts, virements reçus, retraits, virements émis, crédits/débits).
  - Détail chronologique par `(date_operation, id)` avec solde progressif recalculé et solde de clôture réconcilié (`solde_cloture = solde_ouverture + total_credits - total_debits`).

---

## Architecture et paradigmes

| Paradigme | Illustration dans le projet |
|---|---|
| **Impératif** | Boucles de calcul et normalisation dans `backend/app/services/operations.py` (`calculerSolde`, `calculerTotalOperations`) et `backend/app/services/rapports.py` |
| **Procédural** | Fonctions métier découplées (`verifierMontant`, `effectuerDepot`, `effectuerRetrait`, `effectuerVirement`, `construireFicheClient`, `construireReleveCompte`) |
| **Orienté Objet** | Hiérarchie polymorphique `CompteBancaire` → `CompteCourant` / `CompteEpargne` (`backend/app/models/domain.py`) et façade `Banque` (`backend/app/services/banque.py`) |
| **Fonctionnel** | Fonctions pures avec `filter()`, `map()`, `reduce()` sans mutation dans `backend/app/services/fonctionnel.py` |
| **Déclaratif** | Schémas Pydantic (`backend/app/schemas/`), requêtes SQLAlchemy (`select`, `GROUP BY`, `SUM`) et UI déclarative React (`frontend/src/`) |
| **Événementiel** | Routes HTTP FastAPI (`backend/app/api/v1/`), gestionnaire centralisé d'exceptions (`backend/app/api/errors.py`) et réactivité frontend (`useEffect`, gestionnaires d'événements) |

---

## Structure du dépôt

```text
MiniBankServices/
├── backend/
│   ├── alembic/                # Configuration et migrations Alembic
│   ├── app/
│   │   ├── api/v1/             # Routeurs REST (clients, comptes, operations, historique, statistiques, rapports)
│   │   ├── core/               # Configuration (.env) et exceptions métier
│   │   ├── db/                 # Base déclarative SQLAlchemy et session PostgreSQL
│   │   ├── models/             # Modèles ORM (Client, CompteBancaire, CompteCourant, CompteEpargne, Transaction)
│   │   ├── schemas/            # Schémas Pydantic
│   │   └── services/           # Logique métier, calculs fonctionnels, agrégats rapports et génération PDF
│   ├── scripts/init_db.py      # Initialisation du schéma sur base vide
│   ├── scripts/seed_db.py      # Jeu de données de démonstration (exécution explicite)
│   ├── sql/                    # Script SQL additif de référence
│   ├── tests/                  # Suite Pytest (unitaires + intégration API + migration)
│   ├── .env.example
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── api/                # Client HTTP JSON & téléchargements Blob PDF
    │   ├── components/         # Composants UI réutilisables et icônes SVG
    │   ├── modules/            # Dashboard, Clients, Comptes, Opérations, Consultation & Relevé PDF
    │   └── utils/              # Validation, formatage montants/dates (Africa/Algiers)
    ├── .env.example
    └── package.json
```

---

## Prérequis

- **Python** ≥ 3.14
- **PostgreSQL** (instance en cours d'exécution)
- **Node.js** ≥ 22 et **npm** ≥ 10

---

## Installation et configuration

### 1. Base de données PostgreSQL

Créez un utilisateur et une base dédiée (en tant que superutilisateur `postgres`) :

```sql
CREATE USER bankuser WITH PASSWORD 'votre_mot_de_passe';
CREATE DATABASE bankservices OWNER bankuser;
```

### 2. Backend

```bash
cd backend
python3 -m venv .venv        # Facultatif si .venv est déjà présent
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Modifiez `backend/.env` avec votre chaîne de connexion Psycopg 3 :

```dotenv
APP_NAME=BankServices
APP_ENV=development
DATABASE_URL=postgresql+psycopg://bankuser:votre_mot_de_passe@localhost:5432/bankservices
SQL_ECHO=False
```

> **Note :** `DATABASE_URL` doit obligatoirement utiliser le préfixe `postgresql+psycopg://`.

### 3. Frontend

```bash
cd frontend
npm install
```

Configuration optionnelle (`frontend/.env.local`) si le backend n'écoute pas sur l'adresse par défaut :

```dotenv
VITE_API_URL=http://127.0.0.1:8000/api/v1
```

---

## Initialisation et migration de la base de données

### Nouvelle base de données (vierge)

Exécutez `init_db.py` depuis le dossier `backend/` (après configuration de `backend/.env`), puis marquez la révision Alembic comme appliquée :

```bash
cd backend
source .venv/bin/activate
python -m scripts.init_db
alembic stamp head
```

### Base de données existante (sans perte de données)

Si la base a déjà été initialisée précédemment via `init_db.py` et contient des clients, comptes ou transactions :

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
```

La migration `0001_client_optional_fields` vérifie l'existence de la table `clients` et n'ajoute via `ALTER TABLE` que les colonnes manquantes (`email`, `telephone`, `adresse`, `date_naissance` nulles par défaut), en préservant intégralement les données existantes. Un script SQL équivalent est également fourni dans `backend/sql/001_add_client_profile_fields.sql`.

---

## Données de démonstration (`seed`)

Le script `backend/scripts/seed_db.py` est séparé de `init_db.py` et ne s'exécute jamais automatiquement au démarrage de l'application.

### Peuplement sur base vierge (idempotent)

```bash
cd backend
source .venv/bin/activate
python -m scripts.seed_db
```

### Remplacement sécurisé d'une base existante

1. Effectuer une sauvegarde préalable avant toute suppression :

```bash
mkdir -p backups
pg_dump --format=custom --file=backups/bankservices_avant_reset.dump postgresql://bankuser:votre_mot_de_passe@localhost:5432/bankservices
```

2. Exécuter le remplacement explicite (exige la confirmation exacte du nom de base `bankservices`) :

```bash
cd backend
source .venv/bin/activate
python -m scripts.seed_db --reset --confirm-reset bankservices
```

---

## Lancement de l'application

Dans deux terminaux distincts :

```bash
# Terminal 1 — Backend
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload
```

```bash
# Terminal 2 — Frontend
cd frontend
npm run dev
```

| Service | URL |
|---|---|
| Interface Web (Frontend) | http://localhost:5173 |
| Base API REST | http://127.0.0.1:8000/api/v1 |
| Documentation Swagger | http://127.0.0.1:8000/docs |

---

## Nouveaux endpoints de rapports

- **Fiche Client (JSON)** : `GET /api/v1/clients/{client_id}/rapport`
- **Fiche Client (PDF)** : `GET /api/v1/clients/{client_id}/rapport/pdf`
- **Relevé de compte (JSON)** : `GET /api/v1/comptes/{compte_id}/releve?date_debut=AAAA-MM-JJ&date_fin=AAAA-MM-JJ`
- **Relevé de compte (PDF)** : `GET /api/v1/comptes/{compte_id}/releve/pdf?date_debut=AAAA-MM-JJ&date_fin=AAAA-MM-JJ`

---

## Documentation

- [Rapport du projet (PDF)](docs/report/rapport.pdf)
- [Source du rapport (Markdown)](docs/report/rapport.md)
- [Diagramme de classes (PDF)](docs/class-diagram/class-diagram.pdf)
- [Diagramme de classes (PlantUML)](docs/class-diagram/class-diagram.puml)

---

## Tests et build de production

### Tests backend (`pytest`)

Les tests utilisent par défaut SQLite en mémoire ou temporaire et **ne nécessitent ni PostgreSQL ni fichier `.env`** :

```bash
cd backend
source .venv/bin/activate
python -m pytest
```

Pour exécuter la suite contre une base PostgreSQL dédiée aux tests (les tables y sont réinitialisées) :

```bash
TEST_DATABASE_URL=postgresql+psycopg://user:motdepasse@localhost/bankservices_test python -m pytest
```

### Tests frontend et build

```bash
cd frontend
node --test tests/fixes.test.mjs
npm run build
```
