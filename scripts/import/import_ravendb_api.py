# Importation des livres Google Books dans RavenDB via API REST
import json
import requests
import time

# Paramètres de connexion
base_url = 'http://localhost:8081'

# Chargement des données JSON
print("Chargement des données...")
with open('datasets/google_books/books.json', encoding='utf-8') as f:
    books = json.load(f)

# Étape 1 : Créer la base de données google_books
print("Création de la base de données google_books...")
db_creation_url = f'{base_url}/admin/databases'
db_config = {
    "DatabaseName": "google_books",
    "Settings": {}
}
try:
    response = requests.put(db_creation_url, json=db_config)
    if response.status_code in [201, 200]:
        print("Base de données google_books créée avec succès.")
    else:
        print(f"Avertissement lors de la création : {response.status_code} - {response.text}")
except Exception as e:
    print(f"Erreur lors de la création de la base : {e}")

# Attendre que la base soit prête
time.sleep(2)

# Étape 2 : Importer les documents un par un
print(f"Importation de {len(books)} livres...")
base_url_db = f'{base_url}/databases/google_books'
headers = {'Content-Type': 'application/json'}

inserted = 0

for idx, book in enumerate(books):
    try:
        # RavenDB utilise PUT pour créer des documents avec ID
        doc_id = f"books/{idx+1}"
        doc_url = f'{base_url_db}/docs?id={doc_id}'
        
        response = requests.put(doc_url, json=book, headers=headers)
        if response.status_code in [201, 200]:
            inserted += 1
            if (idx + 1) % 500 == 0:
                print(f"Progression : {idx + 1}/{len(books)} livres insérés")
        else:
            print(f"Erreur insertion doc {idx+1} : {response.status_code} - {response.text[:100]}")
    except Exception as e:
        print(f"Erreur insertion doc {idx+1} : {e}")

print(f"\nTotal : {inserted}/{len(books)} livres insérés dans RavenDB.")
