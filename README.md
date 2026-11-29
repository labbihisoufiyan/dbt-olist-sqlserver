# dbt Olist : pipeline ELT sur SQL Server

Projet d'apprentissage de **dbt (Data Build Tool)**, réalisé de bout en bout sur le dataset e-commerce brésilien **Olist** : chargement des données brutes dans SQL Server, transformation en couches avec dbt, tests de qualité et documentation.

## 1. Objectif

Comprendre le rôle de dbt dans un pipeline de données (la partie **T** de ELT) en construisant un projet complet : de fichiers CSV bruts jusqu'à un modèle en étoile prêt pour l'analyse.

## 2. Outils utilisés

- **SQL Server** et SSMS (base de données)
- **Python** avec pandas, SQLAlchemy et pyodbc (chargement)
- **dbt-core** et **dbt-sqlserver** (transformations)
- **Git et GitHub** (versionnement)

## 3. Les données

Le dataset _Brazilian E-Commerce Public Dataset by Olist_ (Kaggle) contient 9 fichiers CSV sur environ 100 000 commandes : clients, commandes, articles, paiements, avis, produits, vendeurs, géolocalisation et traduction des catégories.

## 4. Architecture

```
9 CSV Olist ──► load_olist.py ──► SQL Server : schéma raw
                                        │
                                  dbt : staging (vues stg_*)
                                        │
                                  dbt : marts (tables dim_* et fct_*)
                                        │
                                  tests de qualité et documentation
```

## 5. Étapes du projet

### Étape 1 : préparer l'environnement

Environnement virtuel Python, installation de dbt-sqlserver, du driver ODBC 18 pour SQL Server et configuration du protocole TCP/IP de SQL Server pour que dbt puisse s'y connecter.

### Étape 2 : extraire et charger les données brutes (`load_olist.py`)

Le script `load_olist.py` réalise le **E** (extraction) et le **L** (chargement) du pipeline. Il lit les 9 fichiers CSV avec pandas, crée la base `olist` et le schéma `raw`, puis copie chaque fichier tel quel dans une table `raw.<nom>`. À la fin, il affiche le nombre de lignes chargées par table pour contrôler le résultat. Les données brutes ne sont pas modifiées à cette étape, et le script peut être relancé sans créer de doublons.

### Étape 3 : initialiser et configurer dbt

Création du projet avec `dbt init`, configuration de la connexion dans `profiles.yml` (authentification Windows), puis vérification avec `dbt debug`.

### Étape 4 : déclarer les sources

Le fichier `models/staging/sources.yml` déclare les 9 tables du schéma `raw` comme sources dbt, avec des premiers tests de qualité (unicité, absence de valeurs nulles, relation commandes-clients).

### Étape 5 : la couche staging (vues)

Un modèle `stg_*` par table source : renommage des colonnes, conversion des types (`datetime2` pour les dates, `decimal` pour les montants) et nettoyage léger, sans jointure. Les modèles sont écrits avec des CTEs et matérialisés en **vues**, donc les données brutes restent intactes.

Modèles : `stg_customers`, `stg_orders`, `stg_order_items`, `stg_order_payments`, `stg_order_reviews`, `stg_products`, `stg_sellers`, `stg_category_translation`. La source `geolocation` est déclarée mais pas encore transformée (elle contient des doublons par code postal, à traiter dans une étape ultérieure).

### Étape 6 : la couche marts (tables)

Construction d'un **modèle en étoile** avec la fonction `ref()` de dbt, qui construit le graphe de dépendances :

| Modèle            | Une ligne par... | Contenu                                            |
| ----------------- | ---------------- | -------------------------------------------------- |
| `dim_customers`   | client           | ville, état                                        |
| `dim_products`    | produit          | catégorie traduite en anglais, dimensions          |
| `dim_sellers`     | vendeur          | ville, état                                        |
| `fct_orders`      | commande         | montants, délai de livraison, retard, note moyenne |
| `fct_order_items` | article commandé | produit, vendeur, prix, frais de port              |

Point clé de `fct_orders` : les articles, paiements et avis sont d'abord **agrégés à une ligne par commande**, puis joints. Cela évite de dupliquer les commandes et de gonfler les montants.

### Étape 7 : tester la qualité des données

19 tests dbt (`unique`, `not_null`, `relationships`) sur les sources et sur les modèles. Le test d'unicité sur `fct_orders` confirme l'absence de duplication de lignes, et les tests `relationships` vérifient l'intégrité entre faits et dimensions. La commande `dbt build` exécute modèles et tests dans l'ordre des dépendances : **32 éléments, tous réussis**.

### Étape 8 : documenter

`dbt docs generate` et `dbt docs serve` produisent un site de documentation avec le **graphe de lineage** (de `raw` aux tables finales).

## 6. Difficultés rencontrées et solutions

- **Connexion refusée par SQL Server** : le protocole TCP/IP était désactivé. Solution : l'activer dans SQL Server Configuration Manager et redémarrer le service.
- **Échec d'ouverture de session** : l'option d'authentification Windows de l'adaptateur s'appelle `windows_login` (et non `windows_auth`).
- **Types de dates** : `timestamp` n'est pas un type de date dans SQL Server, on utilise `datetime2`.
- **Tests disparus** : une clé `columns:` en double dans un fichier YAML a fait ignorer des tests. Un seul `columns:` par modèle.
- **Port 8080 occupé** pour la documentation : utilisation d'un autre port.

## 7. Structure du dépôt

```
dbt_olist/
├── load_olist.py                 # extraction et chargement des CSV
├── requirements.txt
└── transformationsdbOlise/       # projet dbt
    ├── dbt_project.yml
    ├── profiles.yml.example
    └── models/
        ├── staging/              # sources.yml et stg_*.sql
        └── marts/                # dim_*, fct_* et schema.yml
```

## 8. Reproduire le projet

1. Télécharger le dataset Olist sur Kaggle et placer les 9 CSV dans `data/olist/` (dossier non versionné).
2. Installer les dépendances : `pip install -r requirements.txt` (driver ODBC 18 pour SQL Server requis).
3. Adapter `SERVER` dans `load_olist.py`, puis lancer `python load_olist.py`.
4. Copier `transformationsdbOlise/profiles.yml.example` en `profiles.yml` et l'adapter.
5. Depuis `transformationsdbOlise/` : `dbt build`.
6. Documentation : `dbt docs generate` puis `dbt docs serve --port 8081`.

## 9. Pistes d'évolution

Tests personnalisés, macros Jinja, modèles incrémentaux, snapshots, package `dbt_utils` et traitement de la table de géolocalisation.
