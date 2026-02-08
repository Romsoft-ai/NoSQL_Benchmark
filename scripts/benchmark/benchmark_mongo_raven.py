#!/usr/bin/env python3
"""
Benchmark comparatif : MongoDB vs RavenDB
Mesure du temps d'exécution, de la RAM et du CPU pour 6 opérations :
  1. Import (6810 documents)
  2. Create (insertion d'un document)
  3. Read (lecture d'un document)
  4. Update (modification d'un document)
  5. Delete (suppression d'un document)
  6. Export (exportation de tous les documents)
"""

import json
import copy
import time
import os
import psutil
import statistics
import requests

# ─── Configuration ───────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATASET_PATH = os.path.join(BASE_DIR, "datasets", "google_books", "books.json")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

RUNS = 5  # Number of runs per operation for averaging

RAVENDB_BASE = "http://localhost:8081"
RAVENDB_DB_URL = f"{RAVENDB_BASE}/databases/google_books"

# Sample document for Create operation
SAMPLE_DOC = {
    "isbn13": "9999999999999",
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
    "ratings_count": 1
}


# ─── Measurement Utility ─────────────────────────────────────────────────────

def measure(func, *args, **kwargs):
    """
    Execute func and measure execution time, RAM delta, and CPU usage.
    Returns: (result, time_seconds, ram_mb, cpu_percent)
    """
    process = psutil.Process(os.getpid())

    # Baseline measurements
    ram_before = process.memory_info().rss / (1024 * 1024)  # MB
    cpu_before = process.cpu_percent(interval=None)  # prime the counter

    start_time = time.perf_counter()
    result = func(*args, **kwargs)
    end_time = time.perf_counter()

    # Post measurements
    cpu_after = process.cpu_percent(interval=None)
    ram_after = process.memory_info().rss / (1024 * 1024)  # MB

    elapsed = end_time - start_time
    ram_used = max(ram_after - ram_before, 0.0)
    cpu_used = cpu_after

    return result, elapsed, ram_used, cpu_used


def run_benchmark(name, func, *args, runs=RUNS, **kwargs):
    """
    Run a benchmark multiple times and return average metrics.
    """
    times = []
    rams = []
    cpus = []

    for i in range(runs):
        result, elapsed, ram_used, cpu_used = measure(func, *args, **kwargs)
        times.append(elapsed)
        rams.append(ram_used)
        cpus.append(cpu_used)

    avg_time = statistics.mean(times)
    avg_ram = statistics.mean(rams)
    avg_cpu = statistics.mean(cpus)

    return {
        "name": name,
        "avg_time": avg_time,
        "avg_ram": avg_ram,
        "avg_cpu": avg_cpu,
        "times": times,
        "result": result
    }


# ─── MongoDB Operations ─────────────────────────────────────────────────────

def mongodb_connect():
    from pymongo import MongoClient
    client = MongoClient("mongodb://root:mongopass@localhost:27018/")
    return client


def mongodb_import(books):
    """Drop & reimport all books."""
    client = mongodb_connect()
    db = client["google_books"]
    db.drop_collection("books")
    collection = db["books"]
    books_copy = copy.deepcopy(books)
    collection.insert_many(books_copy)
    count = collection.count_documents({})
    client.close()
    return count


def mongodb_create():
    """Insert a single new document."""
    client = mongodb_connect()
    db = client["google_books"]
    collection = db["books"]
    collection.delete_many({"isbn13": SAMPLE_DOC["isbn13"]})
    result = collection.insert_one(SAMPLE_DOC.copy())
    client.close()
    return str(result.inserted_id)


def mongodb_read():
    """Read a document by title."""
    client = mongodb_connect()
    db = client["google_books"]
    collection = db["books"]
    doc = collection.find_one({"title": "Gilead"})
    client.close()
    return doc["title"] if doc else None


def mongodb_update():
    """Update a document's rating."""
    client = mongodb_connect()
    db = client["google_books"]
    collection = db["books"]
    result = collection.update_one(
        {"title": "Gilead"},
        {"$set": {"average_rating": 4.99}}
    )
    client.close()
    return result.modified_count


def mongodb_delete():
    """Delete the benchmark test document."""
    client = mongodb_connect()
    db = client["google_books"]
    collection = db["books"]
    if not collection.find_one({"isbn13": SAMPLE_DOC["isbn13"]}):
        collection.insert_one(SAMPLE_DOC.copy())
    result = collection.delete_one({"isbn13": SAMPLE_DOC["isbn13"]})
    client.close()
    return result.deleted_count


def mongodb_export():
    """Export all documents to JSON."""
    client = mongodb_connect()
    db = client["google_books"]
    collection = db["books"]
    docs = list(collection.find({}, {"_id": 0}))
    export_path = os.path.join(EXPORT_DIR, "mongodb_export.json")
    with open(export_path, "w", encoding="utf-8") as f:
        json.dump(docs, f, ensure_ascii=False, default=str)
    client.close()
    return len(docs)


# ─── RavenDB Operations ─────────────────────────────────────────────────────

def ravendb_ensure_db():
    """Create the google_books database if it doesn't exist."""
    try:
        requests.put(
            f"{RAVENDB_BASE}/admin/databases",
            json={"DatabaseName": "google_books", "Settings": {}}
        )
    except Exception:
        pass


def ravendb_wait_for_operation(op_id, timeout=30):
    """Wait for an async RavenDB operation to complete."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            resp = requests.get(f"{RAVENDB_DB_URL}/operations/state?id={op_id}")
            if resp.status_code == 200:
                data = resp.json()
                if data.get("Status") == "Completed":
                    return True
                if data.get("Status") == "Faulted":
                    return False
        except Exception:
            pass
        time.sleep(0.1)
    return False


def ravendb_import(books):
    """Delete all docs & reimport all books via bulk_docs API."""
    ravendb_ensure_db()

    # Delete all existing documents
    resp = requests.delete(
        f"{RAVENDB_DB_URL}/queries",
        json={"Query": "from @all_docs"},
        headers={"Content-Type": "application/json"}
    )
    if resp.status_code == 200:
        op_id = resp.json().get("OperationId")
        if op_id is not None:
            ravendb_wait_for_operation(op_id)

    # Import in batches of 500
    batch_size = 500
    inserted = 0
    for i in range(0, len(books), batch_size):
        batch = books[i:i + batch_size]
        commands = []
        for idx, book in enumerate(batch):
            commands.append({
                "Id": f"books/{i + idx + 1}",
                "Document": book,
                "Type": "PUT",
                "ChangeVector": None
            })
        resp = requests.post(
            f"{RAVENDB_DB_URL}/bulk_docs",
            json={"Commands": commands},
            headers={"Content-Type": "application/json"}
        )
        if resp.status_code in [200, 201]:
            inserted += len(batch)

    return inserted


def ravendb_create():
    """Insert a single new document via PUT."""
    # Cleanup from previous run
    requests.delete(
        f"{RAVENDB_DB_URL}/docs?id=books/benchmark-test",
    )
    resp = requests.put(
        f"{RAVENDB_DB_URL}/docs?id=books/benchmark-test",
        json=SAMPLE_DOC,
        headers={"Content-Type": "application/json"}
    )
    return resp.json().get("Id", "") if resp.status_code in [200, 201] else None


def ravendb_read():
    """Read a document by title using RQL query."""
    resp = requests.post(
        f"{RAVENDB_DB_URL}/queries",
        json={"Query": 'from @all_docs where title = "Gilead"'},
        headers={"Content-Type": "application/json"}
    )
    if resp.status_code == 200:
        data = resp.json()
        results = data.get("Results", [])
        if results:
            return results[0].get("title")
    return None


def ravendb_update():
    """Update a document's rating via PATCH."""
    resp = requests.patch(
        f"{RAVENDB_DB_URL}/docs?id=books/1",
        json={"Patch": {"Script": "this.average_rating = 4.99;"}},
        headers={"Content-Type": "application/json"}
    )
    if resp.status_code == 200:
        return 1
    return 0


def ravendb_delete():
    """Delete the benchmark test document."""
    # Make sure the doc exists first
    resp = requests.get(f"{RAVENDB_DB_URL}/docs?id=books/benchmark-test")
    if resp.status_code != 200 or not resp.json().get("Results"):
        requests.put(
            f"{RAVENDB_DB_URL}/docs?id=books/benchmark-test",
            json=SAMPLE_DOC,
            headers={"Content-Type": "application/json"}
        )
    requests.delete(f"{RAVENDB_DB_URL}/docs?id=books/benchmark-test")
    return 1


def ravendb_export():
    """Export all documents to JSON via paginated RQL queries."""
    all_docs = []
    page_size = 1024
    start = 0
    while True:
        resp = requests.post(
            f"{RAVENDB_DB_URL}/queries",
            json={
                "Query": "from @all_docs",
                "Start": start,
                "PageSize": page_size
            },
            headers={"Content-Type": "application/json"}
        )
        if resp.status_code != 200:
            break
        data = resp.json()
        results = data.get("Results", [])
        if not results:
            break
        for doc in results:
            doc.pop("@metadata", None)
        all_docs.extend(results)
        start += len(results)
        if len(results) < page_size:
            break

    export_path = os.path.join(EXPORT_DIR, "ravendb_export.json")
    with open(export_path, "w", encoding="utf-8") as f:
        json.dump(all_docs, f, ensure_ascii=False)
    return len(all_docs)


# ─── Main Benchmark Runner ──────────────────────────────────────────────────

def format_time(seconds):
    if seconds < 0.001:
        return f"{seconds * 1_000_000:.1f} µs"
    elif seconds < 1:
        return f"{seconds * 1000:.2f} ms"
    else:
        return f"{seconds:.3f} s"


def format_ram(mb):
    if mb < 1:
        return f"{mb * 1024:.1f} KB"
    return f"{mb:.2f} MB"


def format_cpu(pct):
    return f"{pct:.1f}%"


def determine_winner(m_val, r_val, lower_is_better=True):
    """Return 'MongoDB', 'RavenDB', or 'Égalité'."""
    if lower_is_better:
        if m_val < r_val:
            return "MongoDB ✅"
        elif r_val < m_val:
            return "RavenDB ✅"
    else:
        if m_val > r_val:
            return "MongoDB ✅"
        elif r_val > m_val:
            return "RavenDB ✅"
    return "Égalité"


def main():
    print("=" * 70)
    print("  BENCHMARK : MongoDB vs RavenDB (Google Books - 6810 documents)")
    print("=" * 70)
    print()

    with open(DATASET_PATH, encoding="utf-8") as f:
        books = json.load(f)
    print(f"📚 Dataset chargé : {len(books)} documents")
    print(f"🔄 Nombre de runs par opération : {RUNS}")
    print()

    results = {}

    # ── 1. Import ────────────────────────────────────────────────────────
    print("━" * 50)
    print("1️⃣  IMPORT (6810 documents)")
    print("━" * 50)

    r_mongo = run_benchmark("MongoDB Import", mongodb_import, books, runs=RUNS)
    r_raven = run_benchmark("RavenDB Import", ravendb_import, books, runs=RUNS)
    results["Import"] = (r_mongo, r_raven)

    print(f"  MongoDB  : {format_time(r_mongo['avg_time'])} | RAM: {format_ram(r_mongo['avg_ram'])} | CPU: {format_cpu(r_mongo['avg_cpu'])}")
    print(f"  RavenDB  : {format_time(r_raven['avg_time'])} | RAM: {format_ram(r_raven['avg_ram'])} | CPU: {format_cpu(r_raven['avg_cpu'])}")
    print()

    # ── 2. Create ────────────────────────────────────────────────────────
    print("━" * 50)
    print("2️⃣  CREATE (insertion d'un document)")
    print("━" * 50)

    r_mongo = run_benchmark("MongoDB Create", mongodb_create, runs=RUNS)
    r_raven = run_benchmark("RavenDB Create", ravendb_create, runs=RUNS)
    results["Create"] = (r_mongo, r_raven)

    print(f"  MongoDB  : {format_time(r_mongo['avg_time'])} | RAM: {format_ram(r_mongo['avg_ram'])} | CPU: {format_cpu(r_mongo['avg_cpu'])}")
    print(f"  RavenDB  : {format_time(r_raven['avg_time'])} | RAM: {format_ram(r_raven['avg_ram'])} | CPU: {format_cpu(r_raven['avg_cpu'])}")
    print()

    # ── 3. Read ──────────────────────────────────────────────────────────
    print("━" * 50)
    print("3️⃣  READ (lecture d'un document par titre)")
    print("━" * 50)

    r_mongo = run_benchmark("MongoDB Read", mongodb_read, runs=RUNS)
    r_raven = run_benchmark("RavenDB Read", ravendb_read, runs=RUNS)
    results["Read"] = (r_mongo, r_raven)

    print(f"  MongoDB  : {format_time(r_mongo['avg_time'])} | RAM: {format_ram(r_mongo['avg_ram'])} | CPU: {format_cpu(r_mongo['avg_cpu'])}")
    print(f"  RavenDB  : {format_time(r_raven['avg_time'])} | RAM: {format_ram(r_raven['avg_ram'])} | CPU: {format_cpu(r_raven['avg_cpu'])}")
    print()

    # ── 4. Update ────────────────────────────────────────────────────────
    print("━" * 50)
    print("4️⃣  UPDATE (modification d'un document)")
    print("━" * 50)

    r_mongo = run_benchmark("MongoDB Update", mongodb_update, runs=RUNS)
    r_raven = run_benchmark("RavenDB Update", ravendb_update, runs=RUNS)
    results["Update"] = (r_mongo, r_raven)

    print(f"  MongoDB  : {format_time(r_mongo['avg_time'])} | RAM: {format_ram(r_mongo['avg_ram'])} | CPU: {format_cpu(r_mongo['avg_cpu'])}")
    print(f"  RavenDB  : {format_time(r_raven['avg_time'])} | RAM: {format_ram(r_raven['avg_ram'])} | CPU: {format_cpu(r_raven['avg_cpu'])}")
    print()

    # ── 5. Delete ────────────────────────────────────────────────────────
    print("━" * 50)
    print("5️⃣  DELETE (suppression d'un document)")
    print("━" * 50)

    r_mongo = run_benchmark("MongoDB Delete", mongodb_delete, runs=RUNS)
    r_raven = run_benchmark("RavenDB Delete", ravendb_delete, runs=RUNS)
    results["Delete"] = (r_mongo, r_raven)

    print(f"  MongoDB  : {format_time(r_mongo['avg_time'])} | RAM: {format_ram(r_mongo['avg_ram'])} | CPU: {format_cpu(r_mongo['avg_cpu'])}")
    print(f"  RavenDB  : {format_time(r_raven['avg_time'])} | RAM: {format_ram(r_raven['avg_ram'])} | CPU: {format_cpu(r_raven['avg_cpu'])}")
    print()

    # ── 6. Export ────────────────────────────────────────────────────────
    print("━" * 50)
    print("6️⃣  EXPORT (exportation de tous les documents)")
    print("━" * 50)

    r_mongo = run_benchmark("MongoDB Export", mongodb_export, runs=RUNS)
    r_raven = run_benchmark("RavenDB Export", ravendb_export, runs=RUNS)
    results["Export"] = (r_mongo, r_raven)

    print(f"  MongoDB  : {format_time(r_mongo['avg_time'])} | RAM: {format_ram(r_mongo['avg_ram'])} | CPU: {format_cpu(r_mongo['avg_cpu'])}")
    print(f"  RavenDB  : {format_time(r_raven['avg_time'])} | RAM: {format_ram(r_raven['avg_ram'])} | CPU: {format_cpu(r_raven['avg_cpu'])}")
    print()

    # ── Summary ──────────────────────────────────────────────────────────
    print("=" * 70)
    print("  TABLEAU RÉCAPITULATIF")
    print("=" * 70)
    print()
    header = f"{'Opération':<12} | {'MongoDB (temps)':<18} | {'RavenDB (temps)':<18} | {'MongoDB (RAM)':<15} | {'RavenDB (RAM)':<15} | {'MongoDB (CPU)':<15} | {'RavenDB (CPU)':<15} | {'Gagnant (temps)':<18}"
    print(header)
    print("-" * len(header))

    for op_name, (rm, rr) in results.items():
        winner = determine_winner(rm["avg_time"], rr["avg_time"])
        print(f"{op_name:<12} | {format_time(rm['avg_time']):<18} | {format_time(rr['avg_time']):<18} | {format_ram(rm['avg_ram']):<15} | {format_ram(rr['avg_ram']):<15} | {format_cpu(rm['avg_cpu']):<15} | {format_cpu(rr['avg_cpu']):<15} | {winner:<18}")

    print()

    # ── Save raw results to JSON ─────────────────────────────────────────
    raw_results = {}
    for op_name, (rm, rr) in results.items():
        raw_results[op_name] = {
            "MongoDB": {
                "avg_time_s": rm["avg_time"],
                "avg_ram_mb": rm["avg_ram"],
                "avg_cpu_pct": rm["avg_cpu"],
                "all_times_s": rm["times"]
            },
            "RavenDB": {
                "avg_time_s": rr["avg_time"],
                "avg_ram_mb": rr["avg_ram"],
                "avg_cpu_pct": rr["avg_cpu"],
                "all_times_s": rr["times"]
            }
        }

    results_path = os.path.join(BASE_DIR, "benchmark_results_mongo_raven.json")
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(raw_results, f, indent=2, ensure_ascii=False)
    print(f"📊 Résultats bruts sauvegardés dans : {results_path}")

    # ── Generate Markdown snippet ────────────────────────────────────────
    print()
    print("=" * 70)
    print("  MARKDOWN (pour copier dans Rapport.md)")
    print("=" * 70)
    print()

    for op_name, (rm, rr) in results.items():
        winner_time = determine_winner(rm["avg_time"], rr["avg_time"])
        winner_ram = determine_winner(rm["avg_ram"], rr["avg_ram"])
        winner_cpu = determine_winner(rm["avg_cpu"], rr["avg_cpu"])

        print(f"#### {op_name}")
        print()
        print(f"| KPI | MongoDB | RavenDB | Gagnant |")
        print(f"|-----|---------|---------|---------|")
        print(f"| Temps d'exécution | {format_time(rm['avg_time'])} | {format_time(rr['avg_time'])} | {winner_time} |")
        print(f"| RAM consommée | {format_ram(rm['avg_ram'])} | {format_ram(rr['avg_ram'])} | {winner_ram} |")
        print(f"| CPU consommé | {format_cpu(rm['avg_cpu'])} | {format_cpu(rr['avg_cpu'])} | {winner_cpu} |")
        print()


if __name__ == "__main__":
    main()
