# Étude Comparative des Bases de Données NoSQL

> Benchmarking de performances de bases de données NoSQL sur le dataset Google Books (6 810 livres).

**Cours** : DSP — Bases de Données NoSQL  
**Échéance** : 16 février 2026

---

## Table des matières

- [Résumé des études](#résumé-des-études)
- [Technologies utilisées](#technologies-utilisées)
- [Lancer le projet](#lancer-le-projet)

---

## Résumé des études

### Étude 1 — Bases orientées documents (MongoDB vs ArangoDB vs RavenDB)

Trois bases orientées documents ont été déployées via Docker et soumises aux mêmes opérations : import, CRUD unitaire (Create, Read, Update, Delete) et export, sur un jeu de 6 810 livres.

**Vainqueur global : ArangoDB** — remporte 4 opérations sur 6 en vitesse d'exécution.

| Opération | MongoDB | ArangoDB | RavenDB |
|-----------|---------|----------|---------|
| Import | Le plus lent | **Le plus rapide** | Intermédiaire |
| Lecture unitaire | Intermédiaire | Intermédiaire | **2,7 ms** |
| Consommation ressources | La plus élevée | Intermédiaire | **La plus faible** |

**Conclusions** :
- ArangoDB profite de son architecture multi-modèle pour dominer la majorité des opérations.
- RavenDB excelle en lecture et consomme le moins de RAM/CPU — idéal pour les environnements contraints.
- MongoDB arrive dernier en performance brute sur ce benchmark.

---

### Étude 2 — Bases clé-valeur (DynamoDB vs Riak)

Deux bases clé-valeur ont été comparées : DynamoDB Local (Amazon, mode inMemory) et Riak KV. Le dataset a été converti au format clé-valeur (`books_kv.json`).

**Vainqueur CRUD unitaire : Riak** — remporte 4 opérations sur 6.  
**Vainqueur opérations bulk : DynamoDB** — grâce à son API `batch_writer`.

| Opération | DynamoDB | Riak |
|-----------|----------|------|
| Import (bulk) | **2 801 ms** | 50 961 ms |
| Export (bulk) | **855 ms** | 17 735 ms |
| Create (unitaire) | 13,8 ms | **9,3 ms** |
| Read (unitaire) | 5,5 ms | **2,7 ms** |
| Update (unitaire) | 12,2 ms | **6,9 ms** |
| Delete (unitaire) | 11,7 ms | **7,8 ms** |

**Conclusions** :
- Riak surpasse DynamoDB Local sur chaque opération CRUD unitaire grâce à un overhead par requête plus faible.
- DynamoDB est imbattable sur les opérations en lot : **18× plus rapide** à l'import et **20× plus rapide** à l'export.
- Le choix entre les deux dépend du profil de charge : unitaire vs bulk.

---

### Étude 3 — Bases orientées colonnes *(à venir)*

Cassandra vs HBase — non commencée.

### Étude 4 — Bases orientées graphes *(à venir)*

Neo4j vs OrientDB vs JanusGraph — non commencée.

---

## Technologies utilisées

| Catégorie | Outils |
|-----------|--------|
| **Langage** | Python 3.11 |
| **Environnement** | Conda (`nosql_benchmark`) |
| **Conteneurisation** | Docker, Docker Compose 1.25+ |
| **BDDs Documents** | MongoDB 6.0, ArangoDB, RavenDB |
| **BDDs Clé-Valeur** | Amazon DynamoDB Local, Riak KV |
| **Librairies Python** | `pymongo`, `python-arango`, `requests`, `boto3`, `psutil` |
| **Rapport** | LaTeX (`pdflatex`) |
| **Mesure de performances** | `time` (Python), `psutil` (RAM/CPU) |

---

## Lancer le projet

### 1. Cloner le dépôt

```bash
git clone <url-du-depot>
cd NoSQL_Benchmark
```

### 2. Créer l'environnement Conda

```bash
conda create -n nosql_benchmark python=3.11 -y
conda activate nosql_benchmark
pip install -r requirements.txt
```

### 3. Démarrer les bases de données

```bash
# Étude 1 — Documents (MongoDB, ArangoDB, RavenDB)
docker-compose -f docker-compose.yml up -d

# Étude 2 — Clé-Valeur (DynamoDB Local, Riak KV)
docker-compose -f docker-compose-kv.yml up -d
```

### 4. Vérifier les connexions

```bash
python scripts/connexion_tests/test_mongodb.py
python scripts/connexion_tests/test_arangodb.py
python scripts/connexion_tests/test_ravendb.py
python scripts/connexion_tests/test_dynamodb.py
python scripts/connexion_tests/test_riak.py
```

### 5. Importer les données et lancer les benchmarks

**Étude 1 :**
```bash
python scripts/import/import_mongodb.py
python scripts/import/import_arangodb.py
python scripts/import/import_ravendb_batch.py

python scripts/benchmark/benchmark_mongo_arango.py
python scripts/benchmark/benchmark_mongo_raven.py
```

**Étude 2 :**
```bash
python scripts/import/convert_books_to_kv.py
python scripts/import/import_dynamodb.py
python scripts/import/import_riak.py

python scripts/benchmark/benchmark_dynamo_riak.py
```

Les résultats sont enregistrés dans `results/` (JSON + texte).

### 6. Accès aux interfaces web

| Base | URL | Identifiants |
|------|-----|--------------|
| ArangoDB | [http://localhost:8529](http://localhost:8529) | `root` / `arangopass` |
| RavenDB | [http://localhost:8081](http://localhost:8081) | *(pas d'auth)* |
| Riak KV | [http://localhost:8098](http://localhost:8098) | *(pas d'auth)* |
| MongoDB | `mongodb://localhost:27018` | `root` / `mongopass` |
| DynamoDB Local | `http://localhost:8000` | clé/secret factices (mode local) |

---

## Rapport

L'analyse complète est disponible en deux formats :

- **PDF** : [`rapport.pdf`](rapport.pdf) — 15 pages, format LaTeX
- **Markdown** : [`Rapport.md`](Rapport.md) — version en ligne
