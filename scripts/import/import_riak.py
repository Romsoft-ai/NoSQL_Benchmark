#!/usr/bin/env python3
"""
Import des livres Google Books dans Riak KV.
Modèle clé-valeur : key = isbn13, value = document JSON complet.
Utilise l'API HTTP de Riak.
"""

import json
import os
import sys
import time
import requests

# ── Config ──────────────────────────────────────────────────
RIAK_URL = "http://localhost:8098"
BUCKET = "books"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INPUT_FILE = os.path.join(BASE_DIR, "datasets", "google_books", "books_kv.json")


def import_books(kv_data):
    """Import un par un via PUT (Riak n'a pas de batch natif en HTTP)."""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    count = 0
    errors = 0

    for isbn, book in kv_data.items():
        url = f"{RIAK_URL}/buckets/{BUCKET}/keys/{isbn}"
        try:
            r = session.put(url, json=book, timeout=10)
            if r.status_code in (200, 201, 204):
                count += 1
            else:
                errors += 1
                if errors <= 3:
                    print(f"    ERREUR {r.status_code} pour {isbn}: {r.text[:100]}")
        except requests.RequestException as e:
            errors += 1
            if errors <= 3:
                print(f"    EXCEPTION pour {isbn}: {e}")

        if count % 1000 == 0 and count > 0:
            print(f"    {count} documents importés…")

    return count, errors


def main():
    print("=" * 60)
    print("  IMPORT Riak KV — Google Books (clé-valeur)")
    print("=" * 60)

    # Charger le dataset
    print(f"\nChargement de {INPUT_FILE}…")
    with open(INPUT_FILE, encoding="utf-8") as f:
        kv_data = json.load(f)
    print(f"  {len(kv_data)} paires clé-valeur chargées.")

    # Import
    print("\nImport des documents…")
    t0 = time.perf_counter()
    count, errors = import_books(kv_data)
    elapsed = time.perf_counter() - t0

    print(f"\n✅ {count} documents importés en {elapsed:.2f}s")
    if errors:
        print(f"   ⚠️  {errors} erreurs")

    # Vérification — lister les clés du bucket
    r = requests.get(
        f"{RIAK_URL}/buckets/{BUCKET}/keys",
        params={"keys": "true"},
        headers={"Accept": "application/json"},
        timeout=30,
    )
    if r.status_code == 200:
        keys = r.json().get("keys", [])
        print(f"   Clés dans le bucket '{BUCKET}' : {len(keys)}")
    else:
        print(f"   Impossible de lister les clés (status {r.status_code})")


if __name__ == "__main__":
    main()
