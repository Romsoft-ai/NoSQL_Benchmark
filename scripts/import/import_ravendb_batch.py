#!/usr/bin/env python3
# Importation des livres Google Books dans RavenDB via bulk_docs API
import json
import requests
import time

base_url = 'http://localhost:8081'

# Chargement des données
print("Chargement des données...")
with open('datasets/google_books/books.json', encoding='utf-8') as f:
    books = json.load(f)

print(f"Total de livres à importer : {len(books)}")

# Créer la base de données
print("Création de la base de données google_books...")
try:
    response = requests.put(
        f'{base_url}/admin/databases',
        json={"DatabaseName": "google_books", "Settings": {}}
    )
    print(f"Réponse création BD : {response.status_code}")
except Exception as e:
    print(f"Erreur création : {e}")

time.sleep(2)

# Importer via bulk_docs (API correcte RavenDB 7.x)
print("Importation via bulk_docs...")
db_url = f'{base_url}/databases/google_books'

batch_size = 500
inserted = 0

for i in range(0, len(books), batch_size):
    batch = books[i:i+batch_size]
    
    # Construire les commandes au format RavenDB bulk_docs
    commands = []
    for idx, book in enumerate(batch):
        commands.append({
            "Id": f"books/{i+idx+1}",
            "Document": book,
            "Type": "PUT",
            "ChangeVector": None
        })
    
    try:
        response = requests.post(
            f'{db_url}/bulk_docs',
            json={"Commands": commands},
            headers={'Content-Type': 'application/json'}
        )
        if response.status_code in [200, 201]:
            inserted += len(batch)
            print(f"Batch {i//batch_size+1} : {len(batch)} documents insérés (total: {inserted})")
        else:
            print(f"Erreur batch {i//batch_size+1} : {response.status_code}")
            print(f"Réponse : {response.text[:200]}")
    except Exception as e:
        print(f"Erreur batch {i//batch_size+1} : {e}")

print(f"\nImport terminé : {inserted}/{len(books)} livres insérés")

# Vérifier le nombre de documents
time.sleep(1)
try:
    response = requests.get(f'{db_url}/stats')
    if response.status_code == 200:
        stats = response.json()
        print(f"Vérification : {stats.get('CountOfDocuments', 0)} documents dans la base")
except Exception as e:
    print(f"Erreur vérification : {e}")
