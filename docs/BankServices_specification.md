# Conception et réalisation d’une application Web de gestion des services bancaires

**Module :** Génie Logiciel - Paradigmes de programmation

**Modalité :** Travail en groupes de 2 à 3 étudiants

**Durée proposée :** 4 séances de TP + travail personnel

**Nature :** Conception, développement, tests et démonstration

**Dernier délai de remise du travail :** 28/11/2026

## 1. Contexte et problématique

Une banque souhaite développer une application Web permettant de gérer
ses clients, leurs comptes bancaires et les opérations financières
courantes. L’application doit proposer une interface simple et
interactive, permettant aux utilisateurs d’effectuer des opérations
bancaires et de consulter leurs historiques.

Au-delà de la réalisation fonctionnelle, le projet vise à montrer
comment plusieurs **paradigmes de programmation peuvent coexister au
sein d’une même application**. Les étudiants devront identifier les
parties de l’application adaptées à chaque paradigme, implémenter les
fonctionnalités correspondantes et justifier leurs choix techniques.
L’application est un simulateur pédagogique utilisant exclusivement des
données fictives.

## 2. Objectifs pédagogiques

À l’issue de ce TP, l’étudiant devra être capable de :

1.  Comprendre les principes des paradigmes impératif, procédural,
    orienté objet, fonctionnel, déclaratif et événementiel.
2.  Identifier les situations dans lesquelles chaque paradigme est
    pertinent.
3.  Concevoir une application Web structurée en plusieurs modules.
4.  Développer des fonctionnalités en appliquant différents styles de
    programmation.
5.  Manipuler des données et appliquer des règles de gestion.
6.  Gérer les interactions entre l’utilisateur et l’application.
7.  Comparer les avantages et les limites des paradigmes utilisés.
8.  Tester et documenter les fonctionnalités réalisées.

## 3. Description générale de l’application

L’application, intitulée **BankServices**, doit permettre la gestion des
fonctionnalités suivantes :

### Module 1 — Gestion des clients

- Ajouter un client.
- Modifier ses informations.
- Consulter sa fiche.
- Rechercher un client.
- Afficher la liste des clients.

### Module 2 — Gestion des comptes bancaires

- Créer un compte bancaire.
- Associer un compte à un client.
- Consulter le solde.
- Consulter les informations d’un compte.
- Distinguer les comptes courants et les comptes épargne.

### Module 3 — Opérations bancaires

- Effectuer un dépôt.
- Effectuer un retrait.
- Réaliser un virement entre deux comptes.
- Vérifier la disponibilité du solde.
- Enregistrer chaque opération dans un historique.

### Module 4 — Consultation et statistiques

- Consulter les opérations d’un compte.
- Filtrer les opérations par type et par date.
- Calculer le montant total des dépôts et des retraits.
- Afficher des statistiques sous forme de tableaux ou de graphiques.

## 4. Travail demandé : application des paradigmes

### Partie A — Programmation impérative

**Objectif :** Manipuler les variables, les conditions et les structures
répétitives.

**Travail demandé :**

- Implémenter les règles de calcul du solde.
- Vérifier si le montant d’un retrait est valide.
- Utiliser des conditions pour accepter ou refuser une opération.
- Parcourir une collection d’opérations pour calculer des totaux.

**Exemple :** Un compte possède un solde de 50 000 DA. Un client demande
un retrait de 12 000 DA. L’application doit vérifier le montant,
calculer le nouveau solde et afficher le résultat.

### Partie B — Programmation procédurale

**Objectif :** Décomposer un problème en fonctions réutilisables.

**Travail demandé :**

Développer les fonctions suivantes :

- `calculerSolde()`
- `verifierMontant()`
- `effectuerDepot()`
- `effectuerRetrait()`
- `calculerTotalOperations()`

Chaque fonction doit posséder des paramètres clairement définis et
retourner un résultat exploitable.

**Question :** Quels sont les avantages de la décomposition d’un
programme en fonctions ?

### Partie C — Programmation orientée objet (POO)

**Objectif :** Appliquer les concepts de classe, objet, encapsulation,
héritage et polymorphisme.

**Travail demandé :**

Créer au minimum les classes suivantes :

- `Client`
- `CompteBancaire`
- `CompteCourant`
- `CompteEpargne`
- `Transaction`
- `Banque`

Les classes `CompteCourant` et `CompteEpargne` doivent hériter de
`CompteBancaire`.

Les étudiants doivent implémenter une règle de retrait spécifique à
chaque type de compte, afin d’illustrer le polymorphisme.

**Question :** Pourquoi la programmation orientée objet est-elle adaptée
à la modélisation d’un système bancaire ?

### Partie D — Programmation fonctionnelle

**Objectif :** Exploiter les fonctions pures et les opérations de
transformation des collections.

**Travail demandé :**

- Utiliser `filter()` pour sélectionner les opérations d’un type donné.
- Utiliser `map()` pour transformer les opérations en données
  d’affichage.
- Utiliser `reduce()` pour calculer les montants cumulés.
- Créer une fonction pure pour calculer des frais bancaires simulés.
- Éviter la modification directe des données d’entrée dans les fonctions
  de calcul.

**Question :** Quelle différence existe-t-il entre une fonction pure et
une fonction qui modifie directement l’état d’un compte ?

### Partie E — Programmation déclarative

**Objectif :** Décrire le résultat attendu sans détailler toutes les
étapes de l’exécution.

**Travail demandé :**

- Réaliser une interface Web présentant les clients et les comptes.
- Afficher les données sous forme de tableaux.
- Créer un formulaire de dépôt et de retrait.
- Utiliser une approche déclarative pour l’affichage des composants.
- Si une base relationnelle est utilisée, écrire des requêtes SQL pour
  sélectionner et agréger les opérations.

**Question :** En quoi une requête SQL ou un composant d’interface
déclaratif diffère-t-il d’une procédure impérative ?

### Partie F — Programmation événementielle

**Objectif :** Réagir aux actions de l’utilisateur.

**Travail demandé :**

- Gérer le clic sur le bouton « Déposer ».
- Gérer la soumission d’un formulaire.
- Afficher un message après une opération réussie ou refusée.
- Actualiser le solde après une opération.
- Gérer les événements de recherche et de filtrage.

**Question :** Quel est le rôle des événements dans le fonctionnement
d’une application Web interactive ?

## 5. Contraintes fonctionnelles

L’application doit respecter les règles suivantes :

1.  Un client peut posséder plusieurs comptes.
2.  Chaque compte possède un identifiant unique.
3.  Un dépôt doit avoir un montant strictement positif.
4.  Un retrait ne doit pas dépasser le solde disponible, sauf règle de
    découvert explicitement définie.
5.  Un virement doit concerner deux comptes distincts.
6.  Un virement doit être réalisé de manière atomique : le débit et le
    crédit réussissent ensemble ou échouent ensemble.
7.  Chaque opération validée doit être enregistrée dans l’historique.
8.  Les montants doivent être représentés avec une précision décimale
    adaptée aux opérations financières.
9.  L’application doit afficher des messages d’erreur compréhensibles.

## 6. Technologies proposées

Les étudiants peuvent utiliser les technologies suivantes :

| Composant       | Technologies possibles                      |
|:----------------|:--------------------------------------------|
| Interface Web   | HTML, CSS, JavaScript ou React              |
| Backend         | Python/FastAPI, Java/Spring Boot ou Node.js |
| Base de données | SQLite, MySQL ou PostgreSQL                 |
| Tests           | Pytest, JUnit ou Jest                       |
| Versionnement   | Git                                         |

Le choix des technologies doit permettre d’illustrer clairement les
différents paradigmes étudiés.

## 7. Organisation du travail

- **Séance 1 — Analyse et conception**
- **Séance 2 — Développement des règles métier**
- **Séance 3 — Développement de l’application Web**
- **Séance 4 — Intégration et évaluation**

## 8. Livrables attendus

Chaque groupe doit transmettre le lien de son dépôt GitHub contenant
l’ensemble des éléments suivants :

1.  Le code source complet et exécutable.
2.  Un fichier README contenant les instructions d’installation et
    d’exécution.
3.  Le diagramme de classe.
4.  Des données fictives permettant de tester l’application.
5.  Les tests unitaires des principales opérations.
6.  Un rapport de 5 à 8 pages comprenant la présentation de
    l’application, les choix techniques, les captures d’écran et une
    analyse comparative des paradigmes.

Le rapport devra obligatoirement contenir le tableau suivant, complété
par les étudiants :

| Paradigme     | Fonctionnalité réalisée | Fichier / classe / fonction | Justification |
|:--------------|:------------------------|:----------------------------|:--------------|
| Impératif     | À compléter             | À compléter                 | À compléter   |
| Procédural    | À compléter             | À compléter                 | À compléter   |
| Orienté objet | À compléter             | À compléter                 | À compléter   |
| Fonctionnel   | À compléter             | À compléter                 | À compléter   |
| Déclaratif    | À compléter             | À compléter                 | À compléter   |
| Événementiel  | À compléter             | À compléter                 | À compléter   |

## 9. Barème d’évaluation

| Critère                            |       Note |
|:-----------------------------------|-----------:|
| Analyse et conception              |      3 pts |
| Fonctionnalités bancaires          |      4 pts |
| Application des paradigmes         |      6 pts |
| Interface Web et intégration       |      2 pts |
| Tests et gestion des erreurs       |      2 pts |
| Rapport et justification des choix |      2 pts |
| Démonstration                      |       1 pt |
| **Total**                          | **20 pts** |

## 10. Questions de synthèse

À la fin du TP, chaque groupe devra répondre aux questions suivantes :

1.  Quels paradigmes avez-vous utilisés dans votre application ?
2.  Est-il possible d’utiliser plusieurs paradigmes dans un même langage
    de programmation ?
3.  Quelle partie de votre application se prête le mieux à la
    programmation orientée objet ? Pourquoi ?
4.  Quelle est la différence entre programmation procédurale et
    programmation fonctionnelle ?
5.  Pourquoi la programmation événementielle est-elle importante pour
    les applications Web ?
6.  Quels sont les avantages d’une interface déclarative ?
7.  Quel paradigme facilite le plus la réutilisation du code dans votre
    application ?
8.  Pourquoi une application bancaire réelle ne peut-elle pas être
    développée uniquement à partir de simples fonctions de calcul ?

**Résultat attendu :** Une application Web fonctionnelle de simulation
bancaire, accompagnée d’une analyse montrant comment les différents
paradigmes de programmation sont utilisés, combinés et adaptés aux
besoins d’un système logiciel réel.
