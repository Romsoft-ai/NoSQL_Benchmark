# Script de conversion CSV -> JSON pour Google Books
import csv
import json

input_csv = 'datasets/google_books/books.csv'
output_json = 'datasets/google_books/books.json'

data = []
with open(input_csv, newline='', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile)
    for row in reader:
        # Nettoyage optionnel : convertir les champs numériques
        for key in ['published_year', 'average_rating', 'num_pages', 'ratings_count']:
            if row[key] != '':
                try:
                    if '.' in row[key]:
                        row[key] = float(row[key])
                    else:
                        row[key] = int(row[key])
                except Exception:
                    pass
        data.append(row)

with open(output_json, 'w', encoding='utf-8') as jsonfile:
    json.dump(data, jsonfile, ensure_ascii=False, indent=2)

print(f"Conversion terminée : {len(data)} livres exportés dans {output_json}")
