#!/usr/bin/env python3
# Vérifier les bases et collections dans ArangoDB

from arango import ArangoClient

try:
    # Connexion au serveur
    client = ArangoClient(hosts='http://localhost:8529')
    sys_db = client.db('_system', username='root', password='arangopass')
    
    print("=" * 60)
    print("ARANGODB - VÉRIFICATION DES DONNÉES")
    print("=" * 60)
    
    # Lister les bases de données
    databases = sys_db.databases()
    print(f"\n✓ Bases de données disponibles ({len(databases)}):")
    for db_name in databases:
        print(f"  - {db_name}")
    
    # Vérifier la base google_books
    if 'google_books' in databases:
        print("\n✓ Base 'google_books' trouvée !")
        db = client.db('google_books', username='root', password='arangopass')
        
        # Lister les collections
        collections = db.collections()
        user_collections = [col for col in collections if not col['system']]
        
        print(f"\n✓ Collections utilisateur ({len(user_collections)}):")
        for col in user_collections:
            print(f"  - {col['name']}")
            
            # Vérifier le nombre de documents
            collection = db.collection(col['name'])
            doc_count = collection.count()
            print(f"    → {doc_count} documents")
    else:
        print("\n✗ Base 'google_books' NOT FOUND")
        print("  Les données n'ont pas été importées !")
    
    print("\n" + "=" * 60)
    
except Exception as e:
    print(f"✗ Erreur : {e}")
    import traceback
    traceback.print_exc()
