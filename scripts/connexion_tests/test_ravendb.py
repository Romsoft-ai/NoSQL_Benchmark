# Test de connexion à RavenDB
import requests

try:
    response = requests.get('http://localhost:8081')
    if response.status_code == 200:
        print('Connexion à RavenDB réussie !')
    else:
        print(f'Échec de la connexion à RavenDB. Code : {response.status_code}')
except Exception as e:
    print('Erreur de connexion à RavenDB :', e)
