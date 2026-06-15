#!/usr/bin/env python3
import csv
import sys
from pymongo import MongoClient

csv.field_size_limit(sys.maxsize)
 
client = MongoClient("mongodb://localhost:27017/")
db = client["cskg_db"]

def refresh_neighbor_counts():
    print("Computing unique neighbor counts...")
    db.neighbor_counts.drop()
    pipeline = [
        {"$project": {"_id": 0, "pairs": [{"n": "$s", "nb": "$t"}, {"n": "$t", "nb": "$s"}]}},
        {"$unwind": "$pairs"},
        {"$group": {"_id": {"n": "$pairs.n", "nb": "$pairs.nb"}}},
        {"$group": {"_id": "$_id.n", "count": {"$sum": 1}}},
        {"$out": "neighbor_counts"},
    ]
    db.edges.aggregate(pipeline, allowDiskUse=True)
    db.neighbor_counts.create_index("count")

def import_cskg(FILE_PATH="cskg.tsv"):
    print("Preparing database...")
    db.nodes.drop()
    db.edges.drop()
    db.neighbor_counts.drop()

    print("Creating indexes...")
    db.edges.create_index("s") # Index on source node
    db.edges.create_index("t") # Index on target node
    db.edges.create_index([("s", 1), ("r", 1)])
    db.edges.create_index([("t", 1), ("r", 1)])
    db.edges.create_index([("r", 1), ("t", 1)])
    db.nodes.create_index("degree")
    db.nodes.create_index("in_degree")
    db.nodes.create_index("out_degree")
    
    nodes_map = {} 
    edges_to_insert = []
    
    print(f"Reading {FILE_PATH} and determining canonical labels...")
    try:
        with open(FILE_PATH, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)
            
            for i, row in enumerate(reader):
                node1_id, node1_label = row['node1'], row['node1;label']
                node2_id, node2_label = row['node2'], row['node2;label']

                for nid, label in [(node1_id, node1_label), (node2_id, node2_label)]:
                    if nid not in nodes_map:
                        nodes_map[nid] = {"l": label if label else nid, "in_degree": 0, "out_degree": 0, "degree": 0}
                    elif label and len(label) < len(nodes_map[nid]["l"]):
                        nodes_map[nid]["l"] = label

                nodes_map[node1_id]["out_degree"] += 1
                nodes_map[node1_id]["degree"] += 1
                nodes_map[node2_id]["in_degree"] += 1
                nodes_map[node2_id]["degree"] += 1

                #Edge Preparation
                edges_to_insert.append({
                    "s": node1_id,
                    "t": node2_id,
                    "r": row['relation'],
                    "sent": row['sentence']
                })

                #Batch Insert Logic
                if len(edges_to_insert) >= 50000:
                    db.edges.insert_many(edges_to_insert)
                    edges_to_insert = []
                    print(f"Imported {i + 1} edges...")

        if edges_to_insert:
            db.edges.insert_many(edges_to_insert)
            print("Finished importing edges.")

        #Node Insertion
        print(f"Populating Nodes collection with {len(nodes_map)} unique nodes...")
        node_docs = [{"_id": k, **v} for k, v in nodes_map.items()]
        
        chunk_size = 50000
        for i in range(0, len(node_docs), chunk_size):
            db.nodes.insert_many(node_docs[i:i + chunk_size])

        refresh_neighbor_counts()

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
    import_cskg(sys.argv[1] if len(sys.argv) > 1 else "cskg.tsv")
