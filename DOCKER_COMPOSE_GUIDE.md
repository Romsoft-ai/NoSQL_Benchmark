# 🐳 Guide Docker Compose - NoSQL Benchmark

## 📋 Vue d'ensemble

Ce projet utilise **Docker Compose** pour orchestrer 3 bases de données NoSQL :
- **MongoDB** (documents)
- **ArangoDB** (multi-modèle)
- **RavenDB** (documents haute performance)

## 🚀 Démarrage rapide

### Option 1 : Utiliser le script `manage.sh` (recommandé)

```bash
# Démarrer tous les services
./manage.sh start

# Vérifier le statut
./manage.sh status

# Voir les logs
./manage.sh logs

# Arrêter les services
./manage.sh stop
```

### Option 2 : Utiliser docker-compose directement

```bash
# Démarrer en background
docker-compose up -d

# Vérifier le statut
docker-compose ps

# Voir les logs
docker-compose logs -f

# Arrêter
docker-compose down
```

## 🔌 Accès aux services

### MongoDB
- **URL** : `mongodb://localhost:27018/`
- **User** : `root`
- **Password** : `mongopass`
- **Python** :
  ```python
  from pymongo import MongoClient
  client = MongoClient('mongodb://root:mongopass@localhost:27018/')
  db = client['google_books']
  ```

### ArangoDB
- **URL** : `http://localhost:8529/`
- **Interface Web** : ✅ Accédez à `http://localhost:8529/` dans un navigateur
- **User** : `root`
- **Password** : `arangopass`
- **Python** :
  ```python
  from arango import ArangoClient
  client = ArangoClient(hosts='http://localhost:8529')
  db = client.db('google_books', username='root', password='arangopass')
  ```

### RavenDB
- **URL** : `http://localhost:8081/`
- **Interface Web** : ✅ Accédez à `http://localhost:8081/` dans un navigateur
- **Python** :
  ```python
  import requests
  response = requests.get('http://localhost:8081/databases')
  ```

## 📦 Structure des volumes

Les données sont persistantes dans des volumes Docker :
```
mongodb_data       → Données MongoDB
arangodb_data      → Données ArangoDB
ravendb_data       → Données RavenDB
```

Pour voir les volumes :
```bash
docker volume ls
```

## 🧹 Nettoyage

### Arrêter sans supprimer les données
```bash
./manage.sh stop
```

### Arrêter et supprimer tout
```bash
./manage.sh clean
# ou
docker-compose down -v
```

## 🌐 Communication entre services

Depuis **l'intérieur du réseau Docker**, vous pouvez utiliser les noms des services :
```python
# Au lieu de localhost
client = MongoClient('mongodb://mongodb:27017/')  # ✅ Fonctionne dans Docker
```

## 📊 Health Checks

Chaque service a un health check configuré. Pour vérifier l'état :
```bash
docker-compose ps
```

Les colonnes `STATUS` montrent l'état :
- `Up (healthy)` ✅
- `Up (unhealthy)` ⚠️
- `Up` (pas de health check)

## 🔧 Troubleshooting

### Les services ne démarrent pas
```bash
# Vérifier les logs
./manage.sh logs

# Redémarrer
./manage.sh restart
```

### Port déjà utilisé
```bash
# Modifier les ports dans docker-compose.yml
# Exemple: "27018:27017" → "27019:27017"
```

### Réinitialiser complètement
```bash
./manage.sh clean
./manage.sh start
```

## 📝 Notes importantes

1. **Volumes persistants** : Les données restent même si vous arrêtez les conteneurs
2. **Réseau isolé** : Les services communiquent via le réseau `nosql-benchmark`
3. **Health checks** : Chaque service a un health check pour garantir la disponibilité
4. **Redémarrage auto** : Les services redémarrent automatiquement en cas de crash

---

**Prêt à lancer ?** Exécutez : `./manage.sh start` 🚀
