#!/usr/bin/env python3
import sys
import csv
from pymongo import MongoClient
from collections import defaultdict
from import_data import import_cskg

# Use your existing connection logic
client = MongoClient("mongodb://localhost:27017/")
db = client["cskg_db"]

def is_initialized():
    # Check if the 'nodes' collection exists and has data
    return "nodes" in db.list_collection_names() and db.nodes.count_documents({}) > 0

def print_help():
    # Display usage for all tasks as required
    print("dbcli init [path/to/cskg.tsv]")
    print("dbcli 1 <node_id> - Find all successors")
    print("dbcli 2 <node_id> - Count all successors")
    print("dbcli 3 <node_id> - Find all predecessors")
    print("dbcli 4 <node_id> - Count all predecessors")
    print("dbcli 5 <node_id> - Find all neighbors")
    print("dbcli 6 <node_id> - Count all neighbors")
    print("dbcli 7 <node_id> - Find all grandchildren")
    print("dbcli 8 <node_id> - Find all grandparents")
    print("dbcli 9 - Count how many nodes there are")
    print("dbcli 10 - Count nodes which do not have any successors")
    print("dbcli 11 - Count nodes which do not have any predecessors")
    print("dbcli 12 - Find node(s) with the most neighbors")
    print("dbcli 13 - Count nodes with a single neighbor")
    print("dbcli 14 <old_node_id> <new_node_id> <new_node_label> - Rename a node")
    print("dbcli 15 <node_id> - Find all 'similar' nodes")
    print("dbcli 16 <node1_id> <node2_id> - Shortest path between two nodes")
    print("dbcli 17 <node_id> <distance> - Find distant synonyms")
    print("dbcli 18 <node_id> <distance> - Find distant antonyms")

def get_node_label(node_id):
    node = db.nodes.find_one({"_id": node_id})
    if node and "l" in node:
        return node["l"]
    return node_id

def print_nodes(node_ids):
    nodes = list(db.nodes.find({"_id": {"$in": list(node_ids)}}))
    label_map = {n["_id"]: n.get("l", n["_id"]) for n in nodes}
    for nid in node_ids:
        print(f"{nid} {label_map.get(nid, nid)}")

def task_1(args):
    successors = db.edges.distinct("t", {"s": args[0]})
    print_nodes(successors)

def task_2(args):
    print(len(db.edges.distinct("t", {"s": args[0]})))

def task_3(args):
    predecessors = db.edges.distinct("s", {"t": args[0]})
    print_nodes(predecessors)

def task_4(args):
    print(len(db.edges.distinct("s", {"t": args[0]})))

def task_5(args):
    succ = db.edges.distinct("t", {"s": args[0]})
    pred = db.edges.distinct("s", {"t": args[0]})
    print_nodes(set(succ).union(pred))

def task_6(args):
    succ = db.edges.distinct("t", {"s": args[0]})
    pred = db.edges.distinct("s", {"t": args[0]})
    print(len(set(succ).union(pred)))

def task_7(args):
    succ = db.edges.distinct("t", {"s": args[0]})
    grandchildren = db.edges.distinct("t", {"s": {"$in": succ}})
    print_nodes(grandchildren)

def task_8(args):
    pred = db.edges.distinct("s", {"t": args[0]})
    grandparents = db.edges.distinct("s", {"t": {"$in": pred}})
    print_nodes(grandparents)

def task_9(args):
    print(db.nodes.count_documents({}))

def task_10(args):
    pipeline = [{"$group": {"_id": "$s"}}, {"$count": "unique_s"}]
    result = list(db.edges.aggregate(pipeline))
    unique_s = result[0]["unique_s"] if result else 0
    print(db.nodes.count_documents({}) - unique_s)

def task_11(args):
    pipeline = [{"$group": {"_id": "$t"}}, {"$count": "unique_t"}]
    result = list(db.edges.aggregate(pipeline))
    unique_t = result[0]["unique_t"] if result else 0
    print(db.nodes.count_documents({}) - unique_t)

def get_neighbor_counts_pipeline():
    return [
        {
            "$project": {
                "u": {"$cond": [{"$lt": ["$s", "$t"]}, "$s", "$t"]},
                "v": {"$cond": [{"$lt": ["$s", "$t"]}, "$t", "$s"]}
            }
        },
        {"$group": {"_id": {"u": "$u", "v": "$v"}}},
        {
            "$project": {
                "nodes": {
                    "$cond": [
                        {"$eq": ["$_id.u", "$_id.v"]},
                        ["$_id.u"],
                        ["$_id.u", "$_id.v"]
                    ]
                }
            }
        },
        {"$unwind": "$nodes"},
        {"$group": {"_id": "$nodes", "count": {"$sum": 1}}}
    ]

def task_12(args):
    pipeline = get_neighbor_counts_pipeline()
    max_count = 0
    max_nodes = []
    for doc in db.edges.aggregate(pipeline, allowDiskUse=True):
        if doc["count"] > max_count:
            max_count = doc["count"]
            max_nodes = [doc["_id"]]
        elif doc["count"] == max_count:
            max_nodes.append(doc["_id"])
    print_nodes(max_nodes)

def task_13(args):
    pipeline = get_neighbor_counts_pipeline()
    pipeline.extend([{"$match": {"count": 1}}, {"$count": "single_neighbors"}])
    result = list(db.edges.aggregate(pipeline, allowDiskUse=True))
    print(result[0]["single_neighbors"] if result else 0)

def task_14(args):
    old_id, new_id, new_label = args[0], args[1], args[2]
    db.nodes.update_one({"_id": new_id}, {"$set": {"l": new_label}}, upsert=True)
    if old_id != new_id:
        db.nodes.delete_one({"_id": old_id})
    db.edges.update_many({"s": old_id}, {"$set": {"s": new_id}})
    db.edges.update_many({"t": old_id}, {"$set": {"t": new_id}})

def task_15(args):
    node_id = args[0]
    similar_nodes = set()
    
    parents_by_r = defaultdict(set)
    for edge in db.edges.find({"t": node_id}, {"s": 1, "r": 1}):
        parents_by_r[edge["r"]].add(edge["s"])
        
    for r, parents in parents_by_r.items():
        for edge in db.edges.find({"s": {"$in": list(parents)}, "r": r}, {"t": 1}):
            similar_nodes.add(edge["t"])

    children_by_r = defaultdict(set)
    for edge in db.edges.find({"s": node_id}, {"t": 1, "r": 1}):
        children_by_r[edge["r"]].add(edge["t"])
        
    for r, children in children_by_r.items():
        for edge in db.edges.find({"t": {"$in": list(children)}, "r": r}, {"s": 1}):
            similar_nodes.add(edge["s"])

    if node_id in similar_nodes:
        similar_nodes.remove(node_id)
    print_nodes(similar_nodes)

def expand_frontier(frontier, visited_this, visited_other):
    next_frontier = set()
    intersect_node = None
    frontier_list = list(frontier)
    chunk_size = 5000
    for i in range(0, len(frontier_list), chunk_size):
        chunk = frontier_list[i:i+chunk_size]
        edges = db.edges.find({
            "$or": [{"s": {"$in": chunk}}, {"t": {"$in": chunk}}]
        }, {"s": 1, "t": 1, "_id": 0})
        
        for edge in edges:
            s, t = edge["s"], edge["t"]
            u, v = (s, t) if s in chunk else (t, s)
                
            if v not in visited_this:
                visited_this[v] = u
                next_frontier.add(v)
                if v in visited_other:
                    intersect_node = v
                    break
        if intersect_node:
            break
    return next_frontier, intersect_node

def task_16(args):
    node1, node2 = args[0], args[1]
    if node1 == node2:
        print("Length: 0")
        print_nodes([node1])
        return

    visited1, visited2 = {node1: None}, {node2: None}
    frontier1, frontier2 = {node1}, {node2}
    intersect_node = None
    
    while frontier1 and frontier2:
        if len(frontier1) <= len(frontier2):
            frontier1, intersect_node = expand_frontier(frontier1, visited1, visited2)
            if intersect_node: break
        else:
            frontier2, intersect_node = expand_frontier(frontier2, visited2, visited1)
            if intersect_node: break

    if not intersect_node:
        print("No path found.")
        return

    path1, curr = [], intersect_node
    while curr is not None:
        path1.append(curr)
        curr = visited1[curr]
    path1.reverse() 
    
    path2, curr = [], visited2[intersect_node] 
    while curr is not None:
        path2.append(curr)
        curr = visited2[curr]
    
    full_path = path1 + path2
    print(f"Length: {len(full_path) - 1}")
    print_nodes(full_path)

def get_distant_syn_ant(node_id, target_distance):
    visited, signs = {node_id: 0}, {node_id: {1}}
    frontier, current_distance = [node_id], 0
    
    while frontier and current_distance < target_distance:
        next_frontier = []
        chunk_size = 5000
        new_visited = {}
        for i in range(0, len(frontier), chunk_size):
            chunk = frontier[i:i+chunk_size]
            edges = db.edges.find({
                "r": {"$in": ["/r/Synonym", "/r/Antonym"]},
                "$or": [{"s": {"$in": chunk}}, {"t": {"$in": chunk}}]
            }, {"s": 1, "t": 1, "r": 1, "_id": 0})
            
            for edge in edges:
                s, t, r = edge["s"], edge["t"], edge["r"]
                sign_mult = 1 if r == "/r/Synonym" else -1
                
                if s in chunk and t not in visited:
                    if t not in new_visited: new_visited[t] = set()
                    for s_u in signs[s]: new_visited[t].add(s_u * sign_mult)
                    
                if t in chunk and s not in visited:
                    if s not in new_visited: new_visited[s] = set()
                    for s_u in signs[t]: new_visited[s].add(s_u * sign_mult)
                    
        for v, v_signs in new_visited.items():
            visited[v] = current_distance + 1
            signs[v] = v_signs
            next_frontier.append(v)
            
        frontier = next_frontier
        current_distance += 1
        
    return visited, signs

def task_17(args):
    node_id, target_distance = args[0], int(args[1])
    if target_distance == 0:
        print_nodes([node_id])
        return
    visited, signs = get_distant_syn_ant(node_id, target_distance)
    result = [v for v, d in visited.items() if d == target_distance and 1 in signs[v]]
    print_nodes(result)

def task_18(args):
    node_id, target_distance = args[0], int(args[1])
    if target_distance == 0:
        return
    visited, signs = get_distant_syn_ant(node_id, target_distance)
    result = [v for v, d in visited.items() if d == target_distance and -1 in signs[v]]
    print_nodes(result)

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print_help()
        return

    command = sys.argv[1]

    # Handle Initialization
    if command == "init":
        file_path = sys.argv[2] if len(sys.argv) > 2 else "cskg.tsv"
        import_cskg(file_path)
        return

    # Check if DB is ready before queries
    if not is_initialized():
        print("Database is not initialized. Please run init first.")
        sys.exit(1)

    # Route Task Numbers
    tasks = {
        "1": task_1,
        "2": task_2,
        "3": task_3,
        "4": task_4,
        "5": task_5,
        "6": task_6,
        "7": task_7,
        "8": task_8,
        "9": task_9,
        "10": task_10,
        "11": task_11,
        "12": task_12,
        "13": task_13,
        "14": task_14,
        "15": task_15,
        "16": task_16,
        "17": task_17,
        "18": task_18
    }
    
    if command in tasks:
        try:
            tasks[command](sys.argv[2:])
        except IndexError:
            print("Missing arguments for this task.")
        except ValueError:
            print("Invalid arguments provided.")
    else:
        print(f"Task {command} does not exist")

if __name__ == "__main__":
    main()