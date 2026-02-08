#!/usr/bin/env python3
"""
Import des livres Google Books dans DynamoDB Local.
Modèle clé-valeur : key = isbn13, value = document JSON complet.
"""

import json
import os
import sys
import time
import boto3
from decimal import Decimal

# ── Config ──────────────────────────────────────────────────
ENDPOINT = "http://localhost:8000"
REGION = "us-east-1"
TABLE_NAME = "books"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INPUT_FILE = os.path.join(BASE_DIR, "datasets", "google_books", "books_kv.json")


def get_client():
    return boto3.client(
        "dynamodb",
        endpoint_url=ENDPOINT,
        region_name=REGION,
        aws_access_key_id="fakeMyKeyId",
        aws_secret_access_key="fakeSecretAccessKey",
    )


def get_resource():
    return boto3.resource(
        "dynamodb",
        endpoint_url=ENDPOINT,
        region_name=REGION,
        aws_access_key_id="fakeMyKeyId",
        aws_secret_access_key="fakeSecretAccessKey",
    )


def float_to_decimal(obj):
    """Convertit récursivement les float en Decimal (requis par DynamoDB)."""
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: float_to_decimal(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [float_to_decimal(i) for i in obj]
    return obj


def create_table(client):
    """Crée la table 'books' si elle n'existe pas."""
    existing = client.list_tables()["TableNames"]
    if TABLE_NAME in existing:
        print(f"  Table '{TABLE_NAME}' existe déjà — suppression…")
        client.delete_table(TableName=TABLE_NAME)
        waiter = client.get_waiter("table_not_exists")
        waiter.wait(TableName=TABLE_NAME)

    client.create_table(
        TableName=TABLE_NAME,
        KeySchema=[{"AttributeName": "isbn13", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "isbn13", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    waiter = client.get_waiter("table_exists")
    waiter.wait(TableName=TABLE_NAME)
    print(f"  Table '{TABLE_NAME}' créée.")


def import_books(resource, kv_data):
    """Import par batch_writer (lots de 25 items max automatiquement)."""
    table = resource.Table(TABLE_NAME)
    count = 0
    with table.batch_writer() as batch:
        for isbn, book in kv_data.items():
            item = float_to_decimal(book)
            item["isbn13"] = isbn
            batch.put_item(Item=item)
            count += 1
            if count % 1000 == 0:
                print(f"    {count} documents importés…")
    return count


def main():
    print("=" * 60)
    print("  IMPORT DynamoDB Local — Google Books (clé-valeur)")
    print("=" * 60)

    # Charger le dataset
    print(f"\nChargement de {INPUT_FILE}…")
    with open(INPUT_FILE, encoding="utf-8") as f:
        kv_data = json.load(f)
    print(f"  {len(kv_data)} paires clé-valeur chargées.")

    client = get_client()
    resource = get_resource()

    # Créer la table
    print("\nCréation de la table…")
    create_table(client)

    # Import
    print("\nImport des documents…")
    t0 = time.perf_counter()
    n = import_books(resource, kv_data)
    elapsed = time.perf_counter() - t0

    print(f"\n✅ {n} documents importés en {elapsed:.2f}s")

    # Vérification
    table = resource.Table(TABLE_NAME)
    print(f"   Item count (estimation) : {table.item_count}")


if __name__ == "__main__":
    main()
