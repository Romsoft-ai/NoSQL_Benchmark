#!/usr/bin/env python3
"""Test de connexion à DynamoDB Local."""

import boto3

ENDPOINT = "http://localhost:8000"

def main():
    print("=== Test de connexion DynamoDB Local ===\n")

    client = boto3.client(
        "dynamodb",
        endpoint_url=ENDPOINT,
        region_name="us-east-1",
        aws_access_key_id="fakeMyKeyId",
        aws_secret_access_key="fakeSecretAccessKey",
    )

    # Lister les tables existantes
    tables = client.list_tables()["TableNames"]
    print(f"Tables existantes : {tables if tables else '(aucune)'}")

    # Créer une table de test
    TEST_TABLE = "__connection_test__"
    if TEST_TABLE not in tables:
        client.create_table(
            TableName=TEST_TABLE,
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        print(f"Table de test '{TEST_TABLE}' créée.")

    # Écrire un item
    client.put_item(TableName=TEST_TABLE, Item={"pk": {"S": "test_key"}, "value": {"S": "hello"}})
    print("Écriture d'un item   : OK")

    # Lire l'item
    resp = client.get_item(TableName=TEST_TABLE, Key={"pk": {"S": "test_key"}})
    item = resp.get("Item")
    print(f"Lecture de l'item     : {item}")

    # Supprimer la table de test
    client.delete_table(TableName=TEST_TABLE)
    print(f"Table de test '{TEST_TABLE}' supprimée.")

    print("\n✅ DynamoDB Local fonctionne correctement !")


if __name__ == "__main__":
    main()
