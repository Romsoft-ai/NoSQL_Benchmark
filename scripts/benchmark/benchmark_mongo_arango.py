#!/usr/bin/env python3
"""
Benchmark comparatif : MongoDB vs ArangoDB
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

# ─── Configuration ───────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATASET_PATH = os.path.join(BASE_DIR, "datasets", "google_books", "books.json")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

RUNS = 5  # Number of runs per operation for averaging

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
    # Deep copy to avoid insert_many adding _id in-place (pollutes shared list)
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
    # Remove if exists (cleanup from previous run)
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
    # Make sure the doc exists first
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


# ─── ArangoDB Operations ────────────────────────────────────────────────────

def arango_connect():
    from arango import ArangoClient
    client = ArangoClient(hosts="http://localhost:8529")
    sys_db = client.db("_system", username="root", password="arangopass")
    if "google_books" not in sys_db.databases():
        sys_db.create_database("google_books")
    db = client.db("google_books", username="root", password="arangopass")
    return client, db


def arango_import(books):
    """Drop & reimport all books."""
    _, db = arango_connect()
    if db.has_collection("books"):
        db.delete_collection("books")
    collection = db.create_collection("books")
    # Strip any MongoDB _id fields that may have leaked into the dicts
    clean_books = [{k: v for k, v in doc.items() if k != "_id"} for doc in books]
    collection.import_bulk(clean_books)
    count = collection.count()
    return count


def arango_create():
    """Insert a single new document."""
    _, db = arango_connect()
    collection = db.collection("books")
    # Cleanup from previous run
    aql = "FOR doc IN books FILTER doc.isbn13 == @isbn RETURN doc"
    cursor = db.aql.execute(aql, bind_vars={"isbn": SAMPLE_DOC["isbn13"]})
    for doc in cursor:
        collection.delete(doc)
    result = collection.insert(SAMPLE_DOC.copy())
    return result["_key"]


def arango_read():
    """Read a document by title using AQL."""
    _, db = arango_connect()
    aql = "FOR doc IN books FILTER doc.title == @title LIMIT 1 RETURN doc"
    cursor = db.aql.execute(aql, bind_vars={"title": "Gilead"})
    docs = list(cursor)
    return docs[0]["title"] if docs else None


def arango_update():
    """Update a document's rating using AQL."""
    _, db = arango_connect()
    aql = """
    FOR doc IN books
        FILTER doc.title == @title
        LIMIT 1
        UPDATE doc WITH { average_rating: @rating } IN books
        RETURN NEW
    """
    cursor = db.aql.execute(aql, bind_vars={"title": "Gilead", "rating": 4.99})
    docs = list(cursor)
    return len(docs)


def arango_delete():
    """Delete the benchmark test document."""
    _, db = arango_connect()
    collection = db.collection("books")
    # Make sure the doc exists first
    aql = "FOR doc IN books FILTER doc.isbn13 == @isbn RETURN doc"
    cursor = db.aql.execute(aql, bind_vars={"isbn": SAMPLE_DOC["isbn13"]})
    docs = list(cursor)
    if not docs:
        collection.insert(SAMPLE_DOC.copy())
    aql_del = """
    FOR doc IN books
        FILTER doc.isbn13 == @isbn
        REMOVE doc IN books
        RETURN OLD
    """
    cursor = db.aql.execute(aql_del, bind_vars={"isbn": SAMPLE_DOC["isbn13"]})
    removed = list(cursor)
    return len(removed)


def arango_export():
    """Export all documents to JSON."""
    _, db = arango_connect()
    aql = "FOR doc IN books RETURN UNSET(doc, '_id', '_key', '_rev')"
    cursor = db.aql.execute(aql, batch_size=1000)
    docs = list(cursor)
    export_path = os.path.join(EXPORT_DIR, "arangodb_export.json")
    with open(export_path, "w", encoding="utf-8") as f:
        json.dump(docs, f, ensure_ascii=False)
    return len(docs)


# ─── Main Benchmark Runner ──────────────────────────────────────────────────

def format_time(seconds):
    if seconds < 0.001:
        return f"{seconds*1_000_000:.1f} µs"
    elif seconds < 1:
        return f"{seconds*1000:.2f} ms"
    else:
        return f"{seconds:.3f} s"


def format_ram(mb):
    if mb < 1:
        return f"{mb*1024:.1f} KB"
    return f"{mb:.2f} MB"


def format_cpu(pct):
    return f"{pct:.1f}%"


def determine_winner(m_val, a_val, lower_is_better=True):
    """Return 'MongoDB', 'ArangoDB', or 'Égalité'."""
    if lower_is_better:
        if m_val < a_val:
            return "MongoDB ✅"
        elif a_val < m_val:
            return "ArangoDB ✅"
    else:
        if m_val > a_val:
            return "MongoDB ✅"
        elif a_val > m_val:
            return "ArangoDB ✅"
    return "Égalité"


def main():
    # Load dataset
    print("=" * 70)
    print("  BENCHMARK : MongoDB vs ArangoDB (Google Books - 6810 documents)")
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
    r_arango = run_benchmark("ArangoDB Import", arango_import, books, runs=RUNS)
    results["Import"] = (r_mongo, r_arango)

    print(f"  MongoDB  : {format_time(r_mongo['avg_time'])} | RAM: {format_ram(r_mongo['avg_ram'])} | CPU: {format_cpu(r_mongo['avg_cpu'])}")
    print(f"  ArangoDB : {format_time(r_arango['avg_time'])} | RAM: {format_ram(r_arango['avg_ram'])} | CPU: {format_cpu(r_arango['avg_cpu'])}")
    print()

    # ── 2. Create ────────────────────────────────────────────────────────
    print("━" * 50)
    print("2️⃣  CREATE (insertion d'un document)")
    print("━" * 50)

    r_mongo = run_benchmark("MongoDB Create", mongodb_create, runs=RUNS)
    r_arango = run_benchmark("ArangoDB Create", arango_create, runs=RUNS)
    results["Create"] = (r_mongo, r_arango)

    print(f"  MongoDB  : {format_time(r_mongo['avg_time'])} | RAM: {format_ram(r_mongo['avg_ram'])} | CPU: {format_cpu(r_mongo['avg_cpu'])}")
    print(f"  ArangoDB : {format_time(r_arango['avg_time'])} | RAM: {format_ram(r_arango['avg_ram'])} | CPU: {format_cpu(r_arango['avg_cpu'])}")
    print()

    # ── 3. Read ──────────────────────────────────────────────────────────
    print("━" * 50)
    print("3️⃣  READ (lecture d'un document par titre)")
    print("━" * 50)

    r_mongo = run_benchmark("MongoDB Read", mongodb_read, runs=RUNS)
    r_arango = run_benchmark("ArangoDB Read", arango_read, runs=RUNS)
    results["Read"] = (r_mongo, r_arango)

    print(f"  MongoDB  : {format_time(r_mongo['avg_time'])} | RAM: {format_ram(r_mongo['avg_ram'])} | CPU: {format_cpu(r_mongo['avg_cpu'])}")
    print(f"  ArangoDB : {format_time(r_arango['avg_time'])} | RAM: {format_ram(r_arango['avg_ram'])} | CPU: {format_cpu(r_arango['avg_cpu'])}")
    print()

    # ── 4. Update ────────────────────────────────────────────────────────
    print("━" * 50)
    print("4️⃣  UPDATE (modification d'un document)")
    print("━" * 50)

    r_mongo = run_benchmark("MongoDB Update", mongodb_update, runs=RUNS)
    r_arango = run_benchmark("ArangoDB Update", arango_update, runs=RUNS)
    results["Update"] = (r_mongo, r_arango)

    print(f"  MongoDB  : {format_time(r_mongo['avg_time'])} | RAM: {format_ram(r_mongo['avg_ram'])} | CPU: {format_cpu(r_mongo['avg_cpu'])}")
    print(f"  ArangoDB : {format_time(r_arango['avg_time'])} | RAM: {format_ram(r_arango['avg_ram'])} | CPU: {format_cpu(r_arango['avg_cpu'])}")
    print()

    # ── 5. Delete ────────────────────────────────────────────────────────
    print("━" * 50)
    print("5️⃣  DELETE (suppression d'un document)")
    print("━" * 50)

    r_mongo = run_benchmark("MongoDB Delete", mongodb_delete, runs=RUNS)
    r_arango = run_benchmark("ArangoDB Delete", arango_delete, runs=RUNS)
    results["Delete"] = (r_mongo, r_arango)

    print(f"  MongoDB  : {format_time(r_mongo['avg_time'])} | RAM: {format_ram(r_mongo['avg_ram'])} | CPU: {format_cpu(r_mongo['avg_cpu'])}")
    print(f"  ArangoDB : {format_time(r_arango['avg_time'])} | RAM: {format_ram(r_arango['avg_ram'])} | CPU: {format_cpu(r_arango['avg_cpu'])}")
    print()

    # ── 6. Export ────────────────────────────────────────────────────────
    print("━" * 50)
    print("6️⃣  EXPORT (exportation de tous les documents)")
    print("━" * 50)

    r_mongo = run_benchmark("MongoDB Export", mongodb_export, runs=RUNS)
    r_arango = run_benchmark("ArangoDB Export", arango_export, runs=RUNS)
    results["Export"] = (r_mongo, r_arango)

    print(f"  MongoDB  : {format_time(r_mongo['avg_time'])} | RAM: {format_ram(r_mongo['avg_ram'])} | CPU: {format_cpu(r_mongo['avg_cpu'])}")
    print(f"  ArangoDB : {format_time(r_arango['avg_time'])} | RAM: {format_ram(r_arango['avg_ram'])} | CPU: {format_cpu(r_arango['avg_cpu'])}")
    print()

    # ── Summary ──────────────────────────────────────────────────────────
    print("=" * 70)
    print("  TABLEAU RÉCAPITULATIF")
    print("=" * 70)
    print()
    header = f"{'Opération':<12} | {'MongoDB (temps)':<18} | {'ArangoDB (temps)':<18} | {'MongoDB (RAM)':<15} | {'ArangoDB (RAM)':<15} | {'MongoDB (CPU)':<15} | {'ArangoDB (CPU)':<15} | {'Gagnant (temps)':<18}"
    print(header)
    print("-" * len(header))

    for op_name, (rm, ra) in results.items():
        winner = determine_winner(rm["avg_time"], ra["avg_time"])
        print(f"{op_name:<12} | {format_time(rm['avg_time']):<18} | {format_time(ra['avg_time']):<18} | {format_ram(rm['avg_ram']):<15} | {format_ram(ra['avg_ram']):<15} | {format_cpu(rm['avg_cpu']):<15} | {format_cpu(ra['avg_cpu']):<15} | {winner:<18}")

    print()

    # ── Save raw results to JSON ─────────────────────────────────────────
    raw_results = {}
    for op_name, (rm, ra) in results.items():
        raw_results[op_name] = {
            "MongoDB": {
                "avg_time_s": rm["avg_time"],
                "avg_ram_mb": rm["avg_ram"],
                "avg_cpu_pct": rm["avg_cpu"],
                "all_times_s": rm["times"]
            },
            "ArangoDB": {
                "avg_time_s": ra["avg_time"],
                "avg_ram_mb": ra["avg_ram"],
                "avg_cpu_pct": ra["avg_cpu"],
                "all_times_s": ra["times"]
            }
        }

    results_path = os.path.join(BASE_DIR, "benchmark_results.json")
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(raw_results, f, indent=2, ensure_ascii=False)
    print(f"📊 Résultats bruts sauvegardés dans : {results_path}")

    # ── Generate Markdown snippet ────────────────────────────────────────
    print()
    print("=" * 70)
    print("  MARKDOWN (pour copier dans Rapport.md)")
    print("=" * 70)
    print()

    for op_name, (rm, ra) in results.items():
        winner_time = determine_winner(rm["avg_time"], ra["avg_time"])
        winner_ram = determine_winner(rm["avg_ram"], ra["avg_ram"])
        winner_cpu = determine_winner(rm["avg_cpu"], ra["avg_cpu"])

        print(f"#### {op_name}")
        print()
        print(f"| KPI | MongoDB | ArangoDB | Gagnant |")
        print(f"|-----|---------|----------|---------|")
        print(f"| Temps d'exécution | {format_time(rm['avg_time'])} | {format_time(ra['avg_time'])} | {winner_time} |")
        print(f"| RAM consommée | {format_ram(rm['avg_ram'])} | {format_ram(ra['avg_ram'])} | {winner_ram} |")
        print(f"| CPU consommé | {format_cpu(rm['avg_cpu'])} | {format_cpu(ra['avg_cpu'])} | {winner_cpu} |")
        print()


if __name__ == "__main__":
    main()
