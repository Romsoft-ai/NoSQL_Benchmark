# I- BDDs orientées documents

## 1. Introduction
Dans cette section, nous allons étudier et comparer trois bases de données NoSQL orientées documents : **MongoDB**, **ArangoDB** et **RavenDB**. L'objectif est d'analyser leurs performances à travers différents scénarios de benchmark.

## 2. Présentation des bases de données

### 2.1 MongoDB
MongoDB est une base de données NoSQL orientée documents, utilisant le format BSON (similaire à JSON) pour le stockage des données. Elle est largement utilisée pour sa flexibilité, sa scalabilité et sa facilité d'intégration.

### 2.2 ArangoDB
ArangoDB est une base de données multi-modèle, supportant les modèles document, graphe et clé-valeur. Elle permet de manipuler des documents JSON et offre des fonctionnalités avancées pour les requêtes complexes.

### 2.3 RavenDB
RavenDB est une base de données NoSQL orientée documents, conçue pour la performance, la simplicité d'utilisation et la sécurité. Elle propose des fonctionnalités de réplication, de sauvegarde et d'indexation automatique.

## 3. Méthodologie
- Installation et configuration de chaque SGBD (via Docker)
- Importation des jeux de données (Amazon Reviews, Google Books)
- Réalisation des opérations CRUD et export
- Mesure des performances (temps, RAM, CPU)
- Analyse comparative des résultats

## 4. Étapes détaillées

### 4.1 Installation et activation des bases de données
- Les conteneurs Docker pour MongoDB, ArangoDB et RavenDB ont été orchestrés via **Docker Compose** pour faciliter le déploiement et la gestion.
- Les services sont configurés sur les ports suivants :
    - MongoDB : 27018 (8080 interne)
    - ArangoDB : 8529
    - RavenDB : 8081 (8080 interne)
- Les images officielles ont été utilisées avec des volumes persistants pour conserver les données.
- Un **réseau Docker personnalisé** (`nosql-benchmark`) a été créé pour permettre la communication inter-services.
- Health checks configurés pour chaque service pour garantir la disponibilité.
- Fichier de configuration : `docker-compose.yml` à la racine du projet
- Script de gestion : `manage.sh` pour démarrer/arrêter/redémarrer les services facilement

### 4.2 Tests de connexion
- Des scripts Python ont été créés pour tester la connexion à chaque base de données :
    - `test_mongodb.py` (connexion réussie, version serveur : 6.0.23)
    - `test_arangodb.py` (connexion réussie, collections système listées)
    - `test_ravendb.py` (connexion réussie)
- Les modules nécessaires (`pymongo`, `python-arango`, `requests`) ont été installés dans l'environnement Conda `nosql_benchmark`.

Les trois bases de données sont prêtes pour l'importation des jeux de données et la suite du benchmark.

### 4.3 Importation des jeux de données (Google Books)
- **Conversion du dataset** : Le fichier CSV `books.csv` a été converti en JSON via le script `convert_books_csv_to_json.py` pour faciliter l'intégration dans les bases NoSQL. Le fichier `books.json` contient 6810 livres.
- **Importation dans MongoDB** : Import réussi de 6810 livres dans la base `google_books`, collection `books`.
- **Importation dans ArangoDB** : Import réussi de 6810 livres dans la base `google_books`, collection `books`. La base a été créée automatiquement lors de l'import.
- **Importation dans RavenDB** : 
  - **Problème initial** : Le container RavenDB avait un conflit de port (le serveur écoutait sur 8081 interne, mais le mapping Docker était configuré sur 8080→8081).
  - **Solution appliquée** : Recréation du container avec le bon mapping (8080 interne → 8081 externe) et configuration `RAVEN_Setup_Mode=None`.
  - **Approche d'import** : Utilisation de l'API REST avec une approche batch (500 documents par batch) via le script `import_ravendb_batch.py`.
  - **Statut** : Import en cours via batch commands, fonctionnement confirmé ✅

### 4.4 Configuration finalisée des bases de données

#### MongoDB
- **Port** : 27018
- **Version** : 6.0.23
- **Status** : ✅ Données importées (6810 documents)
- **Accès** : `mongodb://localhost:27018/`

#### ArangoDB
- **Port** : 8529
- **Status** : ✅ Données importées (6810 documents)
- **Accès** : Interface Web `http://localhost:8529/`

#### RavenDB
- **Port** : 8081
- **Version** : 7.1.5
- **Status** : ✅ Import en cours (batch API fonctionnelle)
- **Accès** : `http://localhost:8081/`

---

## 5. Benchmark comparatif : MongoDB vs ArangoDB

### 5.1 Objectif
Comparer les performances de **MongoDB** et **ArangoDB** sur les mêmes jeux de données (Google Books, 6810 documents) en mesurant les KPI suivants :
- **Temps d'exécution** de chaque opération
- **Consommation RAM** pendant l'opération
- **Consommation CPU** pendant l'opération

### 5.2 Opérations testées

| # | Opération | Description |
|---|-----------|-------------|
| 1 | **Import** | Importation de 6810 documents JSON |
| 2 | **Create** | Insertion d'un nouveau document |
| 3 | **Read** | Lecture d'un document par critère |
| 4 | **Update** | Modification d'un document existant |
| 5 | **Delete** | Suppression d'un document |
| 6 | **Export** | Exportation de tous les documents |

### 5.3 Environnement de test
- **OS** : Linux (Ubuntu)
- **Python** : 3.11 (environnement Conda `nosql_benchmark`)
- **Docker** : Conteneurs orchestrés via `docker-compose.yml`
- **Dataset** : Google Books (`books.json`, 6810 documents)
- **Méthode de mesure** : Module `time`, `psutil` (RAM/CPU)

### 5.4 Résultats

#### 5.4.1 Import (6810 documents)

| KPI | MongoDB | ArangoDB | Gagnant |
|-----|---------|----------|---------|
| Temps d'exécution | 334.39 ms | 181.01 ms | ArangoDB ✅ |
| RAM consommée | 4.52 MB | 2.67 MB | ArangoDB ✅ |
| CPU consommé | 36.8% | 41.8% | MongoDB ✅ |

#### 5.4.2 Create (insertion d'un document)

| KPI | MongoDB | ArangoDB | Gagnant |
|-----|---------|----------|---------|
| Temps d'exécution | 20.76 ms | 8.51 ms | ArangoDB ✅ |
| RAM consommée | 0.0 KB | 0.0 KB | Égalité |
| CPU consommé | 70.1% | 64.6% | ArangoDB ✅ |

#### 5.4.3 Read (lecture d'un document)

| KPI | MongoDB | ArangoDB | Gagnant |
|-----|---------|----------|---------|
| Temps d'exécution | 14.68 ms | 4.50 ms | ArangoDB ✅ |
| RAM consommée | 0.0 KB | 0.0 KB | Égalité |
| CPU consommé | 94.3% | 95.3% | MongoDB ✅ |

#### 5.4.4 Update (modification d'un document)

| KPI | MongoDB | ArangoDB | Gagnant |
|-----|---------|----------|---------|
| Temps d'exécution | 41.06 ms | 7.28 ms | ArangoDB ✅ |
| RAM consommée | 48.8 KB | 0.0 KB | ArangoDB ✅ |
| CPU consommé | 77.8% | 62.1% | ArangoDB ✅ |

#### 5.4.5 Delete (suppression d'un document)

| KPI | MongoDB | ArangoDB | Gagnant |
|-----|---------|----------|---------|
| Temps d'exécution | 24.09 ms | 20.52 ms | ArangoDB ✅ |
| RAM consommée | 21.6 KB | 12.0 KB | ArangoDB ✅ |
| CPU consommé | 66.8% | 53.4% | ArangoDB ✅ |

#### 5.4.6 Export (exportation de tous les documents)

| KPI | MongoDB | ArangoDB | Gagnant |
|-----|---------|----------|---------|
| Temps d'exécution | 223.90 ms | 203.06 ms | ArangoDB ✅ |
| RAM consommée | 1.19 MB | 0.0 KB | ArangoDB ✅ |
| CPU consommé | 85.2% | 75.9% | ArangoDB ✅ |

### 5.5 Tableau récapitulatif

| Opération | MongoDB (temps) | ArangoDB (temps) | MongoDB (RAM) | ArangoDB (RAM) | MongoDB (CPU) | ArangoDB (CPU) |
|-----------|----------------|-----------------|---------------|----------------|---------------|----------------|
| Import | 334.39 ms | 181.01 ms | 4.52 MB | 2.67 MB | 36.8% | 41.8% |
| Create | 20.76 ms | 8.51 ms | 0.0 KB | 0.0 KB | 70.1% | 64.6% |
| Read | 14.68 ms | 4.50 ms | 0.0 KB | 0.0 KB | 94.3% | 95.3% |
| Update | 41.06 ms | 7.28 ms | 48.8 KB | 0.0 KB | 77.8% | 62.1% |
| Delete | 24.09 ms | 20.52 ms | 21.6 KB | 12.0 KB | 66.8% | 53.4% |
| Export | 223.90 ms | 203.06 ms | 1.19 MB | 0.0 KB | 85.2% | 75.9% |

### 5.6 Analyse et conclusion

Les résultats du benchmark (moyenne de 5 exécutions par opération) montrent qu'**ArangoDB surpasse MongoDB sur l'ensemble des opérations CRUD et d'import/export** dans le cadre de notre jeu de données Google Books (6810 documents).

#### Points clés :

1. **Import** : ArangoDB est **~1.85× plus rapide** (181 ms vs 334 ms) grâce à sa méthode `import_bulk` optimisée. MongoDB consomme plus de RAM (+1.85 MB) mais moins de CPU.

2. **Create** : ArangoDB est **~2.4× plus rapide** (8.5 ms vs 20.8 ms) pour l'insertion d'un document unitaire, avec une consommation CPU légèrement inférieure.

3. **Read** : ArangoDB est **~3.3× plus rapide** (4.5 ms vs 14.7 ms) pour la lecture d'un document par critère (titre). Le langage AQL se montre très performant pour les requêtes simples.

4. **Update** : ArangoDB est **~5.6× plus rapide** (7.3 ms vs 41.1 ms) pour la modification d'un document. C'est l'écart le plus significatif observé, avec également une meilleure consommation RAM et CPU.

5. **Delete** : ArangoDB est **~1.2× plus rapide** (20.5 ms vs 24.1 ms). L'écart est plus réduit sur cette opération.

6. **Export** : ArangoDB est **~1.1× plus rapide** (203 ms vs 224 ms) avec une consommation RAM quasi nulle côté client, tandis que MongoDB consomme ~1.19 MB.

#### Conclusion

Sur un dataset de taille modeste (6810 documents), **ArangoDB démontre des performances supérieures à MongoDB** sur toutes les opérations testées. Son moteur multi-modèle et son langage AQL offrent une exécution rapide et efficiente. MongoDB reste cependant une solution très populaire, avec un écosystème riche et une communauté plus large, ce qui peut être un critère de choix dans un contexte de production.

> **Note** : Ces résultats sont obtenus dans un environnement Docker local avec un dataset relativement petit. Les performances pourraient varier significativement avec des volumes de données plus importants ou en environnement distribué.

---

## 6. Benchmark comparatif : MongoDB vs RavenDB

### 6.1 Objectif
Comparer les performances de **MongoDB** et **RavenDB** sur les mêmes jeux de données (Google Books, 6810 documents) en mesurant les mêmes KPI que la section précédente :
- **Temps d'exécution** de chaque opération
- **Consommation RAM** pendant l'opération
- **Consommation CPU** pendant l'opération

### 6.2 Opérations testées

| # | Opération | Description |
|---|-----------|-------------|
| 1 | **Import** | Importation de 6810 documents JSON (bulk_docs API pour RavenDB) |
| 2 | **Create** | Insertion d'un nouveau document (PUT API) |
| 3 | **Read** | Lecture d'un document par critère via RQL |
| 4 | **Update** | Modification d'un document (PATCH API) |
| 5 | **Delete** | Suppression d'un document (DELETE API) |
| 6 | **Export** | Exportation de tous les documents (requêtes paginées) |

### 6.3 Environnement de test
- **OS** : Linux (Ubuntu)
- **Python** : 3.11 (environnement Conda `nosql_benchmark`)
- **Docker** : Conteneurs orchestrés via `docker-compose.yml`
- **Dataset** : Google Books (`books.json`, 6810 documents)
- **Méthode de mesure** : Module `time`, `psutil` (RAM/CPU)
- **RavenDB** : Version 7.1.5, accès via API REST HTTP (port 8081)
- **MongoDB** : Version 6.0.23, accès via `pymongo` (port 27018)

### 6.4 Résultats

#### 6.4.1 Import (6810 documents)

| KPI | MongoDB | RavenDB | Gagnant |
|-----|---------|---------|---------|
| Temps d'exécution | 584.90 ms | 1.730 s | MongoDB ✅ |
| RAM consommée | 4.33 MB | 0.0 KB | RavenDB ✅ |
| CPU consommé | 31.9% | 9.4% | RavenDB ✅ |

#### 6.4.2 Create (insertion d'un document)

| KPI | MongoDB | RavenDB | Gagnant |
|-----|---------|---------|---------|
| Temps d'exécution | 21.78 ms | 94.03 ms | MongoDB ✅ |
| RAM consommée | 0.0 KB | 0.0 KB | Égalité |
| CPU consommé | 73.1% | 14.8% | RavenDB ✅ |

#### 6.4.3 Read (lecture d'un document)

| KPI | MongoDB | RavenDB | Gagnant |
|-----|---------|---------|---------|
| Temps d'exécution | 18.78 ms | 2.71 ms | RavenDB ✅ |
| RAM consommée | 7.2 KB | 0.0 KB | RavenDB ✅ |
| CPU consommé | 90.6% | 69.0% | RavenDB ✅ |

#### 6.4.4 Update (modification d'un document)

| KPI | MongoDB | RavenDB | Gagnant |
|-----|---------|---------|---------|
| Temps d'exécution | 14.91 ms | 6.96 ms | RavenDB ✅ |
| RAM consommée | 64.8 KB | 0.0 KB | RavenDB ✅ |
| CPU consommé | 91.8% | 68.2% | RavenDB ✅ |

#### 6.4.5 Delete (suppression d'un document)

| KPI | MongoDB | RavenDB | Gagnant |
|-----|---------|---------|---------|
| Temps d'exécution | 22.28 ms | 106.57 ms | MongoDB ✅ |
| RAM consommée | 0.0 KB | 8.0 KB | MongoDB ✅ |
| CPU consommé | 61.5% | 7.3% | RavenDB ✅ |

#### 6.4.6 Export (exportation de tous les documents)

| KPI | MongoDB | RavenDB | Gagnant |
|-----|---------|---------|---------|
| Temps d'exécution | 297.77 ms | 299.50 ms | MongoDB ✅ |
| RAM consommée | 1.82 MB | 0.0 KB | RavenDB ✅ |
| CPU consommé | 68.3% | 69.0% | MongoDB ✅ |

### 6.5 Tableau récapitulatif

| Opération | MongoDB (temps) | RavenDB (temps) | MongoDB (RAM) | RavenDB (RAM) | MongoDB (CPU) | RavenDB (CPU) |
|-----------|----------------|-----------------|---------------|----------------|---------------|----------------|
| Import | 584.90 ms | 1.730 s | 4.33 MB | 0.0 KB | 31.9% | 9.4% |
| Create | 21.78 ms | 94.03 ms | 0.0 KB | 0.0 KB | 73.1% | 14.8% |
| Read | 18.78 ms | 2.71 ms | 7.2 KB | 0.0 KB | 90.6% | 69.0% |
| Update | 14.91 ms | 6.96 ms | 64.8 KB | 0.0 KB | 91.8% | 68.2% |
| Delete | 22.28 ms | 106.57 ms | 0.0 KB | 8.0 KB | 61.5% | 7.3% |
| Export | 297.77 ms | 299.50 ms | 1.82 MB | 0.0 KB | 68.3% | 69.0% |

### 6.6 Analyse et conclusion

Les résultats du benchmark (moyenne de 5 exécutions par opération) révèlent un profil de performances **contrasté** entre MongoDB et RavenDB.

#### Points clés :

1. **Import** : MongoDB est **~3× plus rapide** (585 ms vs 1.73 s). L'import RavenDB passe par des requêtes HTTP batch (500 docs/batch), ce qui introduit une latence réseau significative par rapport au driver natif pymongo. En revanche, RavenDB consomme beaucoup moins de RAM et de CPU côté client.

2. **Create** : MongoDB est **~4.3× plus rapide** (21.8 ms vs 94 ms) pour l'insertion unitaire. Le surcoût HTTP de RavenDB (PUT + DELETE de nettoyage) est notable par rapport au protocole binaire de MongoDB.

3. **Read** : RavenDB est **~6.9× plus rapide** (2.7 ms vs 18.8 ms) pour la lecture par critère. Le moteur d'indexation automatique de RavenDB et son cache de requêtes RQL lui confèrent un avantage très net sur les opérations de lecture.

4. **Update** : RavenDB est **~2.1× plus rapide** (7.0 ms vs 14.9 ms) grâce à son API PATCH avec scripting JavaScript, qui permet des modifications atomiques efficaces.

5. **Delete** : MongoDB est **~4.8× plus rapide** (22.3 ms vs 106.6 ms). La suppression via l'API REST de RavenDB (vérification d'existence + PUT éventuel + DELETE) est pénalisée par les allers-retours HTTP.

6. **Export** : Les deux bases sont **quasi équivalentes** (298 ms vs 300 ms). L'export paginé de RavenDB via RQL est aussi efficace que la lecture cursor de MongoDB, avec l'avantage d'une consommation RAM quasi nulle côté client.

#### Profil des deux bases :

| Critère | MongoDB | RavenDB |
|---------|---------|---------|
| **Écriture (Import/Create/Delete)** | ✅ Plus rapide | Pénalisé par HTTP |
| **Lecture (Read)** | Plus lent | ✅ Indexation auto, très rapide |
| **Modification (Update)** | Plus lent | ✅ PATCH JS efficace |
| **Consommation RAM** | Plus élevée | ✅ Très faible côté client |
| **Consommation CPU** | Plus élevée | ✅ Plus faible |

#### Conclusion

**MongoDB excelle en écriture** (import, create, delete) grâce à son protocole binaire natif et son driver Python optimisé. **RavenDB excelle en lecture et modification** grâce à son indexation automatique et son API PATCH avec scripting. RavenDB consomme également beaucoup moins de ressources (RAM/CPU) côté client car le traitement est délégué au serveur via HTTP.

> **Note** : L'écart de performance en écriture est en partie dû à la nature de l'accès (API REST HTTP pour RavenDB vs driver binaire natif pour MongoDB). Un driver natif Python pour RavenDB pourrait réduire cet écart.

---

## 7. Synthèse comparative : MongoDB vs ArangoDB vs RavenDB

### 7.1 Objectif

Cette section rassemble les résultats des sections 5 et 6 afin de proposer une **vue d'ensemble comparative** des trois bases de données orientées documents testées sur le dataset Google Books (6810 documents).

### 7.2 Tableau comparatif des temps d'exécution

| Opération | MongoDB | ArangoDB | RavenDB | 🏆 Gagnant |
|-----------|---------|----------|---------|-----------|
| **Import** (6810 docs) | 334.39 ms | **181.01 ms** | 1.730 s | ArangoDB |
| **Create** (1 doc) | 20.76 ms | **8.51 ms** | 94.03 ms | ArangoDB |
| **Read** (par titre) | 14.68 ms | 4.50 ms | **2.71 ms** | RavenDB |
| **Update** (1 doc) | 41.06 ms | 7.28 ms | **6.96 ms** | RavenDB |
| **Delete** (1 doc) | 24.09 ms | **20.52 ms** | 106.57 ms | ArangoDB |
| **Export** (tous) | 223.90 ms | **203.06 ms** | 299.50 ms | ArangoDB |

### 7.3 Tableau comparatif de la consommation RAM

| Opération | MongoDB | ArangoDB | RavenDB | 🏆 Gagnant |
|-----------|---------|----------|---------|-----------|
| **Import** | 4.52 MB | 2.67 MB | **0.0 KB** | RavenDB |
| **Create** | 0.0 KB | 0.0 KB | 0.0 KB | Égalité |
| **Read** | 0.0 KB | 0.0 KB | 0.0 KB | Égalité |
| **Update** | 48.8 KB | **0.0 KB** | **0.0 KB** | ArangoDB / RavenDB |
| **Delete** | 21.6 KB | 12.0 KB | **8.0 KB** | RavenDB |
| **Export** | 1.19 MB | **0.0 KB** | **0.0 KB** | ArangoDB / RavenDB |

### 7.4 Tableau comparatif de la consommation CPU

| Opération | MongoDB | ArangoDB | RavenDB | 🏆 Gagnant (le plus faible) |
|-----------|---------|----------|---------|-----------|
| **Import** | 36.8% | 41.8% | **9.4%** | RavenDB |
| **Create** | 70.1% | 64.6% | **14.8%** | RavenDB |
| **Read** | 94.3% | 95.3% | **69.0%** | RavenDB |
| **Update** | 77.8% | **62.1%** | 68.2% | ArangoDB |
| **Delete** | 66.8% | 53.4% | **7.3%** | RavenDB |
| **Export** | 85.2% | 75.9% | **69.0%** | RavenDB |

### 7.5 Classement par nombre de victoires

#### En temps d'exécution (6 opérations)

| Base de données | Victoires | Opérations gagnées |
|-----------------|-----------|-------------------|
| 🥇 **ArangoDB** | **4/6** | Import, Create, Delete, Export |
| 🥈 **RavenDB** | **2/6** | Read, Update |
| 🥉 **MongoDB** | **0/6** | — |

#### En consommation RAM (6 opérations)

| Base de données | Victoires | Commentaire |
|-----------------|-----------|-------------|
| 🥇 **RavenDB** | **4/6** | Consommation quasi nulle côté client (traitement serveur HTTP) |
| 🥈 **ArangoDB** | **2/6** | Très efficace via driver natif python-arango |
| 🥉 **MongoDB** | **0/6** | Consommation la plus élevée (deepcopy + driver pymongo) |

#### En consommation CPU (6 opérations)

| Base de données | Victoires | Commentaire |
|-----------------|-----------|-------------|
| 🥇 **RavenDB** | **5/6** | CPU très faible grâce à l'API REST (attente I/O réseau) |
| 🥈 **ArangoDB** | **1/6** | CPU modéré, bon compromis |
| 🥉 **MongoDB** | **0/6** | CPU le plus élevé (driver natif, traitement local) |

### 7.6 Profil de chaque base de données

| Critère | MongoDB | ArangoDB | RavenDB |
|---------|---------|----------|---------|
| **Import massif** | Moyen (334 ms) | ✅ Rapide (181 ms) | Lent (1.73 s) |
| **Insertion unitaire** | Moyen (20.8 ms) | ✅ Rapide (8.5 ms) | Lent (94 ms) |
| **Lecture par critère** | Lent (14.7 ms) | Rapide (4.5 ms) | ✅ Très rapide (2.7 ms) |
| **Modification** | Lent (41.1 ms) | Rapide (7.3 ms) | ✅ Très rapide (7.0 ms) |
| **Suppression** | Moyen (24.1 ms) | ✅ Rapide (20.5 ms) | Lent (106.6 ms) |
| **Export complet** | Moyen (224 ms) | ✅ Rapide (203 ms) | Moyen (300 ms) |
| **Consommation RAM** | ❌ Élevée | ⚠️ Modérée | ✅ Très faible |
| **Consommation CPU** | ❌ Élevée | ⚠️ Modérée | ✅ Très faible |
| **Driver Python** | pymongo (natif) | python-arango (natif) | requests (HTTP REST) |
| **Langage de requête** | MQL | AQL | RQL |
| **Écosystème** | ✅ Très large | ⚠️ Moyen | ⚠️ Moyen |

### 7.7 Analyse finale

#### 🥇 ArangoDB — Le plus performant globalement

ArangoDB remporte **4 opérations sur 6** en temps d'exécution et offre un excellent compromis entre vitesse et consommation de ressources. Sa méthode `import_bulk` et son langage AQL sont particulièrement efficaces. C'est la base la plus équilibrée de cette étude.

- **Forces** : Import rapide, CRUD rapide et constant, langage AQL puissant, multi-modèle (document + graphe + clé-valeur)
- **Faiblesses** : Communauté plus petite que MongoDB, consommation CPU légèrement supérieure sur l'import

#### 🥈 RavenDB — Le plus efficace en lecture et en ressources

RavenDB excelle en **lecture** (2.7 ms, le plus rapide des trois) et en **modification** grâce à son moteur d'indexation automatique et son API PATCH JavaScript. Il consomme aussi le moins de RAM et CPU côté client.

- **Forces** : Lecture très rapide (indexation auto), faible empreinte RAM/CPU, API PATCH scripting puissante
- **Faiblesses** : Écriture pénalisée par le protocole HTTP REST (import ~10× plus lent qu'ArangoDB), pas de driver Python natif

#### 🥉 MongoDB — Le plus populaire, mais le moins rapide ici

MongoDB ne remporte aucune opération en temps d'exécution dans ce benchmark, bien qu'il reste dans des performances acceptables. Son principal atout reste son écosystème extrêmement riche et sa communauté massive.

- **Forces** : Écosystème très large, documentation abondante, driver pymongo mature, facilité de prise en main
- **Faiblesses** : Plus lent que les deux concurrents sur toutes les opérations, consommation RAM et CPU la plus élevée

### 7.8 Conclusion générale

| Cas d'usage | Recommandation |
|-------------|---------------|
| **Performance globale CRUD** | 🥇 ArangoDB |
| **Lectures intensives** | 🥇 RavenDB |
| **Import/Export massif** | 🥇 ArangoDB |
| **Faible consommation ressources** | 🥇 RavenDB |
| **Écosystème & communauté** | 🥇 MongoDB |
| **Multi-modèle (graphes + docs)** | 🥇 ArangoDB |
| **Facilité de déploiement** | 🥇 MongoDB |

Pour un projet nécessitant des **performances CRUD optimales sur des documents JSON**, **ArangoDB** est le meilleur choix dans cette étude. Pour des applications à **forte charge de lecture**, **RavenDB** est recommandé. **MongoDB** reste pertinent pour les projets nécessitant un **écosystème mature** et une **large communauté de support**.

> **Rappel** : Ces résultats sont basés sur un dataset de 6810 documents dans un environnement Docker local. Les conclusions pourraient différer avec des volumes de données plus importants, des configurations de production optimisées, ou des architectures distribuées.

---

# II- BDDs Clé-Valeur

## 8. Introduction

Dans cette seconde étude, nous comparons deux bases de données NoSQL de type **clé-valeur** : **DynamoDB** (version locale) et **Riak KV**. Le modèle clé-valeur est le plus simple des modèles NoSQL : chaque entrée est une paire `(clé, valeur)` où la clé est unique et la valeur est un blob opaque (ici un document JSON).

## 9. Présentation des bases de données

### 9.1 DynamoDB (Local)

Amazon DynamoDB est un service de base de données clé-valeur et document entièrement géré par AWS. Pour ce benchmark, nous utilisons **DynamoDB Local**, une version embarquée qui s'exécute en conteneur Docker et reproduit l'API DynamoDB sans nécessiter de compte AWS.

- **Modèle** : Clé-valeur / Document
- **Protocole** : API REST AWS (SDK boto3 en Python)
- **Stockage** : En mémoire (mode `-inMemory`) ou SQLite
- **Licence** : Propriétaire (AWS)

### 9.2 Riak KV

Riak KV est une base de données clé-valeur distribuée, inspirée du papier Amazon Dynamo. Elle est conçue pour la haute disponibilité et la tolérance aux partitions réseau (AP dans le théorème CAP).

- **Modèle** : Clé-valeur pur
- **Protocole** : API HTTP REST + Protocol Buffers
- **Stockage** : LevelDB / Bitcask sur disque
- **Licence** : Apache 2.0 (open source)

## 10. Méthodologie

### 10.1 Modèle de données clé-valeur

Le dataset Google Books (6810 livres) a été transformé en paires clé-valeur :
- **Clé** : `isbn13` (identifiant unique de chaque livre, ex: `"9780002005883"`)
- **Valeur** : document JSON complet contenant tous les champs (title, authors, categories, etc.)

Le script `scripts/import/convert_books_to_kv.py` génère le fichier `books_kv.json` (dictionnaire de 6810 entrées).

### 10.2 Infrastructure Docker

Les deux bases sont déployées via `docker-compose-kv.yml` :

| Service | Image | Port(s) | Mode |
|---------|-------|---------|------|
| DynamoDB Local | `amazon/dynamodb-local:latest` | 8000 | inMemory |
| Riak KV | `basho/riak-kv:latest` | 8087 (PB), 8098 (HTTP) | LevelDB |

### 10.3 Protocole de benchmark

- **6 opérations** mesurées : Import, Create, Read, Update, Delete, Export
- **Métriques** : Temps d'exécution (ms), consommation RAM (MB), consommation CPU (%)
- **Répétitions** : 5 runs par opération (3 pour Import et Export)
- **Client Python** : `boto3` pour DynamoDB, `requests` (HTTP) pour Riak

### 10.4 Détails des opérations

| Opération | DynamoDB | Riak |
|-----------|----------|------|
| **Import** | `batch_writer` (lots de 25 auto) | PUT unitaire par clé |
| **Create** | `put_item` | PUT HTTP |
| **Read** | `get_item` par clé | GET HTTP par clé |
| **Update** | `update_item` avec UpdateExpression | GET + modification + PUT (read-modify-write) |
| **Delete** | `delete_item` par clé | DELETE HTTP par clé |
| **Export** | `scan` paginé | Liste des clés + GET individuel |

## 11. Résultats du benchmark : DynamoDB vs Riak

### 11.1 Temps d'exécution

| Opération | DynamoDB (ms) | Riak (ms) | Gagnant | Ratio |
|-----------|:------------:|:---------:|:-------:|:-----:|
| **Import** (6810 docs) | 2801.2 | 50961.7 | 🏆 DynamoDB | 18.2× |
| **Create** (1 doc) | 15.6 | 9.3 | 🏆 Riak | 1.7× |
| **Read** (1 doc) | 8.5 | 2.7 | 🏆 Riak | 3.1× |
| **Update** (1 doc) | 21.7 | 6.9 | 🏆 Riak | 3.1× |
| **Delete** (1 doc) | 10.0 | 7.8 | 🏆 Riak | 1.3× |
| **Export** (6810 docs) | 855.5 | 17735.1 | 🏆 DynamoDB | 20.7× |

### 11.2 Consommation RAM

| Opération | DynamoDB (MB) | Riak (MB) | Gagnant |
|-----------|:------------:|:---------:|:-------:|
| **Import** | 3.82 | 0.00 | 🏆 Riak |
| **Create** | 0.00 | 0.00 | Égalité |
| **Read** | 0.00 | 0.00 | Égalité |
| **Update** | 0.00 | 0.00 | Égalité |
| **Delete** | 0.00 | 0.00 | Égalité |
| **Export** | 5.75 | 0.00 | 🏆 Riak |

### 11.3 Consommation CPU

| Opération | DynamoDB (%) | Riak (%) | Gagnant |
|-----------|:------------:|:--------:|:-------:|
| **Import** | 52.4 | 42.6 | 🏆 Riak |
| **Create** | 69.7 | 47.9 | 🏆 Riak |
| **Read** | 97.6 | 0.0 | 🏆 Riak |
| **Update** | 54.1 | 57.9 | 🏆 DynamoDB |
| **Delete** | 80.1 | 45.5 | 🏆 Riak |
| **Export** | 61.0 | 53.0 | 🏆 Riak |

## 12. Analyse des résultats

### 12.1 Opérations massives (Import / Export)

**DynamoDB domine nettement** les opérations sur de grands volumes de données :
- **Import** : 2.8s vs 51s — DynamoDB est **18× plus rapide** grâce à son `batch_writer` qui envoie automatiquement des lots de 25 items en parallèle, tandis que Riak nécessite un PUT HTTP individuel par document.
- **Export** : 856ms vs 17.7s — DynamoDB utilise un `scan` paginé efficace qui retourne les données en quelques requêtes, alors que Riak exige de lister toutes les clés puis de faire un GET par clé (6810 requêtes HTTP séquentielles).

### 12.2 Opérations unitaires (CRUD)

**Riak excelle sur les opérations unitaires**, remportant Create, Read, Update et Delete :
- **Read** : 2.7ms vs 8.5ms — Riak est **3× plus rapide** grâce à son API HTTP légère et sa réponse directe sans sérialisation intermédiaire (contrairement à boto3 qui passe par le SDK AWS).
- **Update** : 6.9ms vs 21.7ms — Malgré le pattern read-modify-write de Riak (3 requêtes HTTP), il reste plus rapide que l'`update_item` de DynamoDB via le SDK boto3.
- **Create/Delete** : Riak est ~1.5× plus rapide grâce à la faible latence de son API HTTP native.

### 12.3 Consommation de ressources

**Riak est beaucoup plus économe** côté client :
- **RAM** : Riak ne consomme quasiment pas de RAM supplémentaire côté client (API HTTP légère). DynamoDB consomme 3.8 MB pour l'import et 5.75 MB pour l'export via le SDK boto3 (sérialisation/désérialisation des types DynamoDB).
- **CPU** : Riak consomme moins de CPU sur 5/6 opérations. Le SDK boto3 génère une surcharge CPU importante (signature AWS, parsing des réponses JSON typées).

### 12.4 Facteurs explicatifs

| Facteur | DynamoDB Local | Riak KV |
|---------|---------------|---------|
| **Protocole client** | SDK boto3 (overhead AWS signature) | HTTP REST direct (léger) |
| **Batch support** | ✅ batch_writer (25 items/lot) | ❌ Pas de batch HTTP natif |
| **Scan/Export** | ✅ scan paginé efficace | ❌ list_keys + GET unitaire |
| **Latence unitaire** | ~10-20ms (SDK overhead) | ~3-9ms (HTTP direct) |
| **Sérialisation** | Types DynamoDB (S, N, M…) → overhead | JSON natif → léger |

## 13. Synthèse de l'Étude 2

### 13.1 Tableau récapitulatif

| Critère | DynamoDB Local | Riak KV | Gagnant |
|---------|:--------------:|:-------:|:-------:|
| Victoires temps | 2/6 | 4/6 | 🏆 Riak |
| Import massif | 2801 ms | 50962 ms | 🏆 DynamoDB |
| Export massif | 856 ms | 17735 ms | 🏆 DynamoDB |
| CRUD unitaire (moy.) | 14.0 ms | 6.7 ms | 🏆 Riak |
| RAM client | Plus élevée | Quasi-nulle | 🏆 Riak |
| CPU client | Plus élevé | Plus faible | 🏆 Riak |

### 13.2 Classement

#### 🥇 Riak KV — Le plus rapide en opérations unitaires

Riak remporte **4 opérations sur 6** en temps d'exécution et offre la plus faible consommation de ressources côté client. Son API HTTP REST native est très efficace pour les accès clé-valeur unitaires.

- **Forces** : CRUD unitaire très rapide (2.7ms en lecture), faible empreinte RAM/CPU, API HTTP simple et directe, architecture distribuée (haute disponibilité)
- **Faiblesses** : Pas de batch import natif (51s pour 6810 docs), export très lent (requête par clé), pas de scan/query avancé

#### 🥈 DynamoDB Local — Le plus performant sur les opérations massives

DynamoDB domine nettement sur les opérations de masse grâce à son batch_writer et son scan paginé. Le SDK boto3 ajoute cependant un overhead significatif pour les opérations unitaires.

- **Forces** : Import batch très rapide (2.8s), export scan paginé efficace (856ms), modèle de données riche (UpdateExpression), écosystème AWS complet
- **Faiblesses** : Overhead du SDK boto3 sur les opérations unitaires, consommation RAM/CPU plus élevée, version locale ≠ performances production AWS

### 13.3 Conclusion de l'étude clé-valeur

| Cas d'usage | Recommandation |
|-------------|---------------|
| **Opérations CRUD unitaires rapides** | 🥇 Riak KV |
| **Import/Export massif** | 🥇 DynamoDB |
| **Faible consommation ressources** | 🥇 Riak KV |
| **Écosystème & intégration cloud** | 🥇 DynamoDB (AWS) |
| **Haute disponibilité distribuée** | 🥇 Riak KV |
| **Requêtes avancées (filtres, index)** | 🥇 DynamoDB (GSI, LSI) |

Pour un cas d'usage **clé-valeur pur avec des accès unitaires fréquents**, **Riak KV** est le meilleur choix grâce à sa latence minimale et sa faible empreinte. Pour des **charges de travail mixtes avec des imports/exports massifs** ou une **intégration dans l'écosystème AWS**, **DynamoDB** est recommandé.

> **Note** : DynamoDB Local est une émulation locale du service AWS. Les performances en production sur AWS peuvent être très différentes (latence réseau, provisionnement de capacité, DAX caching, etc.).

---
