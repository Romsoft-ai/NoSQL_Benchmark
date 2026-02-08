#!/usr/bin/env python3
"""
Benchmark comparatif : DynamoDB Local vs Riak KV
Mesure du temps d'exécution, de la RAM et du CPU pour 6 opérations :
  1. Import (6810 documents)
  2. Create (insertion d'un document)
  3. Read   (lecture d'un document par clé)
  4. Update (modification d'un document)
  5. Delete (suppression d'un document)
  6. Export (exportation de tous les documents)
"""

import json
import time
import os
import psutil
import statistics
from decimal import Decimal

import boto3
import requests

# ─── Configuration ───────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KV_DATASET_PATH = os.path.join(BASE_DIR, "datasets", "google_books", "books_kv.json")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(RESULTS_DIR, exist_ok=True)

RUNS = 5  # Nombre de répétitions par opération

# DynamoDB config
DYNAMO_ENDPOINT = "http://localhost:8000"
DYNAMO_REGION = "us-east-1"
DYNAMO_TABLE = "books"

# Riak config
RIAK_URL = "http://localhost:8098"
RIAK_BUCKET = "books"

# Clé de test pour Create/Read/Update/Delete
SAMPLE_KEY = "9999999999999"
SAMPLE_DOC = {
    "isbn13": SAMPLE_KEY,
    "isbn10": "9999999999",
    "title": "Benchmark Test Book",
    "subtitle": "A test document for benchmarking",
    "authors": "Benchmark Author",
    "categories": "Testing",
    "thumbnail": "",
    "description": "This is a test document created during benchmarking.",
    "published_year": 2025,
    "average_rating": 5.0,
    "num_pages": 100,
    "ratings_count": 1,
}

# Clé existante pour les tests de lecture
EXISTING_KEY = "9780002005883"  # "Gilead"


# ─── Helpers ─────────────────────────────────────────────────────────────────

class DecimalEncoder(json.JSONEncoder):
    """Encode Decimal as float for JSON export."""
    def default(self, o):
        if isinstance(o, Decimal):
            return float(o)
        return super().default(o)


def float_to_decimal(obj):
    """Convertit récursivement float → Decimal (requis par DynamoDB)."""
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: float_to_decimal(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [float_to_decimal(i) for i in obj]
    return obj


def decimal_to_float(obj):
    """Convertit récursivement Decimal → float (pour export JSON)."""
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, dict):
        return {k: decimal_to_float(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [decimal_to_float(i) for i in obj]
    return obj


# ─── Measurement Utility ─────────────────────────────────────────────────────

def measure(func, *args, **kwargs):
    """Execute func and measure execution time, RAM delta, and CPU usage."""
    process = psutil.Process(os.getpid())
    ram_before = process.memory_info().rss / (1024 * 1024)
    cpu_before = process.cpu_percent(interval=None)

    start_time = time.perf_counter()
    result = func(*args, **kwargs)
    end_time = time.perf_counter()

    cpu_after = process.cpu_percent(interval=None)
    ram_after = process.memory_info().rss / (1024 * 1024)

    elapsed = end_time - start_time
    ram_used = max(ram_after - ram_before, 0.0)
    cpu_used = cpu_after

    return result, elapsed, ram_used, cpu_used


def run_benchmark(name, func, *args, runs=RUNS, **kwargs):
    """Run a benchmark multiple times and return average metrics."""
    times, rams, cpus = [], [], []

    for i in range(runs):
        result, elapsed, ram_used, cpu_used = measure(func, *args, **kwargs)
        times.append(elapsed)
        rams.append(ram_used)
        cpus.append(cpu_used)

    return {
        "name": name,
        "avg_time": statistics.mean(times),
        "avg_ram": statistics.mean(rams),
        "avg_cpu": statistics.mean(cpus),
        "times": times,
        "result": result,
    }


# ─── DynamoDB Operations ─────────────────────────────────────────────────────

def dynamo_client():
    return boto3.client(
        "dynamodb",
        endpoint_url=DYNAMO_ENDPOINT,
        region_name=DYNAMO_REGION,
        aws_access_key_id="fakeKey",
        aws_secret_access_key="fakeSecret",
    )


def dynamo_resource():
    return boto3.resource(
        "dynamodb",
        endpoint_url=DYNAMO_ENDPOINT,
        region_name=DYNAMO_REGION,
        aws_access_key_id="fakeKey",
        aws_secret_access_key="fakeSecret",
    )


def dynamo_import(kv_data):
    """Drop & recreate table, then batch import all items."""
    client = dynamo_client()
    resource = dynamo_resource()

    # Drop table if exists
    existing = client.list_tables()["TableNames"]
    if DYNAMO_TABLE in existing:
        client.delete_table(TableName=DYNAMO_TABLE)
        client.get_waiter("table_not_exists").wait(TableName=DYNAMO_TABLE)

    # Create table
    client.create_table(
        TableName=DYNAMO_TABLE,
        KeySchema=[{"AttributeName": "isbn13", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "isbn13", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    client.get_waiter("table_exists").wait(TableName=DYNAMO_TABLE)

    # Batch import
    table = resource.Table(DYNAMO_TABLE)
    count = 0
    with table.batch_writer() as batch:
        for isbn, book in kv_data.items():
            item = float_to_decimal(book)
            item["isbn13"] = isbn
            batch.put_item(Item=item)
            count += 1
    return count


def dynamo_create():
    """Insert a single test document."""
    resource = dynamo_resource()
    table = resource.Table(DYNAMO_TABLE)
    # Cleanup first
    try:
        table.delete_item(Key={"isbn13": SAMPLE_KEY})
    except Exception:
        pass
    item = float_to_decimal(SAMPLE_DOC.copy())
    table.put_item(Item=item)
    return SAMPLE_KEY


def dynamo_read():
    """Read a document by its key (isbn13)."""
    resource = dynamo_resource()
    table = resource.Table(DYNAMO_TABLE)
    resp = table.get_item(Key={"isbn13": EXISTING_KEY})
    item = resp.get("Item")
    return item.get("title") if item else None


def dynamo_update():
    """Update a document's rating."""
    resource = dynamo_resource()
    table = resource.Table(DYNAMO_TABLE)
    table.update_item(
        Key={"isbn13": EXISTING_KEY},
        UpdateExpression="SET average_rating = :val",
        ExpressionAttributeValues={":val": Decimal("4.99")},
    )
    return True


def dynamo_delete():
    """Delete the test document."""
    resource = dynamo_resource()
    table = resource.Table(DYNAMO_TABLE)
    # Ensure it exists
    item = float_to_decimal(SAMPLE_DOC.copy())
    table.put_item(Item=item)
    # Delete it
    table.delete_item(Key={"isbn13": SAMPLE_KEY})
    return True


def dynamo_export():
    """Export all documents via scan (paginated)."""
    resource = dynamo_resource()
    table = resource.Table(DYNAMO_TABLE)
    items = []
    resp = table.scan()
    items.extend(resp["Items"])
    while "LastEvaluatedKey" in resp:
        resp = table.scan(ExclusiveStartKey=resp["LastEvaluatedKey"])
        items.extend(resp["Items"])
    # Save to file
    export_path = os.path.join(EXPORT_DIR, "dynamodb_export.json")
    with open(export_path, "w", encoding="utf-8") as f:
        json.dump([decimal_to_float(i) for i in items], f, ensure_ascii=False, indent=2)
    return len(items)


# ─── Riak Operations ─────────────────────────────────────────────────────────

_riak_session = None


def riak_session():
    global _riak_session
    if _riak_session is None:
        _riak_session = requests.Session()
        _riak_session.headers.update({"Content-Type": "application/json"})
    return _riak_session


def riak_import(kv_data):
    """Delete bucket contents & reimport all items one by one."""
    s = riak_session()

    # Delete all existing keys
    r = s.get(
        f"{RIAK_URL}/buckets/{RIAK_BUCKET}/keys",
        params={"keys": "true"},
        headers={"Accept": "application/json"},
        timeout=30,
    )
    if r.status_code == 200:
        keys = r.json().get("keys", [])
        for key in keys:
            s.delete(f"{RIAK_URL}/buckets/{RIAK_BUCKET}/keys/{key}", timeout=10)

    # Import all
    count = 0
    for isbn, book in kv_data.items():
        r = s.put(f"{RIAK_URL}/buckets/{RIAK_BUCKET}/keys/{isbn}", json=book, timeout=10)
        if r.status_code in (200, 201, 204):
            count += 1
    return count


def riak_create():
    """Insert a single test document."""
    s = riak_session()
    # Cleanup first
    s.delete(f"{RIAK_URL}/buckets/{RIAK_BUCKET}/keys/{SAMPLE_KEY}", timeout=10)
    r = s.put(f"{RIAK_URL}/buckets/{RIAK_BUCKET}/keys/{SAMPLE_KEY}", json=SAMPLE_DOC, timeout=10)
    return SAMPLE_KEY


def riak_read():
    """Read a document by its key."""
    s = riak_session()
    r = s.get(f"{RIAK_URL}/buckets/{RIAK_BUCKET}/keys/{EXISTING_KEY}", timeout=10)
    if r.status_code == 200:
        return r.json().get("title")
    return None


def riak_update():
    """Update a document (read-modify-write)."""
    s = riak_session()
    # Read
    r = s.get(f"{RIAK_URL}/buckets/{RIAK_BUCKET}/keys/{EXISTING_KEY}", timeout=10)
    doc = r.json()
    # Modify
    doc["average_rating"] = 4.99
    # Write back
    s.put(f"{RIAK_URL}/buckets/{RIAK_BUCKET}/keys/{EXISTING_KEY}", json=doc, timeout=10)
    return True


def riak_delete():
    """Delete the test document."""
    s = riak_session()
    # Ensure it exists
    s.put(f"{RIAK_URL}/buckets/{RIAK_BUCKET}/keys/{SAMPLE_KEY}", json=SAMPLE_DOC, timeout=10)
    # Delete it
    r = s.delete(f"{RIAK_URL}/buckets/{RIAK_BUCKET}/keys/{SAMPLE_KEY}", timeout=10)
    return r.status_code in (200, 204)


def riak_export():
    """Export all documents (list keys, then GET each)."""
    s = riak_session()
    # List all keys
    r = s.get(
        f"{RIAK_URL}/buckets/{RIAK_BUCKET}/keys",
        params={"keys": "true"},
        headers={"Accept": "application/json"},
        timeout=60,
    )
    keys = r.json().get("keys", [])

    # Fetch all docs
    items = []
    for key in keys:
        r = s.get(f"{RIAK_URL}/buckets/{RIAK_BUCKET}/keys/{key}", timeout=10)
        if r.status_code == 200:
            items.append(r.json())

    # Save to file
    export_path = os.path.join(EXPORT_DIR, "riak_export.json")
    with open(export_path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    return len(items)


# ─── Main Benchmark ──────────────────────────────────────────────────────────

def print_result(label, dynamo_res, riak_res):
    """Pretty-print a single operation result."""
    dt = dynamo_res["avg_time"]
    rt = riak_res["avg_time"]
    winner_t = "DynamoDB" if dt < rt else "Riak"

    dr = dynamo_res["avg_ram"]
    rr = riak_res["avg_ram"]
    winner_r = "DynamoDB" if dr < rr else "Riak"

    dc = dynamo_res["avg_cpu"]
    rc = riak_res["avg_cpu"]
    winner_c = "DynamoDB" if dc < rc else "Riak"

    print(f"\n{'─' * 60}")
    print(f"  {label}")
    print(f"{'─' * 60}")
    print(f"  {'Metric':<20} {'DynamoDB':>12} {'Riak':>12} {'Winner':>12}")
    print(f"  {'Time (ms)':<20} {dt*1000:>12.1f} {rt*1000:>12.1f} {winner_t:>12}")
    print(f"  {'RAM (MB)':<20} {dr:>12.2f} {rr:>12.2f} {winner_r:>12}")
    print(f"  {'CPU (%)':<20} {dc:>12.1f} {rc:>12.1f} {winner_c:>12}")
    print(f"  DynamoDB result: {dynamo_res['result']}")
    print(f"  Riak result:     {riak_res['result']}")


def main():
    print("=" * 60)
    print("  BENCHMARK : DynamoDB Local vs Riak KV")
    print("  Dataset : Google Books — 6810 livres (clé-valeur)")
    print(f"  Runs per operation : {RUNS}")
    print("=" * 60)

    # Load dataset
    print(f"\nChargement du dataset : {KV_DATASET_PATH}")
    with open(KV_DATASET_PATH, encoding="utf-8") as f:
        kv_data = json.load(f)
    print(f"  {len(kv_data)} paires clé-valeur chargées.\n")

    all_results = {}

    # ── 1. Import ────────────────────────────────────────────
    print("▶ 1/6 Import (6810 documents)…")
    d_import = run_benchmark("DynamoDB Import", dynamo_import, kv_data, runs=3)
    r_import = run_benchmark("Riak Import", riak_import, kv_data, runs=3)
    print_result("1. IMPORT (6810 docs)", d_import, r_import)
    all_results["import"] = {"dynamodb": d_import, "riak": r_import}

    # ── 2. Create ────────────────────────────────────────────
    print("\n▶ 2/6 Create (1 document)…")
    d_create = run_benchmark("DynamoDB Create", dynamo_create)
    r_create = run_benchmark("Riak Create", riak_create)
    print_result("2. CREATE (1 doc)", d_create, r_create)
    all_results["create"] = {"dynamodb": d_create, "riak": r_create}

    # ── 3. Read ──────────────────────────────────────────────
    print("\n▶ 3/6 Read (1 document par clé)…")
    d_read = run_benchmark("DynamoDB Read", dynamo_read)
    r_read = run_benchmark("Riak Read", riak_read)
    print_result("3. READ (1 doc by key)", d_read, r_read)
    all_results["read"] = {"dynamodb": d_read, "riak": r_read}

    # ── 4. Update ────────────────────────────────────────────
    print("\n▶ 4/6 Update (1 document)…")
    d_update = run_benchmark("DynamoDB Update", dynamo_update)
    r_update = run_benchmark("Riak Update", riak_update)
    print_result("4. UPDATE (1 doc)", d_update, r_update)
    all_results["update"] = {"dynamodb": d_update, "riak": r_update}

    # ── 5. Delete ────────────────────────────────────────────
    print("\n▶ 5/6 Delete (1 document)…")
    d_delete = run_benchmark("DynamoDB Delete", dynamo_delete)
    r_delete = run_benchmark("Riak Delete", riak_delete)
    print_result("5. DELETE (1 doc)", d_delete, r_delete)
    all_results["delete"] = {"dynamodb": d_delete, "riak": r_delete}

    # ── 6. Export ────────────────────────────────────────────
    print("\n▶ 6/6 Export (tous les documents)…")
    d_export = run_benchmark("DynamoDB Export", dynamo_export, runs=3)
    r_export = run_benchmark("Riak Export", riak_export, runs=3)
    print_result("6. EXPORT (all docs)", d_export, r_export)
    all_results["export"] = {"dynamodb": d_export, "riak": r_export}

    # ── Summary ──────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  RÉSUMÉ — Temps d'exécution moyen")
    print("=" * 60)
    print(f"  {'Opération':<15} {'DynamoDB (ms)':>15} {'Riak (ms)':>15} {'Gagnant':>12}")
    print(f"  {'─' * 57}")

    dynamo_wins = 0
    riak_wins = 0
    for op in ["import", "create", "read", "update", "delete", "export"]:
        dt = all_results[op]["dynamodb"]["avg_time"] * 1000
        rt = all_results[op]["riak"]["avg_time"] * 1000
        winner = "DynamoDB" if dt < rt else "Riak"
        if winner == "DynamoDB":
            dynamo_wins += 1
        else:
            riak_wins += 1
        print(f"  {op.upper():<15} {dt:>15.1f} {rt:>15.1f} {winner:>12}")

    print(f"\n  🏆 DynamoDB : {dynamo_wins}/6 victoires")
    print(f"  🏆 Riak     : {riak_wins}/6 victoires")

    # ── Save results ─────────────────────────────────────────
    # Clean results for JSON serialization (remove non-serializable)
    json_results = {}
    for op, data in all_results.items():
        json_results[op] = {}
        for db_name, res in data.items():
            json_results[op][db_name] = {
                "avg_time_ms": res["avg_time"] * 1000,
                "avg_ram_mb": res["avg_ram"],
                "avg_cpu_pct": res["avg_cpu"],
                "times_ms": [t * 1000 for t in res["times"]],
                "result": str(res["result"]),
            }

    results_path = os.path.join(RESULTS_DIR, "benchmark_results_dynamo_riak.json")
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(json_results, f, ensure_ascii=False, indent=2)
    print(f"\n  Résultats sauvegardés : {results_path}")

    print("\n" + "=" * 60)
    print("  BENCHMARK TERMINÉ")
    print("=" * 60)


if __name__ == "__main__":
    main()
