# BookWorld — Pipeline de données ETL et API REST

## 1. Présentation du projet

BookWorld est une entreprise fictive spécialisée dans la vente de livres en ligne, souhaitant mieux piloter son activité commerciale à l'international.

L'objectif de ce projet est de construire un pipeline ETL (Extract, Transform, Load) permettant de :

- Collecter les données provenant de différentes sources.
- Nettoyer, enrichir et agréger les données de ventes par pays.
- Stocker les résultats dans une base de données SQLite.
- Prendre en compte les exigences du RGPD.
- Exposer les données agrégées à travers une API REST avec authentification par token.

Ce projet est réalisé dans le cadre de la certification RNCP 37827 avec DataBird.

## 2. Sources de données

Le pipeline BookWorld exploite quatre sources de données complémentaires :

| Source | Type | Utilisation |
|---|---|---|
| `sales_raw.csv` | Fichier CSV | Données brutes des ventes : commandes, livres, pays, quantités et remises. |
| `bookworld_reference.db` | Base SQLite | Référentiel métier permettant notamment d'associer les codes pays à leurs noms. |
| [Books to Scrape](https://books.toscrape.com/) | Site web | Extraction des titres et des prix des livres en livres sterling (GBP). |
| [Frankfurter](https://api.frankfurter.dev/) | API publique | Récupération du dernier taux de change GBP/EUR disponible. |

Conformément à l'énoncé, le web scraping est limité à la première page du catalogue.

Les données issues de ces différentes sources sont ensuite nettoyées, enrichies et agrégées afin de produire les indicateurs de ventes par pays.

## 3. Structure du projet

| Fichier | Description |
|---|---|
| `pipeline.py` | Script principal assurant l'extraction, la transformation et le chargement des données. |
| `queries.sql` | Requêtes SQL utilisées pour l'extraction des données de référence. |
| `schema_final.sql` | Instructions SQL de création des tables et des contraintes de la base finale. |
| `api.py` | API REST permettant de consulter les ventes agrégées par pays. |
| `requirements.txt` | Liste des dépendances Python et de leurs versions. |
| `README.md` | Documentation et instructions d'utilisation du projet. |
| `.gitignore` | Liste des fichiers et dossiers exclus du versionnement Git. |
| `modele_bookworld.drawio.png` | Schéma relationnel de la base de données finale. |
| `data/bookworld_reference.db` | Base SQLite contenant les référentiels métier. |
| `data/bookworld_final.db` | Base SQLite finale alimentée par le pipeline. |

Le fichier source `data/sales_raw.csv` est conservé localement et n'est pas publié sur GitHub en raison de la présence de données personnelles. Il doit être placé dans le dossier `data/` avant l'exécution du pipeline.

## 4. Prérequis et installation

### 4.1. Prérequis

- Python 3.12
- Conda pour la gestion de l'environnement Python
- Git pour le versionnement du projet
- Une connexion Internet pour le web scraping et l'accès à l'API Frankfurter

### 4.2. Création de l'environnement Python

Depuis un terminal ouvert à la racine du projet, créer un environnement Conda dédié :

```bash
conda create -n bookworld python=3.12
```

Activer l'environnement :

```bash
conda activate bookworld
```

### 4.3. Installation des dépendances

Installer les bibliothèques nécessaires à partir du fichier `requirements.txt` :

```bash
pip install -r requirements.txt
```

Les principales bibliothèques utilisées sont :

- `pandas` : manipulation et transformation des données.
- `requests` : requêtes HTTP.
- `beautifulsoup4` : extraction des données HTML.
- `fastapi` : développement de l'API REST.
- `uvicorn` : lancement du serveur de l'API.

SQLite est accessible directement depuis Python grâce au module standard `sqlite3`.

## 5. Exécution du pipeline ETL

### 5.1. Préparation des données

Avant de lancer le pipeline, vérifier que les deux fichiers sources suivants sont présents dans le dossier `data/` :

- `sales_raw.csv`
- `bookworld_reference.db`

Le fichier `sales_raw.csv`, fourni dans le cadre du projet DataBird, doit être ajouté manuellement, car il contient des données personnelles et n'est pas publié sur GitHub.

### 5.2. Lancement du pipeline

Depuis la racine du projet, avec l'environnement Python activé, exécuter la commande suivante :

```bash
python pipeline.py
```

Le pipeline réalise automatiquement les opérations suivantes :

1. Extraction des données de ventes et suppression immédiate des données personnelles.
2. Extraction des données provenant des trois autres sources.
3. Nettoyage et validation des données.
4. Enrichissement des ventes.
5. Calcul des chiffres d'affaires en GBP et en EUR.
6. Agrégation des ventes par pays et arrondi des montants financiers à deux décimales.
7. Chargement des résultats dans la base SQLite finale.

### 5.3. Résultat

Le pipeline crée ou actualise la base `data/bookworld_final.db`, composée de trois tables :

- `countries`
- `exchange_rates`
- `sales_by_country`

Les résultats agrégés par pays sont également affichés dans le terminal à la fin de l'exécution.

## 6. Lancement et utilisation de l'API REST

### 6.1. Lancement du serveur

Vérifier que la base `data/bookworld_final.db` est présente.

Depuis la racine du projet, avec l'environnement Python activé, exécuter :

```bash
uvicorn api:app --reload
```

L'API est accessible à l'adresse suivante :

http://127.0.0.1:8000

### 6.2. Documentation interactive

FastAPI génère automatiquement une documentation interactive Swagger, accessible à l'adresse suivante :

http://127.0.0.1:8000/docs

Cette interface permet de consulter et de tester les endpoints de l'API.

### 6.3. Endpoints disponibles

| Méthode | Endpoint | Description | Authentification |
|---|---|---|---|
| GET | `/health` | Vérifie que l'API est opérationnelle. | Non |
| GET | `/sales-by-country` | Retourne les indicateurs de ventes agrégés par pays au format JSON. | Token obligatoire |

### 6.4. Arrêt du serveur

Pour arrêter le serveur, utiliser le raccourci `Ctrl + C` dans le terminal.

## 7. Authentification par token

L'accès à l'endpoint `/sales-by-country` est protégé par une authentification simple par token.

Le token doit être transmis dans l'en-tête HTTP `X-API-Token`.

### 7.1. Token de démonstration

Le token utilisé dans le cadre de ce projet est :

`BookWorld-Demo-RNCP`

### 7.2. Utilisation depuis Swagger

1. Accéder à http://127.0.0.1:8000/docs.
2. Sélectionner l'endpoint `GET /sales-by-country`.
3. Cliquer sur `Try it out`.
4. Renseigner le token dans le champ `x-api-token`.
5. Cliquer sur `Execute`.

### 7.3. Codes de réponse HTTP

| Code | Signification |
|---|---|
| 200 | Token valide : accès autorisé aux données. |
| 401 | Token absent ou invalide : accès refusé. |

L'endpoint `/health` reste accessible sans authentification.

### 7.4. Sécurité

Le token est défini directement dans le fichier `api.py` pour les besoins de cette démonstration pédagogique locale.

La comparaison du token reçu avec le token attendu est réalisée à l'aide de la fonction `secrets.compare_digest()`, afin de limiter les risques d'attaques temporelles.

Dans un environnement de production, le token devrait être conservé en dehors du code source, par exemple dans une variable d'environnement, et les communications devraient être sécurisées par HTTPS.

## 8. Authentification par clé SSH

L'authentification par clé SSH permet de communiquer avec le dépôt GitHub de manière sécurisée.

### 8.1. Génération de la clé SSH

Si aucune clé SSH adaptée n'est déjà disponible, générer une paire de clés avec la commande suivante :

```bash
ssh-keygen -t ed25519 -C "adresse_email_github"
```

Cette commande génère deux clés :

- Une clé privée, qui doit rester confidentielle.
- Une clé publique, qui doit être ajoutée au compte GitHub.

### 8.2. Configuration sur GitHub

Dans les paramètres du compte GitHub, accéder à la rubrique `SSH and GPG keys`, puis ajouter la clé publique.

### 8.3. Vérification de la connexion

Tester l'authentification SSH avec la commande suivante :

```bash
ssh -T git@github.com
```

Une fois la connexion configurée, il est possible de communiquer avec le dépôt distant en utilisant son adresse SSH.

La clé privée ne doit jamais être partagée ni publiée sur GitHub.

## 9. Protection des données personnelles et RGPD

Le fichier CSV source contient des données personnelles, notamment les noms et prénoms des clients.

Afin de respecter le principe de minimisation des données, les mesures suivantes ont été mises en place :

- Suppression des colonnes `customer_first_name` et `customer_last_name` immédiatement après l'extraction des données de ventes, avant leur nettoyage et leur transformation.
- Stockage des résultats de ventes sous forme agrégée par pays dans la base finale.
- Absence de noms et prénoms dans les données exposées par l'API.
- Exclusion du fichier CSV brut et des notebooks Jupyter du versionnement Git à l'aide du fichier `.gitignore`.

Ces mesures permettent de limiter le traitement et la diffusion des données personnelles aux besoins du projet.

## 10. Limites et pistes d'amélioration

### 10.1. Limites

- Les prix des livres correspondent aux prix affichés dans le catalogue au moment de l'extraction et non aux prix historiques des ventes.
- La conversion en euros repose sur le dernier taux de change disponible et non sur le taux applicable à la date de chaque commande.
- Les chiffres d'affaires calculés constituent donc des estimations.
- Le fonctionnement du pipeline dépend de la disponibilité du site Books to Scrape et de l'API Frankfurter.
- L'authentification de l'API repose sur un token fixe destiné à une démonstration locale.

### 10.2. Pistes d'amélioration

- Utiliser des prix et des taux de change historiques pour améliorer la précision des chiffres d'affaires.
- Conserver un historique des taux de change dans la base SQLite afin d'améliorer la traçabilité des conversions monétaires.
- Automatiser l'exécution périodique du pipeline.
- Mettre en place une gestion sécurisée du token API pour une utilisation en production.