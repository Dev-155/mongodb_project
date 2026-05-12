import sys
import csv
from pymongo import MongoClient

# Use your existing connection logic
client = MongoClient("mongodb://localhost:27017/")
db = client["cskg_db"]

def is_initialized():
    # Check if the 'nodes' collection exists and has data
    return "nodes" in db.list_collection_names() and db.nodes.count_documents({}) > 0

def print_help():
    # Display usage for all tasks as required
    print("dbcli.py init path/to/cskg.tsv")
    print("dbcli.py 1 <node_id>")
    # ... add all other task usage lines here

def main():
    if len(sys.argv) < 2 or sys.argv[1] == "-h":
        print_help()
        return

    command = sys.argv[1]

    # Handle Initialization
    if command == "init":
        if len(sys.argv) < 3:
            print("Invalid arguments\nExpected: dbcli.py init path/to/cskg.tsv")
            return
        import_cskg(sys.argv[2]) # Call your modified import function
        return

    # Check if DB is ready before queries
    if not is_initialized():
        print("Database is not initialized")
        sys.exit(1)

    # Route Task Numbers
    if command == "1":
        task_1(sys.argv[2:])
    elif command == "2":
        task_2(sys.argv[2:])
    # ... add elif for all tasks up to 18
    else:
        print(f"Task {command} does not exist")