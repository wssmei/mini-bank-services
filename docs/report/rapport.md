## 1. Introduction

### 1.1 Contexte et problématique

La conception d’une application bancaire exige une fiabilité stricte sur les traitements financiers : chaque dépôt, retrait ou virement doit respecter des règles de gestion précises, préserver l’exactitude décimale des montants et produire un historique traçable. Parallèlement, une application Web moderne réunit des besoins hétérogènes : persistance relationnelle, validation d’entrées, polymorphisme métier, transformations de collections et réactivité de l’interface.

Le projet **BankServices** (*MiniBankServices*) s’inscrit dans le module *Programming Paradigms* pour démontrer concrètement comment plusieurs paradigmes de programmation peuvent coexister de manière pertinente au sein d’un même logiciel.

### 1.2 Objectifs et portée de la simulation

Le projet poursuit deux objectifs complémentaires :

1. **Réaliser un simulateur bancaire fonctionnel** couvrant la gestion des clients, l’ouverture de comptes courants et épargne, les opérations atomiques, la consultation d’historiques, les statistiques et l’export de documents PDF.
2. **Mettre en œuvre et comparer six paradigmes de programmation** (impératif, procédural, orienté objet, fonctionnel, déclaratif et événementiel), en associant chaque approche aux responsabilités techniques les plus adaptées.

L’application fonctionne uniquement avec des **données fictives** en dinars algériens (`DA`) sous le fuseau `Africa/Algiers` (`UTC+1`). Le jeu de démonstration en base PostgreSQL regroupe **7 clients**, **10 comptes** et **24 transactions**, incluant un compte courant en découvert autorisé.

## 2. Architecture et conception

### 2.1 Architecture 3-tiers et technologies

**BankServices** sépare nettement trois couches :

- **Présentation (`frontend/`) :** interface **React 19.3** / **Vite 8.3** stylée avec **Tailwind CSS 4.3**, structurée en composants UI (`frontend/src/components/`), fonctions utilitaires (`frontend/src/utils/`), client HTTP centralisé (`frontend/src/api/client.js`) et cinq modules (`Tableau de bord`, `Clients`, `Comptes`, `Opérations`, `Consultation et statistiques`).
- **Métier et API (`backend/`) :** API REST **Python 3.14** / **FastAPI 0.165** avec validation **Pydantic 2.14** et génération PDF **ReportLab 5.1**. Les routeurs (`backend/app/api/v1/`) délèguent aux services (`backend/app/services/`), et `enregistrer_gestionnaires_erreurs()` (`backend/app/api/errors.py`) enregistre `gerer_erreur_metier` via `app.add_exception_handler(BankError, ...)` pour renvoyer des réponses HTTP JSON uniformes.
- **Persistance (`PostgreSQL` + `SQLAlchemy 2.1` + `Psycopg 3`):** base relationnelle gérant `clients`, `comptes`, `transactions` et `alembic_version` (**Alembic 1.20**), configurée via `backend/app/core/config.py`.

### 2.2 Modèle de données relationnel

Le schéma défini dans `backend/app/models/domain.py` comporte trois tables :

- **`clients` :** `id` (PK), `nom`, `prenom`, et quatre colonnes facultatives ajoutées par la migration `0001_client_optional_fields` (`email`, `telephone`, `adresse`, `date_naissance` de type `DATE`).
- **`comptes` :** table unique polymorphe (*Single-Table Inheritance* sur `type_compte`) regroupant `id` (PK), `numero` (unique, 4–20 caractères), `solde` (`Numeric(14, 2)`) et `client_id` (`ForeignKey("clients.id")`, non nul).
- **`transactions` :** `id` (PK), `compte_id` (`ForeignKey("comptes.id")`, non nul), `type_operation` (`DEPOT`, `RETRAIT`, `VIREMENT_DEBIT`, `VIREMENT_CREDIT`), `montant` (`Numeric(14, 2)`), `solde_apres` (`Numeric(14, 2)`) et `date_operation` (`DateTime(timezone=True)` en UTC).

Aucune clé étrangère n’active `ON DELETE CASCADE`, protégeant l’historique contre toute suppression involontaire.

### 2.3 Précision financière et fuseau horaire

Pour éviter les imprécisions binaires de `float`, tous les montants reposent sur `Decimal` et `Numeric(14, 2)` quantifiés à `CENT = Decimal("0.01")`. Côté API, `MontantOperation` (`backend/app/schemas/operation.py`) et `verifierMontant()` rejettent `int` et `float` JSON bruts au profit de chaînes décimales exactes. Côté React, les calculs de solde disponible et de solde attendu utilisent des centimes entiers (`BigInt` dans `frontend/src/utils/comptes.js`). Les dates saisies au format local `Africa/Algiers` sont converties en bornes UTC `[debut_utc, fin_utc[` par `bornesUtc()` (`backend/app/services/historique.py`).

### 2.4 Diagramme de classes UML

Le diagramme ci-dessous (Figure 1) modélise les sept éléments du domaine orienté objet (`Client`, `CompteBancaire`, `CompteCourant`, `CompteEpargne`, `Transaction`, `Banque` et `TypeOperation`), fidèlement à `backend/app/models/domain.py` et `backend/app/services/banque.py`.

<figure class="uml" id="fig-1">
  <img src="../class-diagram/class-diagram.svg" alt="Diagramme de classes UML de BankServices" />
  <figcaption>Figure 1 — Diagramme de classes UML du modèle du domaine bancaire et de la façade Banque.</figcaption>
</figure>

## 3. Fonctionnalités réalisées

### 3.1 Tableau de bord

Le module `Tableau de bord` (`frontend/src/modules/dashboard/DashboardPage.jsx`) présente les indicateurs instantanés du système (Figure 2) : total des clients (`7`), nombre de comptes (`10` : `6` courants, `4` épargne), solde global actuel (`326 100,50 DA`), synthèse des opérations (`21` opérations regroupées), graphique en anneau (`AccountDistribution.jsx`) et accès rapides.

<figure class="single" id="fig-2">
  <img src="images/dashboard.png" alt="Tableau de bord BankServices" />
  <figcaption>Figure 2 — Tableau de bord affichant les indicateurs globaux, la synthèse des opérations et la répartition des comptes.</figcaption>
</figure>

### 3.2 Gestion des clients

Réalisée dans `backend/app/services/clients.py`, `backend/app/api/v1/clients.py` et `frontend/src/modules/clients/` (Figure 3) :

- Création (`POST /api/v1/clients`) avec `nom` et `prenom` obligatoires, plus `email` (`EmailStr`), `telephone` (au moins 6 chiffres), `adresse` et `date_naissance` (date sans heure, jamais future) facultatifs.
- Recherche insensible à la casse (`GET /api/v1/clients?q=...`) avec échappement `%`/`_`, complétée côté client pour le multi-mots.
- Consultation détaillée (`GET /api/v1/clients/{id}`) et mise à jour partielle (`PATCH /api/v1/clients/{id}`) permettant de modifier ou d’effacer les champs optionnels.

<figure class="single" id="fig-3">
  <img src="images/clients-management.png" alt="Gestion des clients BankServices" />
  <figcaption>Figure 3 — Module Clients : liste des clients enregistrés et barre de recherche dynamique.</figcaption>
</figure>

### 3.3 Gestion des comptes bancaires

Réalisée dans `backend/app/services/comptes.py`, `backend/app/api/v1/comptes.py` et `frontend/src/modules/comptes/` (Figures 4 et 5) :

- Ouverture de comptes `COURANT` ou `EPARGNE` pour un client existant (`POST /api/v1/comptes`), initialisés à `0.00 DA`.
- Numéro généré (`CRT-XXXXXXXX` / `EPG-XXXXXXXX`) ou saisi manuellement selon un motif validé (`HTTP 409` en cas de doublon).
- Consultation du détail et du solde (`GET /api/v1/comptes/{id}` et `/solde`), incluant le découvert autorisé et le solde disponible au retrait (illustré à la Figure 5 pour un compte courant en découvert de `-1 250,00 DA`).

<table class="pair">
  <tr>
    <td><figure id="fig-4">
      <img src="images/accounts-management.png" alt="Liste des comptes bancaires" />
      <figcaption>Figure 4 — Répertoire des comptes courants et épargne avec recherche et soldes actuels.</figcaption>
    </figure></td>
    <td><figure id="fig-5">
      <img src="images/overdraft-account.png" alt="Détail d’un compte courant en découvert" />
      <figcaption>Figure 5 — Modale de détail du compte CRT-2026-005 illustrant le découvert autorisé et le solde disponible.</figcaption>
    </figure></td>
  </tr>
</table>

### 3.4 Opérations bancaires et règles de gestion

Réalisées dans `backend/app/models/domain.py`, `backend/app/services/operations.py`, `backend/app/services/banque.py` et `frontend/src/modules/operations/` :

- **Validation des montants (`verifierMontant`) :** rejette toute valeur nulle, négative, flottante, non finie ou à plus de deux décimales (`MontantInvalideError`, `HTTP 400`).
- **Compte courant (`CompteCourant`) :** autorise un découvert jusqu’à `DECOUVERT_MAX = 5000.00 DA`.
- **Compte épargne (`CompteEpargne`) :** interdit tout découvert et plafonne chaque retrait à `PLAFOND_RETRAIT = 100000.00 DA`. Tout dépassement lève `FondsInsuffisantsError` (`HTTP 422`).
- **Virement atomique (`effectuerVirement` / `Banque.virer`) :** interdit un virement sur le même compte (`VirementInvalideError`), verrouille les deux comptes par identifiant croissant (`SELECT ... FOR UPDATE`), puis exécute débit, crédit et double journalisation (`VIREMENT_DEBIT`, `VIREMENT_CREDIT`) dans une unique transaction SQL via `dans_transaction()`.
- **Confirmations explicites :** avant exécution d’un dépôt, retrait (`FormulaireDepotRetrait.jsx`) ou virement (`FormulaireVirement.jsx`), une modale récapitule l’opération, le compte, le montant et le solde attendu (Figure 6), tout en bloquant la double soumission.

<figure class="single" id="fig-6">
  <img src="images/banking-operations.png" alt="Modale de confirmation d’un dépôt bancaire" />
  <figcaption>Figure 6 — Modale de confirmation explicite avant exécution d’un dépôt avec calcul du solde attendu.</figcaption>
</figure>

### 3.5 Historique et statistiques

Réalisés dans `backend/app/services/historique.py`, `backend/app/services/statistiques.py` et `frontend/src/modules/consultation/` (Figures 7 et 8) :

- **Historique (`GET /api/v1/comptes/{id}/operations`) :** liste antichronologique filtrable par type d’opération et par dates locales d’Algérie (Figure 7).
- **Statistiques globales (`GET /api/v1/statistiques`) :** agrège en SQL dépôts, retraits et virements (ligne débit uniquement). L’onglet UI (Figure 8) n’affiche que ces données d’activité périodique, évitant la duplication des soldes actuels déjà présents sur le `Tableau de bord`.
- **Statistiques par compte (`GET /api/v1/comptes/{id}/statistiques`) :** détaille dépôts, retraits, virements émis/reçus et variation nette.

<table class="pair">
  <tr>
    <td><figure id="fig-7">
      <img src="images/account-history.png" alt="Historique des opérations d’un compte" />
      <figcaption>Figure 7 — Consultation de l’historique d’un compte avec filtres par type et période.</figcaption>
    </figure></td>
    <td><figure id="fig-8">
      <img src="images/global-statistics.png" alt="Statistiques globales d’activité" />
      <figcaption>Figure 8 — Statistiques globales filtrées par période (dépôts, retraits et virements).</figcaption>
    </figure></td>
  </tr>
</table>

### 3.6 Rapports PDF (Fiche Client et Relevé de compte)

Réalisés dans `backend/app/services/rapports.py`, `backend/app/services/pdf.py`, `backend/app/api/v1/rapports.py` et `ReleveCompte.jsx` :

- **Fiche Client (`/clients/{id}/rapport` et `/rapport/pdf`) :** affiche en grille structurée le nom complet et les coordonnées facultatives renseignées (sans exposer l’identifiant interne de base sur le PDF), la synthèse des avoirs et le tableau des comptes (`BankServices_Fiche_Client_{id}.pdf`).
- **Relevé de compte (`/comptes/{id}/releve` et `/releve/pdf`) :** utilise des dates obligatoires avec saisie manuelle ou raccourcis (`6 derniers mois`, `Cette année` en heure d’Algérie). Le service calcule le solde d’ouverture avant `date_debut`, trie les opérations de la période par `(date_operation, id)` et recalcule chaque solde progressif en garantissant `solde_cloture = solde_ouverture + total_credits - total_debits` (`BankServices_Releve_{numero}_{debut}_{fin}.pdf`). Les Figures 9 et 10 rapprochent l’aperçu Web et le document PDF généré.

<table class="pair statement">
  <tr>
    <td><figure id="fig-9">
      <img src="images/account-statement-preview.png" alt="Prévisualisation Web du relevé de compte" />
      <figcaption>Figure 9 — Interface de préparation et prévisualisation chronologique du relevé de compte.</figcaption>
    </figure></td>
    <td><figure id="fig-10">
      <img src="images/account-statement-pdf.png" alt="Relevé de compte exporté en PDF" />
      <figcaption>Figure 10 — Relevé de compte BankServices exporté au format PDF (ReportLab).</figcaption>
    </figure></td>
  </tr>
</table>

### 3.7 Périmètre réalisé vs éléments reportés ou en attente

Sur le plan logiciel, les 4 modules fonctionnels, les 9 contraintes métier et les 6 paradigmes de programmation demandés dans le cahier des charges sont implémentés, complétés par les champs optionnels client, les modales de confirmation et les exports PDF. En revanche, l’authentification, les états de compte (`ACTIF`, `GELÉ`, `BLOQUÉ`, `CLÔTURÉ`) et la suppression physique (`DELETE` renvoie `HTTP 405`) restent écartés ou reportés hors du périmètre de cette version.

## 4. Analyse comparative des paradigmes de programmation

### 4.1 Tableau comparatif obligatoire

| Paradigme | Fonctionnalité réalisée | Fichier / classe / fonction | Justification |
|---|---|---|---|
| **Impératif** | Validation numérique étape par étape, calcul itératif des soldes et cumuls de relevé | `backend/app/services/operations.py` (`verifierMontant`, `calculerSolde`, `calculerTotalOperations`), `backend/app/services/rapports.py` (`construireReleveCompte`) | Exécution séquentielle pilotée par conditions (`if`/`elif`/`raise`), boucles `for` et mutation explicite de variables locales accumulatrices (`solde += ...`, `solde_courant -= ...`). Adapté aux contrôles numériques stricts et auditables. |
| **Procédural** | Décomposition modulaire des cas d’usage métier, opérations atomiques et gestion transactionnelle | `backend/app/services/clients.py` (`creerClient`, `modifierClient`), `comptes.py` (`creerCompte`), `operations.py` (`effectuerDepot`, `effectuerRetrait`, `effectuerVirement`, `dans_transaction`) | Structuration en procédures et fonctions réutilisables sans état interne propre, paramétrées par la session et découplant la modification métier du commit/rollback encadré par `dans_transaction()`. |
| **Orienté objet** | Entités bancaires, héritage STI, polymorphisme des retraits, façade et hiérarchie d’erreurs | `backend/app/models/domain.py` (`Client`, `CompteBancaire`, `CompteCourant`, `CompteEpargne`, `Transaction`), `banque.py` (`Banque`), `exceptions.py` (`BankError`) | Encapsulation de `solde` via `deposer()`/`retirer()`, redéfinition polymorphique de `peut_retirer()` selon le type de compte, façade `Banque` et spécialisation des exceptions métier. |
| **Fonctionnel** | Filtrage, projection en lignes d’affichage, cumul par type et simulation pure de frais | `backend/app/services/fonctionnel.py` (`filtrerParType`, `versAffichage`, `totaliserParType`, `calculerFrais`, `totaliserFraisSimules`) | Enchaînement de fonctions d’ordre supérieur (`filter()`, `map()`, `functools.reduce()`) sur des données non modifiées, sans accès SQL ni état global, assurant déterminisme et immutabilité des entrées. |
| **Déclaratif** | Schéma ORM, contrats de validation, agrégats SQL et rendu d’interface React | `backend/app/models/domain.py`, `backend/app/schemas/` (`SchemaBase`), `statistiques.py` (`_totaux_par_type`), `frontend/src/modules/dashboard/DashboardPage.jsx` | Description directe du résultat attendu plutôt que du chemin d’exécution : requêtes SQL `SELECT ... GROUP BY` (`COUNT`, `SUM`), règles Pydantic (`extra="forbid"`) et vues JSX dérivées de l’état. |
| **Événementiel** | Réactivité de l’interface Web aux actions et saisies de l’opérateur | `frontend/src/modules/operations/FormulaireDepotRetrait.jsx`, `FormulaireVirement.jsx`, `frontend/src/modules/consultation/HistoriqueCompte.jsx`, `ReleveCompte.jsx` | Déclenchement explicite de gestionnaires d’événements UI (`onSubmit` ouvrant les modales de confirmation, `onClick` confirmant/annulant ou appliquant un préréglage, `onChange` mettant à jour filtres et champs, callbacks `onReussi`). |

### 4.2 Articulation du module fonctionnel et des requêtes SQL

Le module `backend/app/services/fonctionnel.py` implémente les opérations fonctionnelles pures demandées (`filtrerParType`, `versAffichage`, `totaliserParType`, `calculerFrais`, `totaliserFraisSimules`), testées pour l’immutabilité des collections reçues et leur concordance avec `calculerTotalOperations()`.

En production HTTP, les services `historique.py` et `statistiques.py` exécutent directement des requêtes SQL filtrées et agrégées (`COUNT`, `SUM`, `GROUP BY`) sur PostgreSQL. Ce choix évite de charger toute la table `transactions` en mémoire lors d’une requête Web, tout en conservant une cohérence vérifiée par tests croisés entre SQL et fonctions pures. Par ailleurs, `calculerFrais()` (`1 %`) demeure une simulation pure non débitée lors des retraits.

### 4.3 Réponses aux huit questions de synthèse

1. **Quels paradigmes avez-vous utilisés dans votre application ?**

   Six paradigmes : impératif, procédural, orienté objet, fonctionnel, déclaratif et événementiel, répartis selon les besoins de chaque couche.

2. **Est-il possible d’utiliser plusieurs paradigmes dans un même langage de programmation ?**

   Oui. Python et JavaScript sont multiparadigmes : Python combine classes et polymorphisme (POO), procédures transactionnelles (procédural), boucles de contrôle (impératif), `filter`/`map`/`reduce` sans mutation (fonctionnel) et définitions ORM/Pydantic (déclaratif).

3. **Quelle partie de votre application se prête le mieux à la programmation orientée objet ? Pourquoi ?**

   La modélisation des comptes (`CompteBancaire`, `CompteCourant`, `CompteEpargne`) et la façade `Banque`. Le solde doit être encapsulé et la règle de retrait dépend de la classe du compte, ce que l’héritage et le polymorphisme (`peut_retirer()`) expriment proprement sans multiplier les conditions par type.

4. **Quelle est la différence entre programmation procédurale et programmation fonctionnelle ?**

   L’approche procédurale organise des traitements en procédures pouvant modifier l’état des objets ou persister en base (`effectuerDepot` modifie `compte.solde`). L’approche fonctionnelle repose sur des fonctions pures et déterministes (`filtrerParType`, `calculerFrais`) sans effet de bord ni altération des arguments.

5. **Pourquoi la programmation événementielle est-elle importante pour les applications Web ?**

   Une interface Web réagit à des sollicitations asynchrones imprévisibles de l’utilisateur (clics, saisies de filtres, soumissions de formulaires, confirmations modales, réponses serveur). Les gestionnaires d’événements permettent d’orchestrer ces interactions sans bloquer l’interface.

6. **Quels sont les avantages d’une interface déclarative ?**

   React décrit directement l’interface correspondant à un état donné (`chargement`, `erreur`, `confirmationOuverte`) sans piloter manuellement chaque mise à jour du DOM. Cela limite les bugs de synchronisation visuelle et favorise le découpage en composants réutilisables (`Bouton`, `Champ`, `Modal`).

7. **Quel paradigme facilite le plus la réutilisation du code dans votre application ?**

   Conjointement le **procédural** (`verifierMontant()` et `dans_transaction()` partagés par toutes les opérations) et l’**orienté objet** (`deposer()` et `retirer()` factorisés dans `CompteBancaire` pour toutes les sous-classes), complétés côté client par les composants déclaratifs React.

8. **Pourquoi une application bancaire réelle ne peut-elle pas être développée uniquement à partir de simples fonctions de calcul ?**

   De simples fonctions de calcul ne gèrent ni la persistance durable, ni la concurrence d’accès, ni l’atomicité d’un virement en cas d’incident. Un système bancaire réel requiert des transactions ACID, un verrouillage pessimiste (`SELECT ... FOR UPDATE`), des contraintes d’intégrité et une gestion structurée des erreurs.

## 5. Tests et validation

La vérification repose sur des tests automatisés isolés de la base de développement :

- **Backend (`pytest`) :** `backend/tests/conftest.py` configure une session SQLite en mémoire (tests unitaires) et une base SQLite temporaire avec `TestClient` (surcharge de `get_db` pour les tests API) sur 16 fichiers :
  - **POO et précision (`test_comptes.py`) :** découvert courant (`-5000.00 DA`), plafond épargne (`100000.00 DA`), exactitude décimale (`0.10 + 0.20 == 0.30`) et chargement polymorphe.
  - **Opérations et atomicité (`test_operations.py`, `test_atomicite.py`) :** règles `verifierMontant`, refus sans modification et panne simulée entre débit et crédit annulée par `rollback()`.
  - **Fonctionnel (`test_fonctionnel.py`) :** équivalence `totaliserParType()` / `calculerTotalOperations()`, déterminisme et immutabilité des entrées (`session.dirty` vide).
  - **API, historique, statistiques, PDF et seed (`test_schemas.py`, `test_api_*.py`, `test_historique.py`, `test_statistiques.py`, `test_rapports.py`, `test_seed.py`) :** bornes `Africa/Algiers`, non-double comptage des virements, codes HTTP (`200`, `201`, `400`, `404`, `409`, `422`), métadonnées et pagination PDF, idempotence de la migration `0001` et rollback atomique de `seed_db.py`.
- **Frontend (`frontend/tests/fixes.test.mjs` & `vite build`) :** tests `node --test` vérifiant `calculerSoldeAttendu`, les bornes (`6 derniers mois`, `Cette année`) et la structure des confirmations/vues, suivis du build de production Vite.
- **Résultats des tests :**
  - Backend `pytest` : **234 tests réussis** (0 échec).
  - Frontend `node --test` : **6 tests réussis** (0 échec).
  - Build de production frontend (`vite build`) : **réussi sans erreur**.

## 6. Limites et perspectives

Plusieurs limites volontaires encadrent cette version pédagogique :

- **Absence d’authentification et de rôles :** l’interface fonctionne en mode opérateur unique, sans gestion d’utilisateurs ni jetons d’accès.
- **Absence d’états de cycle de vie des comptes :** tous les comptes sont actifs ; les statuts `ACTIF`, `GELÉ`, `BLOQUÉ` et `CLÔTURÉ` sont reportés en perspective d’évolution.
- **Absence de suppression physique :** aucune route `DELETE` n’est exposée (`HTTP 405 Method Not Allowed`), et les clés étrangères bloquent la suppression directe de clients ou comptes liés à un historique. La clôture logique (`CLÔTURÉ` avec `solde == 0.00`) constitue la piste recommandée.
- **Lien entre lignes de virement :** un virement enregistre deux lignes `Transaction` distinctes sans clé étrangère directe reliant débit et crédit pour afficher la contrepartie sur les relevés PDF.
- **Tests E2E navigateur :** l’automatisation complète en navigateur réel (Playwright) reste à ajouter.

## 7. Conclusion

**BankServices** réalise une application Web bancaire complète articulant PostgreSQL, SQLAlchemy, FastAPI et React autour de règles métier strictes (`Decimal`, verrouillage transactionnel, atomicité des virements et exports PDF). Au-delà de l’aspect fonctionnel, le projet illustre concrètement comment six paradigmes coopèrent dans un même logiciel : l’orienté objet structure les entités et le polymorphisme des comptes, le procédural et l’impératif encadrent les traitements atomiques et contrôles numériques, le fonctionnel sécurise des transformations pures sans mutation, tandis que le déclaratif et l’événementiel assurent l’efficacité des requêtes SQL et la réactivité de l’interface Web.
