# Test de connexion à MongoDB
from pymongo import MongoClient

try:
    client = MongoClient('mongodb://localhost:27018/')
    server_info = client.server_info()
    print('Connexion à MongoDB réussie !')
    print('Version du serveur :', server_info['version'])
except Exception as e:
    print('Erreur de connexion à MongoDB :', e)
