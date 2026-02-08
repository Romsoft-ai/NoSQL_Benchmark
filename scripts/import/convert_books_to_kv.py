#!/usr/bin/env python3
"""
Conversion du dataset Google Books (JSON document) en format clé-valeur.

Modèle clé-valeur :
  - Clé   : isbn13 (identifiant unique, ex: "9780002005883")
  - Valeur : le document JSON complet (sérialisé en string)

Produit un fichier books_kv.json : { "9780002005883": {...}, "9780002261982": {...}, ... }
"""

import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INPUT_PATH = os.path.join(BASE_DIR, "datasets", "google_books", "books.json")
OUTPUT_PATH = os.path.join(BASE_DIR, "datasets", "google_books", "books_kv.json")


def main():
    # Chargement du dataset original (liste de documents)
    with open(INPUT_PATH, encoding="utf-8") as f:
        books = json.load(f)

    print(f"Dataset charge : {len(books)} documents")

    # Conversion en format cle-valeur
    kv_data = {}
    skipped = 0
    for book in books:
        key = book.get("isbn13", "")
        if not key:
            skipped += 1
            continue
        # La valeur est le document complet
        kv_data[key] = book

    print(f"Paires cle-valeur creees : {len(kv_data)}")
    if skipped:
        print(f"Documents ignores (sans isbn13) : {skipped}")

    # Sauvegarde
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(kv_data, f, ensure_ascii=False, indent=2)

    file_size = os.path.getsize(OUTPUT_PATH) / (1024 * 1024)
    print(f"Fichier sauvegarde : {OUTPUT_PATH} ({file_size:.2f} MB)")

    # Affichage d'un exemple
    first_key = list(kv_data.keys())[0]
    first_val = kv_data[first_key]
    print(f"\nExemple :")
    print(f"  Cle   : {first_key}")
    print(f"  Valeur : titre=\"{first_val.get('title', '?')}\", auteur=\"{first_val.get('authors', '?')}\"")


if __name__ == "__main__":
    main()
