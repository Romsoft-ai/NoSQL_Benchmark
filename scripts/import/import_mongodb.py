# Importation des livres Google Books dans MongoDB
import json
from pymongo import MongoClient

# Connexion à MongoDB (port 27018)
client = MongoClient('mongodb://root:mongopass@localhost:27018/')
db = client['google_books']
collection = db['books']

# Chargement des données JSON
with open('datasets/google_books/books.json', encoding='utf-8') as f:
    books = json.load(f)

# Insertion des documents
result = collection.insert_many(books)
print(f"{len(result.inserted_ids)} livres insérés dans MongoDB.")
