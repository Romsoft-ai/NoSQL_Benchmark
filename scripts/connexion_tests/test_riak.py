#!/usr/bin/env python3
"""Test de connexion à Riak KV via l'API HTTP."""

import requests

RIAK_URL = "http://localhost:8098"

def main():
    print("=== Test de connexion Riak KV ===\n")

    # Ping
    r = requests.get(f"{RIAK_URL}/ping")
    print(f"Ping : {r.text}  (status {r.status_code})")
    assert r.status_code == 200 and r.text.strip() == "OK", "Ping échoué"

    # Stats (vérifier que le noeud est opérationnel)
    r = requests.get(f"{RIAK_URL}/stats", headers={"Accept": "application/json"})
    stats = r.json()
    print(f"Noeud : {stats.get('nodename', '?')}")
    print(f"Version Riak : {stats.get('riak_kv_version', '?')}")

    # Écrire une valeur de test
    BUCKET = "__connection_test__"
    KEY = "test_key"
    r = requests.put(
        f"{RIAK_URL}/buckets/{BUCKET}/keys/{KEY}",
        headers={"Content-Type": "application/json"},
        json={"message": "hello from riak"},
    )
    print(f"Écriture (PUT)        : status {r.status_code}")
    assert r.status_code in (200, 201, 204), "Écriture échouée"

    # Lire la valeur
    r = requests.get(f"{RIAK_URL}/buckets/{BUCKET}/keys/{KEY}")
    print(f"Lecture  (GET)        : {r.json()}")

    # Supprimer la clé
    r = requests.delete(f"{RIAK_URL}/buckets/{BUCKET}/keys/{KEY}")
    print(f"Suppression (DELETE)  : status {r.status_code}")

    print("\n✅ Riak KV fonctionne correctement !")


if __name__ == "__main__":
    main()
