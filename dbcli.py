#!/usr/bin/env python3
import sys
from collections import deque

from pymongo import MongoClient


DB_URI = "mongodb://localhost:27017/"
DB_NAME = "cskg_db"
SYNONYM = "/r/Synonym"
ANTONYM = "/r/Antonym"

USAGE = {
    "init": "dbcli.py init path/to/cskg.tsv",
    "1": "dbcli.py 1 <node_id>",
    "2": "dbcli.py 2 <node_id>",
    "3": "dbcli.py 3 <node_id>",
    "4": "dbcli.py 4 <node_id>",
    "5": "dbcli.py 5 <node_id>",
    "6": "dbcli.py 6 <node_id>",
    "7": "dbcli.py 7 <node_id>",
    "8": "dbcli.py 8 <node_id>",
    "9": "dbcli.py 9",
    "10": "dbcli.py 10",
    "11": "dbcli.py 11",
    "12": "dbcli.py 12",
    "13": "dbcli.py 13",
    "14": "dbcli.py 14 <old_node_id> <new_node_id> <new_node_label>",
    "15": "dbcli.py 15 <node_id>",
    "16": "dbcli.py 16 <node1_id> <node2_id>",
    "17": "dbcli.py 17 <node_id> <distance>",
    "18": "dbcli.py 18 <node_id> <distance>",
}

ARG_COUNTS = {
    "1": 1, "2": 1, "3": 1, "4": 1, "5": 1, "6": 1, "7": 1, "8": 1,
    "9": 0, "10": 0, "11": 0, "12": 0, "13": 0,
    "14": 3, "15": 1, "16": 2, "17": 2, "18": 2,
}


def get_db():
    return MongoClient(DB_URI)[DB_NAME]


def print_help():
    for command in ["init"] + [str(i) for i in range(1, 19)]:
        print(USAGE[command])


def fail(message):
    print(message)
    return 1


def validate_arg_count(goal, args):
    expected = ARG_COUNTS[goal]
    if len(args) == expected:
        return True
    print("Invalid arguments")
    print(f"Expected: {USAGE[goal]}")
    return False


def database_initialized(db):
    return db.nodes.estimated_document_count() > 0 and db.edges.estimated_document_count() > 0


def node_exists(db, node_id):
    return db.nodes.count_documents({"_id": node_id}, limit=1) == 1


def get_label(db, node_id):
    node = db.nodes.find_one({"_id": node_id}, {"l": 1})
    return node.get("l", node_id) if node else node_id


def print_nodes(db, node_ids, preserve_order=False):
    rows = []
    ordered_ids = list(node_ids)
    labels = {
        node["_id"]: node.get("l") or node["_id"]
        for node in db.nodes.find({"_id": {"$in": ordered_ids}}, {"l": 1})
    }
    for node_id in ordered_ids:
        rows.append((labels.get(node_id, node_id), node_id))

    if not preserve_order:
        rows.sort(key=lambda row: (row[0], row[1]))
    width = max((len(label) for label, _ in rows), default=0)
    for label, node_id in rows:
        print(f"{label.ljust(width)} {node_id}")


# Tasks 1-2: Direct successors.
def distinct_targets(db, node_id):
    return set(db.edges.distinct("t", {"s": node_id}))


# Tasks 3-4: Direct predecessors.
def distinct_sources(db, node_id):
    return set(db.edges.distinct("s", {"t": node_id}))


# Tasks 5-6: Unique neighbors.
def neighbors(db, node_id):
    result = distinct_targets(db, node_id)
    result.update(distinct_sources(db, node_id))
    return result


# Task 7: Two-hop successors.
def two_hop_successors(db, node_id):
    result = set()
    for child in distinct_targets(db, node_id):
        result.update(distinct_targets(db, child))
    return result


# Task 8: Two-hop predecessors.
def two_hop_predecessors(db, node_id):
    result = set()
    for parent in distinct_sources(db, node_id):
        result.update(distinct_sources(db, parent))
    return result


# Task 12: Most neighbors.
def most_neighbors(db):
    if db.neighbor_counts.estimated_document_count() > 0:
        top = db.neighbor_counts.find_one(sort=[("count", -1)])
        if not top:
            return set()
        return {doc["_id"] for doc in db.neighbor_counts.find({"count": top["count"]}, {"_id": 1})}

    pipeline = [
        {"$project": {"_id": 0, "pairs": [{"n": "$s", "nb": "$t"}, {"n": "$t", "nb": "$s"}]}},
        {"$unwind": "$pairs"},
        {"$group": {"_id": {"n": "$pairs.n", "nb": "$pairs.nb"}}},
        {"$group": {"_id": "$_id.n", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$group": {"_id": "$count", "nodes": {"$push": "$_id"}}},
        {"$sort": {"_id": -1}},
        {"$limit": 1},
    ]
    result = list(db.edges.aggregate(pipeline, allowDiskUse=True))
    return set(result[0]["nodes"]) if result else set()


# Task 13: Single-neighbor count.
def single_neighbor_count(db):
    if db.neighbor_counts.estimated_document_count() > 0:
        return db.neighbor_counts.count_documents({"count": 1})

    pipeline = [
        {"$project": {"_id": 0, "pairs": [{"n": "$s", "nb": "$t"}, {"n": "$t", "nb": "$s"}]}},
        {"$unwind": "$pairs"},
        {"$group": {"_id": {"n": "$pairs.n", "nb": "$pairs.nb"}}},
        {"$group": {"_id": "$_id.n", "count": {"$sum": 1}}},
        {"$match": {"count": 1}},
        {"$count": "count"},
    ]
    result = list(db.edges.aggregate(pipeline, allowDiskUse=True))
    return result[0]["count"] if result else 0


# Task 15: Similar nodes.
def similar_nodes(db, node_id):
    result = set()

    outgoing_patterns = db.edges.find({"s": node_id}, {"_id": 0, "r": 1, "t": 1})
    for edge in outgoing_patterns:
        for match in db.edges.find({"r": edge["r"], "t": edge["t"]}, {"_id": 0, "s": 1}):
            result.add(match["s"])

    incoming_patterns = db.edges.find({"t": node_id}, {"_id": 0, "s": 1, "r": 1})
    for edge in incoming_patterns:
        for match in db.edges.find({"s": edge["s"], "r": edge["r"]}, {"_id": 0, "t": 1}):
            result.add(match["t"])

    result.discard(node_id)
    return result


# Tasks 16-18: Undirected neighbors.
def undirected_neighbors(db, node_id, relation_filter=None):
    query = {"s": node_id}
    if relation_filter:
        query["r"] = {"$in": relation_filter}
    for edge in db.edges.find(query, {"_id": 0, "t": 1, "r": 1}):
        yield edge["t"], edge["r"]

    query = {"t": node_id}
    if relation_filter:
        query["r"] = {"$in": relation_filter}
    for edge in db.edges.find(query, {"_id": 0, "s": 1, "r": 1}):
        yield edge["s"], edge["r"]


# Task 16: Shortest path.
def shortest_path(db, start, target):
    if start == target:
        return [start]

    front = {start}
    back = {target}
    parents_front = {start: None}
    parents_back = {target: None}

    while front and back:
        if len(front) <= len(back):
            next_front = set()
            for current in front:
                for neighbor, _ in undirected_neighbors(db, current):
                    if neighbor in parents_front:
                        continue
                    parents_front[neighbor] = current
                    if neighbor in parents_back:
                        return build_bidirectional_path(neighbor, parents_front, parents_back)
                    next_front.add(neighbor)
            front = next_front
        else:
            next_back = set()
            for current in back:
                for neighbor, _ in undirected_neighbors(db, current):
                    if neighbor in parents_back:
                        continue
                    parents_back[neighbor] = current
                    if neighbor in parents_front:
                        return build_bidirectional_path(neighbor, parents_front, parents_back)
                    next_back.add(neighbor)
            back = next_back
    return []


def build_bidirectional_path(meeting_node, parents_front, parents_back):
    left = []
    node_id = meeting_node
    while node_id is not None:
        left.append(node_id)
        node_id = parents_front[node_id]
    left.reverse()

    right = []
    node_id = parents_back[meeting_node]
    while node_id is not None:
        right.append(node_id)
        node_id = parents_back[node_id]
    return left + right


# Tasks 17-18: Relation distance.
def distant_by_relation_parity(db, start, distance, want_antonym):
    if distance < 0:
        return set()

    queue = deque([(start, 0, 0)])
    best_distance = {start: 0}
    parity_at_distance = {start: {0}}

    while queue:
        node_id, depth, parity = queue.popleft()
        if depth == distance:
            continue

        for neighbor, relation in undirected_neighbors(db, node_id, [SYNONYM, ANTONYM]):
            next_depth = depth + 1
            next_parity = parity ^ (1 if relation == ANTONYM else 0)
            previous_best = best_distance.get(neighbor)
            if previous_best is not None and previous_best < next_depth:
                continue
            if previous_best is None:
                best_distance[neighbor] = next_depth
            parities = parity_at_distance.setdefault(neighbor, set())
            state = (neighbor, next_depth, next_parity)
            if next_parity in parities and previous_best == next_depth:
                continue
            parities.add(next_parity)
            queue.append(state)

    target_parity = 1 if want_antonym else 0
    return {
        node_id
        for node_id, parities in parity_at_distance.items()
        if best_distance.get(node_id) == distance and target_parity in parities and node_id != start
    }


# Task 14: Rename node.
def rename_node(db, old_id, new_id, new_label):
    node = db.nodes.find_one({"_id": old_id})
    if not node:
        return fail(f"Id {old_id} does not exist")
    if old_id != new_id and node_exists(db, new_id):
        return fail(f"Id {new_id} already exists")

    if old_id == new_id:
        db.nodes.update_one({"_id": old_id}, {"$set": {"l": new_label}})
        print("Success")
        return 0

    node["_id"] = new_id
    node["l"] = new_label
    db.nodes.insert_one(node)
    db.nodes.delete_one({"_id": old_id})
    db.edges.update_many({"s": old_id}, {"$set": {"s": new_id}})
    db.edges.update_many({"t": old_id}, {"$set": {"t": new_id}})
    print("Success")
    return 0


def execute_goal(goal, args):
    db = get_db()

    if goal == "init":
        if len(args) != 1:
            print("Invalid arguments")
            print(f"Expected: {USAGE['init']}")
            return 1
        from import_data import import_cskg
        import_cskg(args[0])
        return 0

    if goal not in ARG_COUNTS:
        return fail(f"Task {goal} does not exist")
    if not validate_arg_count(goal, args):
        return 1
    if not database_initialized(db):
        return fail("Database is not initialized")

    node_args = args[:1] if goal not in {"9", "10", "11", "12", "13", "16"} else []
    node_args += args[:2] if goal == "16" else []
    for node_id in node_args:
        if not node_exists(db, node_id):
            return fail(f"Id {node_id} does not exist")

    if goal in {"17", "18"}:
        try:
            distance = int(args[1])
        except ValueError:
            print("Invalid arguments")
            print(f"Expected: {USAGE[goal]}")
            return 1

    if goal == "1":
        # Task 1: List Direct Successors
        print_nodes(db, distinct_targets(db, args[0]))
    elif goal == "2":
        # Task 2: Count Direct Successors
        print(len(distinct_targets(db, args[0])))
    elif goal == "3":
        # Task 3: List Direct Predecessors
        print_nodes(db, distinct_sources(db, args[0]))
    elif goal == "4":
        # Task 4: Count Direct Predecessors
        print(len(distinct_sources(db, args[0])))
    elif goal == "5":
        # Task 5: List Unique Neighbors
        print_nodes(db, neighbors(db, args[0]))
    elif goal == "6":
        # Task 6: Count Unique Neighbors
        print(len(neighbors(db, args[0])))
    elif goal == "7":
        # Task 7: List Two-Hop Successors
        print_nodes(db, two_hop_successors(db, args[0]))
    elif goal == "8":
        # Task 8: List Two-Hop Predecessors
        print_nodes(db, two_hop_predecessors(db, args[0]))
    elif goal == "9":
        # Task 9: Count All Nodes
        print(db.nodes.estimated_document_count())
    elif goal == "10":
        # Task 10: Count No-Outgoing Nodes
        print(db.nodes.count_documents({"out_degree": 0}))
    elif goal == "11":
        # Task 11: Count No-Incoming Nodes
        print(db.nodes.count_documents({"in_degree": 0}))
    elif goal == "12":
        # Task 12: Find Most-Connected Nodes
        print_nodes(db, most_neighbors(db))
    elif goal == "13":
        # Task 13: Count Single-Neighbor Nodes
        print(single_neighbor_count(db))
    elif goal == "14":
        # Task 14: Rename Node
        return rename_node(db, args[0], args[1], args[2])
    elif goal == "15":
        # Task 15: Find Similar Nodes
        print_nodes(db, similar_nodes(db, args[0]))
    elif goal == "16":
        # Task 16: Find Shortest Path
        print_nodes(db, shortest_path(db, args[0], args[1]), preserve_order=True)
    elif goal == "17":
        # Task 17: Find Synonym Distance
        print_nodes(db, distant_by_relation_parity(db, args[0], distance, want_antonym=False))
    elif goal == "18":
        # Task 18: Find Antonym Distance
        print_nodes(db, distant_by_relation_parity(db, args[0], distance, want_antonym=True))

    return 0


def main(argv):
    if len(argv) == 1 or argv[1] in {"-h", "--help"}:
        print_help()
        return 0
    return execute_goal(argv[1], argv[2:])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
