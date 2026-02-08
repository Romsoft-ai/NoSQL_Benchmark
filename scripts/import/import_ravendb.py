# Importation des livres Google Books dans RavenDB
import json
import requests

# Paramètres de connexion
url = 'http://localhost:8081/databases/google_books/docs'
headers = {'Content-Type': 'application/json'}

# Chargement des données JSON
with open('datasets/google_books/books.json', encoding='utf-8') as f:
    books = json.load(f)

# Insertion des documents (par lots de 100)
batch_size = 100
inserted = 0
for i in range(0, len(books), batch_size):
    batch = books[i:i+batch_size]
    docs = [{"Document": doc} for doc in batch]
    response = requests.post(url, headers=headers, data=json.dumps({"Docs": docs}))
    if response.status_code == 201:
        inserted += len(batch)
    else:
        print(f"Erreur lors de l'insertion du lot {i//batch_size+1} : {response.text}")
print(f"{inserted} livres insérés dans RavenDB.")
