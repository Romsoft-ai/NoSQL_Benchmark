# Test de connexion à ArangoDB
from arango import ArangoClient

try:
    client = ArangoClient(hosts='http://localhost:8529')
    db = client.db('_system', username='root', password='arangopass')
    # On teste la connexion en listant les collections système
    collections = db.collections()
    print('Connexion à ArangoDB réussie !')
    print('Collections système :', [col['name'] for col in collections if col['system']])
except Exception as e:
    print('Erreur de connexion à ArangoDB :', e)
