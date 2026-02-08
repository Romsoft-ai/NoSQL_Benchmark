# Importation des livres Google Books dans ArangoDB
import json
from arango import ArangoClient

# Connexion à ArangoDB (port 8529)
client = ArangoClient(hosts='http://localhost:8529')
sys_db = client.db('_system', username='root', password='arangopass')
# Création de la base google_books si elle n'existe pas
if 'google_books' not in sys_db.databases():
    sys_db.create_database('google_books')
db = client.db('google_books', username='root', password='arangopass')

# Création de la collection si elle n'existe pas
def ensure_collection(db, name):
    if not db.has_collection(name):
        db.create_collection(name)
    return db.collection(name)

collection = ensure_collection(db, 'books')

# Chargement des données JSON
with open('datasets/google_books/books.json', encoding='utf-8') as f:
    books = json.load(f)

# Insertion des documents
collection.import_bulk(books)
print(f"{len(books)} livres insérés dans ArangoDB.")
