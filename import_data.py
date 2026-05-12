#!/usr/bin/env python3
import csv
import sys
from pymongo import MongoClient

csv.field_size_limit(sys.maxsize)
 
client = MongoClient("mongodb://localhost:27017/")
db = client["cskg_db"]

def import_cskg(FILE_PATH="cskg.tsv"):
    print("Preparing database...")
    # 1. Clear existing collections to avoid duplicate key errors on subsequent imports
    db.nodes.drop()
    db.edges.drop()

    # 2. Create indexes for performance
    print("Creating indexes...")
    db.edges.create_index("s") # Index on source node
    db.edges.create_index("t") # Index on target node
    # Note: _id is indexed automatically in the 'nodes' collection
    
    nodes_map = {} 
    edges_to_insert = []
    
    print(f"Reading {FILE_PATH} and determining canonical labels...")
    try:
        with open(FILE_PATH, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)
            
            for i, row in enumerate(reader):
                # -- Canonical Label Logic --
                # We check both node1 and node2 in each row
                for node_id_key, label_key in [('node1', 'node1;label'), ('node2', 'node2;label')]:
                    nid = row[node_id_key]
                    label = row[label_key]
                    
                    if label: # If the row actually has a label string
                        # If we haven't seen this ID, or the new label is shorter, save it
                        if nid not in nodes_map or len(label) < len(nodes_map[nid]):
                            nodes_map[nid] = label
                    elif nid not in nodes_map:
                        # Fallback: if there's no label at all, just use the ID as the label
                        nodes_map[nid] = nid

                # -- Edge Preparation --
                # We only store IDs here to prevent massive data redundancy
                edges_to_insert.append({
                    "s": row['node1'],
                    "t": row['node2'],
                    "r": row['relation'],
                    "sent": row['sentence']
                })

                # -- Batch Insert Logic --
                # Insert in chunks of 50,000 to keep RAM usage low and speed high
                if len(edges_to_insert) >= 50000:
                    db.edges.insert_many(edges_to_insert)
                    edges_to_insert = []
                    print(f"Imported {i + 1} edges...")

        # Insert any remaining edges that didn't make up a full 50k chunk
        if edges_to_insert:
            db.edges.insert_many(edges_to_insert)
            print("Finished importing edges.")

        # -- Node Insertion --
        print(f"Populating Nodes collection with {len(nodes_map)} unique nodes...")
        # Convert our dictionary into MongoDB documents
        node_docs = [{"_id": k, "l": v} for k, v in nodes_map.items()]
        
        # Insert nodes in chunks to be safe
        chunk_size = 50000
        for i in range(0, len(node_docs), chunk_size):
            db.nodes.insert_many(node_docs[i:i + chunk_size])

        print("\n=== Import Complete! ===")
        print(f"Total Edges: {db.edges.count_documents({})}")
        print(f"Total Nodes: {db.nodes.count_documents({})}")

    except FileNotFoundError:
        print(f"Error: Could not find the file '{FILE_PATH}'.")
        print("Please ensure the TSV file is in the same directory as this script.")
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        sys.exit(1)

if __name__ == "__main__":
    import_cskg()